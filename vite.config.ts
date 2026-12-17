import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative asset paths so the same build opens on Vercel and GitHub Pages.
export default defineConfig({
  plugins: [react()],
  base: "./",
});
