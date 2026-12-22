// Réglages de Vite, l'outil qui lance et construit le site.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // Chemins relatifs : le site fonctionne aussi dans un sous-dossier (GitHub Pages).
  base: "./",
  server: {
    port: 5173,
    // Autorise la lecture du plan stocké dans ressources/ (dossier parent).
    fs: { allow: [".."] },
    // Le futur back FastAPI : les appels /api lui seront transmis.
    proxy: { "/api": "http://localhost:8000" },
  },
});
