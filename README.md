# JINCHEN website

Static Astro site for JINCHEN (welded steel structures made to the buyer's drawing, Nanjing), [live on Cloudflare](https://www.jinchenindustrial.com/). End-to-end inquiry acceptance is pending.

Start with [AGENTS.md](AGENTS.md) (rules) and [docs/handoff.md](docs/handoff.md) (where work stands). Both apply to people and to every AI tool.

```
npm ci
npm run dev
```

Preview build (banner and photo notes on; inquiries off; noindex):

```
PUBLIC_PREVIEW=true npm run build
```

- Common tasks: [docs/tasks/](docs/tasks/)
- Inquiry API and deployment: [docs/api-inquiry.md](docs/api-inquiry.md)
- Keys and accounts (names only): [docs/secrets-checklist.md](docs/secrets-checklist.md)
