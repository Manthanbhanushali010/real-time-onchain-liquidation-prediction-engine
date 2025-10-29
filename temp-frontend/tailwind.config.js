/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Dark theme colors
        'primary-bg': '#0f1419',
        'secondary-bg': '#1a1d29',
        'card-bg': '#252a3a',
        'accent-cyan': '#00d4ff',
        'accent-red': '#ff4757',
        'accent-orange': '#ffa502',
        'accent-green': '#2ed573',
        'text-primary': '#ffffff',
        'text-secondary': '#a4b0be',
        'border-dark': '#2d3748',
        'success': '#2ed573',
        'warning': '#ffa502',
        'error': '#ff4757',
      },
      fontFamily: {
        'inter': ['Inter', 'sans-serif'],
        'mono': ['JetBrains Mono', 'monospace'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.5s ease-in-out',
        'slide-up': 'slideUp 0.3s ease-out',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        glow: {
          '0%': { boxShadow: '0 0 5px #00d4ff' },
          '100%': { boxShadow: '0 0 20px #00d4ff, 0 0 30px #00d4ff' },
        },
      },
      backdropBlur: {
        xs: '2px',
      },
      boxShadow: {
        'glow': '0 0 20px rgba(0, 212, 255, 0.3)',
        'glow-red': '0 0 20px rgba(255, 71, 87, 0.3)',
        'glow-orange': '0 0 20px rgba(255, 165, 2, 0.3)',
      },
    },
  },
  plugins: [],
} 