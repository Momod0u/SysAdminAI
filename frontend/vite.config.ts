import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const projectRoot = fileURLToPath(new URL("..", import.meta.url));
  const env = loadEnv(mode, projectRoot, "");
  const apiToken =
    process.env.NODEX_API_TOKEN || env.NODEX_API_TOKEN || "";
  const backendUrl =
    process.env.NODEX_BACKEND_URL || "http://127.0.0.1:8000";

  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: {
        "/api": {
          target: backendUrl,
          changeOrigin: true,
          headers: { "X-Nodex-Token": apiToken ?? "" },
        },
      },
    },
  };
});
