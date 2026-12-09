/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#09090B',
          900: '#111115',
          850: '#16161C',
          800: '#1C1C24',
          700: '#272732',
        },
        neon: {
          cyan: '#00F0FF',
          purple: '#9D4EDD',
          emerald: '#10B981',
          amber: '#F59E0B',
          rose: '#F43F5E',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Segoe UI', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Consolas', 'monospace'],
      },
      boxShadow: {
        'cyan-glow': '0 0 24px -6px rgba(0, 240, 255, 0.35)',
        'purple-glow': '0 0 24px -6px rgba(157, 78, 221, 0.4)',
      },
    },
  },
  plugins: [],
};
