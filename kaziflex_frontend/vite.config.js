import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// React runs on http://localhost:5173 and fetches data from the Django backend (kaziflex_backend).
// The proxy makes the browser think everything is one website, so no CORS setup is needed while developing.
const django = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": django,           // all the data
      "/media": django,         // uploaded photos
      "/static": django,        // category photos shipped with Django
      "/django-admin": django,  // Django's own admin site (link in the admin sidebar)
    },
  },
});
