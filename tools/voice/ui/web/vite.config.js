import { defineConfig } from "vite";
import solid from "vite-plugin-solid";

// The voice server serves dist/ under /static (tools/voice/ui/server.py#web_file).
export default defineConfig({
  plugins: [solid()],
  base: "/static/",
  build: { outDir: "dist", emptyOutDir: true },
});
