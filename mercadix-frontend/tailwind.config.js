/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        mercadix: {
          purple: '#5B2EFF', // Primario / Identidad
          orange: '#FF6B1A', // Conversión / Botones
          yellow: '#FFC928', // Ofertas
          dark: '#17181C',   // Texto principal
          light: '#FFFFFF',  // Fondo principal
          gray: '#F5F6F8',   // Fondo secundario
          green: '#16A34A',  // Éxito
        }
      },
      backgroundColor: theme => ({
        ...theme('colors'),
        DEFAULT: theme('colors.mercadix.light'),
      }),
      textColor: theme => ({
        ...theme('colors'),
        DEFAULT: theme('colors.mercadix.dark'),
      }),
    },
  },
  plugins: [],
}