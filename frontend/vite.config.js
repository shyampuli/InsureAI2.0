import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],

  server: {
    host: "127.0.0.1",
    port: 5174,
    strictPort: true,

    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        secure: false,

        configure: (proxy) => {
          proxy.on("error", (error, req) => {
            console.error(
              "[VITE PROXY ERROR]",
              req.method,
              req.url,
              error.message
            );
          });

          proxy.on("proxyReq", (proxyReq, req) => {
            console.log(
              "[VITE PROXY]",
              req.method,
              req.url,
              "-> http://127.0.0.1:8000"
            );
          });

          proxy.on("proxyRes", (proxyRes, req) => {
            console.log(
              "[VITE PROXY RESPONSE]",
              req.method,
              req.url,
              proxyRes.statusCode
            );
          });
        },
      },
    },
  },
});