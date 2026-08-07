/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bgMain: '#040B18',
        bgPanel: '#0B1324',
        borderPanel: '#1E3A5F',
        priCyan: '#38BDF8',
        succGreen: '#10B981',
        warnOrange: '#F59E0B',
        critRed: '#EF4444'
      }
    },
  },
  plugins: [],
}
