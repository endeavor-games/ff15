import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        hextech: {
          gold: "#c8aa6e",
          "gold-light": "#f0e6d2",
          "gold-dark": "#785a28",
          cyan: "#0ac8b9",
          "cyan-light": "#80f5ec",
          "cyan-dark": "#0369a1",
          black: "#091428",
        },
      },
      boxShadow: {
        "hextech-gold": "0 0 15px rgba(200, 170, 110, 0.35)",
        "hextech-cyan": "0 0 15px rgba(10, 200, 185, 0.35)",
      },
    },
  },
  plugins: [],
};
export default config;
