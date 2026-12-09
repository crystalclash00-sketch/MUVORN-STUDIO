"""Background job runner with progress tracking, cancellation, and persistence."""

from __future__ import annotations

import json
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from backend.database import db_session, new_id, utc_now


class JobCancelledError(Exception):
    """Raised when a background render or generation job is cancelled."""


class JobManager:
    def __init__(self, max_workers: int = 2) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="muvorn-job")
        self._cancel_flags: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def is_cancelled(self, job_id: str) -> bool:
        with self._lock:
            ev = self._cancel_flags.get(job_id)
            return bool(ev and ev.is_set())

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            ev = self._cancel_flags.get(job_id)
            if ev:
                ev.set()
        with db_session() as conn:
            row = conn.execute("SELECT status FROM render_jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not row:
                return False
            if row["status"] in ("queued", "running"):
                conn.execute(
                    "UPDATE render_jobs SET status = 'cancelled', message = 'Cancelled by user', updated_at = ? WHERE job_id = ?",
                    (utc_now(), job_id),
                )
            return True

    def update_job(
        self,
        job_id: str,
        *,
        status: str | None = None,
        progress: float | None = None,
        message: str | None = None,
        output_path: str | None = None,
        error_message: str | None = None,
    ) -> None:
        fields: list[str] = ["updated_at = ?"]
        values: list[Any] = [utc_now()]
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if progress is not None:
            fields.append("progress = ?")
            values.append(round(max(0.0, min(100.0, float(progress))), 1))
        if message is not None:
            fields.append("message = ?")
            values.append(message)
        if output_path is not None:
            fields.append("output_path = ?")
            values.append(output_path)
        if error_message is not None:
            fields.append("error_message = ?")
            values.append(error_message)
        values.append(job_id)
        with db_session() as conn:
            conn.execute(f"UPDATE render_jobs SET {', '.join(fields)} WHERE job_id = ?", values)

    def submit_job(
        self,
        *,
        project_id: str,
        episode_id: str | None,
        job_type: str,
        params: dict[str, Any],
        worker: Callable[[str, threading.Event], str | None],
    ) -> dict[str, Any]:
        job_id = new_id("job")
        now = utc_now()
        cancel_event = threading.Event()
        with self._lock:
            self._cancel_flags[job_id] = cancel_event

        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO render_jobs (
                    job_id, project_id, episode_id, job_type, status, progress,
                    message, params_json, output_path, error_message, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'queued', 0.0, 'Queued', ?, '', '', ?, ?)
                """,
                (job_id, project_id, episode_id, job_type, json.dumps(params), now, now),
            )

        def _runner() -> None:
            try:
                if cancel_event.is_set():
                    self.update_job(job_id, status="cancelled", message="Cancelled before start")
                    return
                self.update_job(job_id, status="running", progress=2.0, message="Starting...")
                out = worker(job_id, cancel_event)
                if cancel_event.is_set():
                    self.update_job(job_id, status="cancelled", message="Cancelled by user")
                    return
                self.update_job(
                    job_id,
                    status="completed",
                    progress=100.0,
                    message="Completed",
                    output_path=out or "",
                )
            except JobCancelledError:
                self.update_job(job_id, status="cancelled", message="Cancelled by user")
            except Exception as exc:
                tb = traceback.format_exc(limit=3)
                self.update_job(
                    job_id,
                    status="failed",
                    message="Failed",
                    error_message=f"{exc}\n{tb}",
                )

        self._executor.submit(_runner)
        return self.get_job(job_id) or {"job_id": job_id, "status": "queued"}

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM render_jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not row:
                return None
            return self._row_to_dict(row)

    def list_jobs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with db_session() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM render_jobs WHERE project_id = ? ORDER BY created_at DESC LIMIT 100",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM render_jobs ORDER BY created_at DESC LIMIT 100").fetchall()
            return [self._row_to_dict(r) for r in rows]

    @staticmethod
    def _row_to_dict(row: Any) -> dict[str, Any]:
        d = dict(row)
        try:
            d["params"] = json.loads(d.pop("params_json") or "{}")
        except Exception:
            d["params"] = {}
        return d


job_manager = JobManager(max_workers=2)
