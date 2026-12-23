# Environmentator (working title)

Environmental questions answered with real data, for regular readers. Published on a website
and on Substack.

- **How it fits together:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **How we write code, charts and articles:** [docs/CONVENTIONS.md](docs/CONVENTIONS.md)
- **Article style and tone:** [docs/STYLE.md](docs/STYLE.md)
- **Why it's built this way:** [docs/adr/](docs/adr/)
- **Instructions for AI agents (and a quick command reference):** [CLAUDE.md](CLAUDE.md)

## Quick start

```bash
uv sync
uv run enviro run --all          # fetch data, analyse, publish charts to published/
cd site && pnpm install && pnpm dev
```

Substack images: `published/<investigation>/charts/*.png`.
