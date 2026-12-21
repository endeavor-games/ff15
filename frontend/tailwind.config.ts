import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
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
        lol: {
          bg: "#010a13",
          stone: {
            950: "#010a13",
            900: "#091428",
            850: "#0a1428",
            800: "#0e1a2d",
            700: "#1e2328",
            600: "#1e2835",
            500: "#323c4a",
          },
          gold: {
            100: "#f0e6d2",
            200: "#e4c885",
            300: "#c8aa6e",
            400: "#c89b3c",
            500: "#785a28",
            600: "#463714",
            700: "#32281e",
          },
          cyan: {
            100: "#c8f8f5",
            200: "#80f5ec",
            300: "#0ac8b9",
            400: "#0397ab",
            500: "#005a82",
            900: "#041824",
          },
          red: {
            300: "#ff6b81",
            400: "#e84057",
            500: "#c8253b",
            900: "#2d080e",
          },
        },
      },
      fontFamily: {
        cinzel: ["var(--font-cinzel)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        "hextech-gold": "0 0 15px rgba(200, 170, 110, 0.35)",
        "hextech-cyan": "0 0 15px rgba(10, 200, 185, 0.35)",
        "lol-gold": "0 0 20px rgba(200, 170, 110, 0.45)",
        "lol-cyan": "0 0 20px rgba(10, 200, 185, 0.45)",
        "lol-rune": "inset 0 0 12px rgba(0, 0, 0, 0.8), 0 0 15px rgba(200, 170, 110, 0.25)",
      },
    },
  },
  plugins: [],
};
export default config;
