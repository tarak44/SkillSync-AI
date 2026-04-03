/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#102033",
        mist: "#f4f6f8",
        brand: {
          DEFAULT: "#0f766e",
          dark: "#115e59",
          soft: "#ccfbf1"
        },
        accent: "#f97316"
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "sans-serif"],
        display: ["Space Grotesk", "Inter", "sans-serif"]
      },
      boxShadow: {
        panel: "0 18px 45px rgba(15, 23, 42, 0.10)"
      }
    }
  },
  plugins: []
};
