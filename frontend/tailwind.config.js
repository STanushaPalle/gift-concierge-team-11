/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,jsx}",
    "./components/**/*.{js,jsx}",
    "./lib/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        wmblue: "#0071dc",
        wmbluedk: "#004f9a",
        wmink: "#001e60",
        wmyellow: "#ffc220",
      },
    },
  },
  plugins: [],
};
