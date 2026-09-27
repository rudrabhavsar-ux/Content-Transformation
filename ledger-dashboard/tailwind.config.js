/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#0B1220",
          800: "#131B2E",
          700: "#1E2A44",
          600: "#2A3856",
        },
        paper: {
          50: "#FAF6EC",
          100: "#EFE7D3",
          ink: "#262019",
        },
        seal: {
          DEFAULT: "#C9973C",
          light: "#E0B369",
        },
        verified: "#2E9C87",
        flag: "#C1503F",
        slate: {
          300: "#AAB2C4",
          400: "#8892A6",
          500: "#66708A",
        },
      },
      fontFamily: {
        display: ["Fraunces", "serif"],
        sans: ["IBM Plex Sans", "system-ui", "sans-serif"],
        mono: ["IBM Plex Mono", "monospace"],
      },
      boxShadow: {
        paper: "0 1px 2px rgba(38,32,25,0.08), 0 10px 28px -14px rgba(38,32,25,0.35)",
      },
    },
  },
  plugins: [],
};
