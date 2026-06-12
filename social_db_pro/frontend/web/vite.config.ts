import { defineConfig } from "vite";
// Minimal config: no React plugin to keep deps small
export default defineConfig({
  server: { host: "0.0.0.0", port: 3000 },
});