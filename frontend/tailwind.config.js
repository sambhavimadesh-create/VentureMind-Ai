/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      colors: {
        sidebar: '#0B1F3A',
        pagebg: '#F5F8FD',
        primary: '#2563EB',
        accent: '#0D9488',
        navy: '#0F172A',
        muted: '#64748B',
        cardborder: '#DBE7F5',
      },
    },
  },
  plugins: [],
}
