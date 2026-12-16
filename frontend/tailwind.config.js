/** @type {import('tailwindcss').Config} */

// Dark theme based on the "Jobhub" Framer template.
// The gray scale is inverted on purpose: the codebase uses gray-900 for
// strong text and gray-50 for subtle backgrounds, which on a dark theme means
// light text and dark surfaces.
const pink = {
  50: '#2a1720', 100: '#3a1a2a', 200: '#5a2140', 300: '#f9a8d4', 400: '#f472b6',
  500: '#d42a7e', 600: '#d42a7e', 700: '#b01f66', 800: '#9d1c57', 900: '#7a1444',
}

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['Geist', 'Inter', 'system-ui', '-apple-system', 'sans-serif'] },
      colors: {
        primary: pink,
        brand: pink,
        surface: { 1: '#222222', 2: '#1a1a1a', 3: '#2a2a2a' },
        gray: {
          50: '#262626', 100: '#2e2e2e', 200: '#3a3a3a', 300: '#4a4a4a', 400: '#999999',
          500: '#9a9a9a', 600: '#aaaaaa', 700: '#c4c4c4', 800: '#d4d4d4', 900: '#e0e0e0',
        },
        red: { 50: '#2a1a1a', 100: '#3a1f1f', 400: '#f87171', 500: '#f87171', 600: '#fca5a5', 700: '#fecaca' },
        amber: { 200: '#4a3a1a', 400: '#fbbf24' },
        emerald: { 500: '#34d399' },
      },
      screens: { xs: '480px' },
      borderRadius: { xl: '12px', '2xl': '14px', '3xl': '20px' },
      boxShadow: {
        card: 'none',
        'card-md': '0 1px 2px rgba(0,0,0,.3), 0 4px 12px rgba(0,0,0,.25)',
        'card-lg': '0 8px 32px rgba(0,0,0,.45)',
        btn: 'none',
        'btn-hover': 'none',
      },
      backgroundImage: {
        'hero-gradient': 'linear-gradient(135deg,#e6368c 0%,#c0266b 100%)',
        'card-gradient': 'linear-gradient(135deg,#2a2a2a 0%,#222 100%)',
      },
    },
  },
  plugins: [],
}
