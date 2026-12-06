/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#5227FF',
          light: '#7cff67',
          dark: '#3a1bb3'
        },
        dark: {
          DEFAULT: '#0a0a0a',
          surface: '#141414',
          elevated: '#1a1a1a'
        }
      }
    },
  },
  plugins: [],
}
