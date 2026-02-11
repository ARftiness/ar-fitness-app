/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          900: '#0a0e1a',
          800: '#111827',
          700: '#1a2332',
          600: '#243044',
        },
        charcoal: {
          900: '#1a1a2e',
          800: '#16213e',
          700: '#1e2a3a',
        },
        accent: {
          DEFAULT: '#CC0000',
          light: '#E63946',
          dark: '#990000',
        },
      },
    },
  },
  plugins: [],
}
