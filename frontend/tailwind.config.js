/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Syne"', 'sans-serif'],
        body: ['"DM Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        ink: '#0d0d0f',
        paper: '#f5f3ee',
        accent: '#e8533a',
        muted: '#9b9793',
        surface: '#1a1a1e',
        border: '#2a2a30',
      },
      animation: {
        'fade-up': 'fadeUp 0.4s ease forwards',
        'pulse-dot': 'pulseDot 1.2s ease-in-out infinite',
      },
      keyframes: {
        fadeUp: {
          from: { opacity: 0, transform: 'translateY(12px)' },
          to:   { opacity: 1, transform: 'translateY(0)' },
        },
        pulseDot: {
          '0%, 100%': { opacity: 0.3, transform: 'scale(0.8)' },
          '50%':       { opacity: 1,   transform: 'scale(1.2)' },
        },
      },
    },
  },
  plugins: [],
}
