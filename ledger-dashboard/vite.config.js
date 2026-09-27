import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Port 3000 matches the backend's default ALLOWED_ORIGINS ("http://localhost:3000")
// in app/core/config.py, so CORS works out of the box with no .env change needed.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
  },
});
