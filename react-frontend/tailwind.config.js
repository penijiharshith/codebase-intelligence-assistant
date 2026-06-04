/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular"],
      },
      colors: {
        app: {
          bg: "#0D0D0D",
          sidebar: "#111111",
          card: "#141414",
          elevated: "#1C1C1C",
          button: "#1F1F1F",
          border: "#2A2A2A",
          hover: "#3A3A3A",
          text: "#F0F0F0",
          secondary: "#A0A0A0",
          muted: "#606060",
          code: "#111111",
          divider: "#222222",
        },
      },
      boxShadow: {
        card: "0 4px 20px rgba(0,0,0,0.4)",
      },
      keyframes: {
        dash: {
          "0%": { strokeDashoffset: "80" },
          "100%": { strokeDashoffset: "0" },
        },
        "fade-in": {
          "0%": { opacity: "0", transform: "translateY(6px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        fill: {
          "0%": { width: "0%" },
          "100%": { width: "var(--target-width)" },
        },
      },
      animation: {
        dash: "dash 3s linear infinite",
        "fade-in": "fade-in 180ms ease-out both",
        fill: "fill 800ms ease forwards",
      },
    },
  },
  plugins: [],
};
