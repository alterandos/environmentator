# 0006: AI writes the code, so conventions are tooling-enforced

Date: 2026-12-08 · Status: Accepted

## Context
All code is written by AI agents across many sessions with no shared memory. Conventions
that live only in someone's head, or in a document nobody re-reads, will drift.

## Decision
- `CLAUDE.md` is the entry point for agents: commands, golden rules, where each fact lives.
- Rules are encoded as checks wherever possible: ruff, pyright, pytest (including
  generated-file drift tests), pandera schemas, `astro check` against generated contract types,
  ESLint and Prettier, all in CI.
- Structure does the rest: a fixed `Investigation` stage template and a fixed set of article
  components, so there's one obvious way to do each thing.

## Consequences
- Some ceremony (schemas, key figures, ADRs) that a solo human might skip.
- Review effort shifts to "is the analysis right and honest?" rather than style.
