import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // GitHub Pages serves the site from /pixelify-studio/ when built.
  // Local development keeps using /.
  base: command === "build" ? "/pixelify-studio/" : "/",
}));