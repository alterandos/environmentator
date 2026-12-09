import { defineCollection } from "astro:content";
import { file, glob } from "astro/loaders";
import { z } from "astro/zod";

const articles = defineCollection({
  loader: glob({ pattern: "**/*.mdx", base: "./src/content/articles" }),
  schema: z.object({
    title: z.string(),
    dek: z.string(), // one-sentence standfirst under the headline
    published: z.coerce.date(),
    updated: z.coerce.date().optional(),
    investigations: z.array(z.string()).min(1), // slugs in ../published this article draws on
    tags: z.array(z.string()).default([]),
    draft: z.boolean().default(false),
  }),
});

/** Short "explanations of basic phenomena", shown as hover cards and on /explainers/. */
const explainers = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/explainers" }),
  schema: z.object({
    title: z.string(),
    summary: z.string().max(320), // the hover-card text: one or two plain sentences
    order: z.number().default(100), // position on the index page
  }),
});

/**
 * Glossary: simple terms (places, names, everyday words) that need a sentence or two, not a page.
 * Shown as hover cards by <Term> and listed on /glossary/. Concepts that need a proper
 * explanation are explainers instead.
 */
const glossary = defineCollection({
  loader: file("./src/content/glossary.yaml"),
  schema: z.object({
    term: z.string(),
    definition: z.string().max(400),
  }),
});

export const collections = { articles, explainers, glossary };
