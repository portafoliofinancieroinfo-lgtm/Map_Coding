import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

function manualChunks(id: string): string | undefined {
  const ruta = id.replace(/\\/g, "/");

  if (
    ruta.includes("/node_modules/react/") ||
    ruta.includes("/node_modules/react-dom/") ||
    ruta.includes("/node_modules/scheduler/")
  ) {
    return "vendor-react";
  }

  if (ruta.includes("/node_modules/lucide-react/")) {
    return "vendor-iconos";
  }

  if (ruta.includes("/Src/Modulos/Mapa/")) {
    return "modulo-mapa";
  }

  if (
    ruta.includes("/Src/Modulos/Frontend/") ||
    ruta.includes("/Src/Modulos/Referentes/")
  ) {
    return "modulo-front";
  }

  if (ruta.includes("/Src/Modulos/Codigo/")) {
    return "modulo-back";
  }

  if (
    ruta.includes("/Src/Modulos/Documentacion/") ||
    ruta.includes("/Src/Modulos/Auditoria/")
  ) {
    return "modulo-documentacion";
  }

  if (ruta.includes("/Src/Modulos/Analisis/")) {
    return "modulo-analisis";
  }

  return undefined;
}

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks,
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8765",
        changeOrigin: true,
      },
    },
  },
});
