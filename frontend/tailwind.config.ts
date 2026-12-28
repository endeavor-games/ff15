import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./content/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        lol: {
          bg: "#010a13",
          stone: {
            950: "#010a13",
            900: "#091428",
            800: "#0e1a2d",
            700: "#1e2328",
            500: "#323c4a",
          },
          gold: {
            100: "#f0e6d2",
            200: "#e4c885",
            300: "#c8aa6e",
            400: "#c89b3c",
            500: "#785a28",
            600: "#463714",
          },
        },
      },
      fontFamily: {
        cinzel: ["var(--font-cinzel)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
export default config;
