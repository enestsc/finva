import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      // ─── Finva Renk Paleti ───────────────────────────────────────────────
      colors: {
        finva: {
          // Ana mavi — primary actions
          50:  "#EFF6FF",
          100: "#DBEAFE",
          200: "#BFDBFE",
          300: "#93C5FD",
          400: "#60A5FA",
          500: "#3B82F6",
          600: "#1A56DB",  // primary
          700: "#1D4ED8",
          800: "#1E40AF",
          900: "#1E3A8A",
        },
        // Dark background tonları
        surface: {
          DEFAULT: "#0F172A",  // ana arka plan
          card:    "#1E293B",  // kart arka planı
          border:  "#334155",  // border rengi
          muted:   "#94A3B8",  // yardımcı metin
        },
        // Durum renkleri
        positive: "#10B981",   // Artış, pozitif
        negative: "#EF4444",   // Düşüş, negatif
        warning:  "#F59E0B",   // Uyarı
        info:     "#3B82F6",   // Bilgi
      },

      // ─── Tipografi ────────────────────────────────────────────────────────
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },

      // ─── Animasyonlar ─────────────────────────────────────────────────────
      animation: {
        "fade-in": "fadeIn 0.3s ease-in-out",
        "slide-up": "slideUp 0.3s ease-out",
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },

      // ─── Border Radius ────────────────────────────────────────────────────
      borderRadius: {
        lg: "0.75rem",
        xl: "1rem",
        "2xl": "1.5rem",
      },
    },
  },
  plugins: [],
  darkMode: "class",
};

export default config;
