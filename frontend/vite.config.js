import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiProxyTarget = process.env.API_PROXY_TARGET || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],

  server: {
    host: "127.0.0.1",
    port: 5174,
    strictPort: true,

    proxy: {
      "/api": {
        target: apiProxyTarget,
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
              "->",
              apiProxyTarget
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
