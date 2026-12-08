// @ts-check
import mdx from "@astrojs/mdx";
import react from "@astrojs/react";
import { defineConfig } from "astro/config";
import brand from "../design/brand.json" with { type: "json" };

export default defineConfig({
  site: brand.url,
  integrations: [react(), mdx()],
  vite: {
    // The site reads ../published (pipeline output) and ../design (tokens, brand).
    server: { fs: { allow: [".."] } },
    // Published files (CSV, PNG) must keep real URLs so readers can download them.
    build: { assetsInlineLimit: 0 },
  },
});
