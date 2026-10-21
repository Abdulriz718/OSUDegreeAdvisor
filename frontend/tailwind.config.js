/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        osu: {
          scarlet: "#BA0C2F",
          "scarlet-dark": "#9A001E",
          "scarlet-light": "#DE3856",
          gray: "#A7B1B7",
          "gray-light": "#F4F5F7",
          "gray-dark": "#3F4448",
          charcoal: "#212325",
        },
      },
    },
  },
  plugins: [],
};
