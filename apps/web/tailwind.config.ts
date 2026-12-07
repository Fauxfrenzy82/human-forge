import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: { extend: { colors: { ink: "#101216", panel: "#171b21", line: "#2b313a", muted: "#929ba8", accent: "#b7d4c8" } } },
  plugins: []
};
export default config;
