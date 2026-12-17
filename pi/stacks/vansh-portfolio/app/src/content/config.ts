import { defineCollection, z } from "astro:content";

// Long-form notes: case studies, postmortems and decisions from a one-Pi homelab.
// Public-safe by construction: no credentials, tokens, private job data or
// internal-only addresses are published here.
const writing = defineCollection({
  type: "content",
  schema: z.object({
    title: z.string(),
    date: z.string(),
    description: z.string(),
    tags: z.array(z.string()).default([]),
  }),
});

// Kept as an archive. Public-safe daily aggregates from the private
// vansh-talent-ops repo; only counts and summaries, no application data.
const jobSearch = defineCollection({
  type: "content",
  schema: z.object({
    date: z.string(),
    title: z.string(),
    summary: z.string(),
    jobsDiscovered: z.number().default(0),
    jobsVerified: z.number().default(0),
    jobsEligible: z.number().default(0),
  }),
});

export const collections = { writing, "job-search": jobSearch };
