# 11 — Deployment

## Desktop app

Two install paths (`scripts/`):

| Script             | What it does                                                                                                                                                                                                             | Requires            |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------- |
| `install-local.sh` | From a local clone: `--desktop` (default) runs `uv tool install packages/apps/desktop/qt` → `emotive-eeg-desktop` on PATH (`~/.local/bin`); `--dev` syncs dev deps and runs from source; `--landing` prints the site URL | `uv`                |
| `install.sh`       | Curl-pipe installer: downloads the repo tarball at `EMOTIVE_EEG_REF` (default `master`) and delegates to `install-local.sh`                                                                                              | `curl`, `tar`, `uv` |

```bash
# From source
./scripts/install-local.sh            # installs emotive-eeg-desktop
./scripts/install-local.sh --dev      # run from source, no install
emotive-eeg-desktop                   # launch

# Via curl
curl -fsSL https://raw.githubusercontent.com/hieudoanm/emotive.eeg/master/scripts/install.sh | sh
EMOTIVE_EEG_MODE=dev curl -fsSL …/install.sh | sh   # run-from-source mode
```

There are **no binary releases yet** — the app installs from source via
`uv` (which resolves Python + wheels itself). A packaged `.app`/release
asset is a post-grant milestone once the hardware pipeline is proven.

### Platform notes

- **macOS/Linux:** PySide6 wheels install cleanly; Qt Quick renders via
  the system GL.
- **Windows:** same uv path; no platform-specific code exists yet.
- LSL backend needs `uv add pylsl`-style optional extra (documented in
  `docs/12-operations.md`).

## Landing site

- Next.js static export → `packages/landing/out/` → GitHub Pages at
  `https://hieudoanm.github.io/emotive.eeg/` (`basePath`/`assetPrefix`
  `/emotive.eeg` in production).
- CI deploys automatically on `master` pushes (`landing-deploy` job in
  `.github/workflows/ci.yaml`).
- Blog posts: drop `*.md` into `packages/landing/blog/` — no code change
  needed (optional `title`/`date`/`description` frontmatter; files under
  50 words are skipped).

## Branding assets

`assets/branding/svg/` is canonical → `./assets/svg-to-png.sh` renders
PNGs → `./assets/sync-assets.sh` copies into `packages/landing/public/`
(logo, og, favicon). Requires `rsvg-convert` + `magick`.
