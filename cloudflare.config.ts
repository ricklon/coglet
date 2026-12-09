// The Coglet site (web-programmer/) served from Cloudflare as an assets-only
// Worker. CI runs `cf deploy ./web-programmer` after each release build, once
// the firmware images are in place. GitHub Pages stays as a mirror.
import { defineConfig } from "cf/config";

export default defineConfig({
  worker: {
    name: "coglet-site",
    compatibilityDate: "2026-12-09",
    domains: ["coglet.coachablerobots.org"],
  },
});
