# AGENTS.md — landing

Next.js static-export landing + blog → GitHub Pages
(`https://hieudoanm.github.io/companion.emotiv.com/`).

## Commands

```bash
pnpm install
pnpm dev                 # dev server on :3000
pnpm build               # static export → out/
pnpm lint                # eslint
pnpm typecheck           # tsc --noEmit
pnpm test                # vitest
pnpm format              # prettier --write .
```

## Structure

- `src/app/` — routes: `/` (single-page proposal site), `/blog`, `/blog/[slug]`;
  `globals.css` holds the daisyUI themes + prose vars.
- `src/components/molecules/` — shared Navbar/Hero/Features/CTA/Footer/
  ThemeToggle/SectionHead; `src/components/demo-visual.tsx` — canvas EEG
  simulation; `src/lib/posts.ts` — build-time Markdown blog loader.
- `blog/` — Markdown posts with optional `title`/`date`/`description`
  frontmatter; files under 50 words are skipped.
- `public/` — branding synced from `assets/branding` (`logo.svg`, `og.png`,
  `favicon.*`) — never edit by hand, run `assets/sync-assets.sh`.

## Conventions

- `output: "export"` must stay; `basePath`/`assetPrefix` are
  `/companion.emotiv.com` in production.
- **Monochrome discipline**: both daisyUI themes are pure grayscale (`oklch`
  chroma 0) — `open-emotiv-dark` (default) and `open-emotiv-light`. `primary` is
  the extreme neutral; no hues anywhere in theme tokens or hardcoded component
  colors.
- **Flat + fully rounded**: `--depth: 0`, `--noise: 0`,
  `--radius-field: 100rem`, `--radius-selector: 100rem`. Never use `btn-outline`
  — `btn-primary` for the main action, `btn-neutral` or `btn-ghost` for
  secondary.
- Icons: `react-icons/pi` (Phosphor) only.
- Blog prose uses `@tailwindcss/typography`; `--tw-prose-*` vars map to daisyUI
  theme tokens — keep them in sync when editing themes.
- No server features, API routes, or client data fetching.

## Validation

`pnpm lint && pnpm typecheck && pnpm test && pnpm build` — build must produce
`out/` with `/blog` and every `/blog/[slug]` prerendered.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may
all differ from your training data. Read the relevant guide in
`node_modules/next/dist/docs/` (resolved from this file's directory; in
monorepos the `next` package may not be visible from the repo root) before
writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at
`node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a
diff only re-creates the uncommitted change; committing it with your work keeps
the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during
`next dev` or `next build` are part of the `experimental.agentUpgrade` workflow.
Follow these reminders' instructions while respecting user instructions
declining upgrades.

<!-- END:nextjs-agent-upgrade -->
