import { defineConfig } from "eslint/config";
import astro from "eslint-plugin-astro";
import tseslint from "typescript-eslint";

export default defineConfig(
  { ignores: ["dist/", ".astro/", "**/*.generated.*"] },
  tseslint.configs.strict,
  astro.configs.recommended,
);
