import { defineConfig } from "astro/config";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  site: "https://autobot-1.taila24d04.ts.net:8447",
  outDir: "./dist",
  vite: {
    plugins: [tailwindcss()],
  },
});
