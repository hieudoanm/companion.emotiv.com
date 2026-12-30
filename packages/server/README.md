# Emotiv Companion Hub — self-hosted team server

The self-hosted answer to Emotiv Cloud's managed infrastructure: a team session
archive with member tokens, shared lab visibility, and an admin console — in a
single small container with **zero dependencies** beyond the Python standard
library. You own the host; nothing touches a third party.

## Run with Docker

```bash
cd packages/server
cp .env.example .env    # set HUB_ADMIN_TOKEN to a long random string
docker compose up -d --build
```

Or without compose:

```bash
docker build -t openemotiv-hub .
docker run -d --name hub -p 8770:8770 \
  -e HUB_ADMIN_TOKEN="$(openssl rand -hex 24)" \
  -v hub-data:/data openemotiv-hub
```

## Use

1. Open `http://your-host:8770/admin`, enter the admin token, mint a member
   token per researcher — the raw token is shown **exactly once**.
2. Point the desktop app at the hub (Settings → Team server) with a member
   token; publishing a session uploads it to the shared lab archive.
3. `http://your-host:8770/` is the lab console: every member sees the team's
   archived sessions — collaboration without a cloud account.
4. Enable **Relay** in the desktop's Settings → Team server and the hub becomes
   the anywhere rendezvous: the desktop publishes live session state, and phones
   open `http://your-host:8770/companion`, pair with any member token, and watch
   or control the session from anywhere in the world — no shared LAN required.
   With several desktops publishing, pick the session with
   `#token=…&pub=<member>`; the console lists live publishers.

## API

| Endpoint                      | Auth        | Purpose                             |
| ----------------------------- | ----------- | ----------------------------------- |
| `GET /health`                 | none        | probe                               |
| `POST /v1/sessions`           | member      | upload a session export             |
| `GET /v1/sessions`            | member      | list the lab archive                |
| `GET /v1/sessions/{id}`       | member      | download a full export              |
| `DELETE /v1/sessions/{id}`    | owner/admin | remove a session                    |
| `GET /v1/members`             | member      | lab member listing                  |
| `POST /v1/admin/tokens`       | admin       | mint a member token (returned once) |
| `DELETE /v1/admin/tokens/{m}` | admin       | revoke a member                     |
| `POST /v1/relay/publish`      | member      | desktop publishes a live snapshot   |
| `GET /v1/relay`               | member      | live publisher listing              |
| `GET /v1/relay/commands`      | member      | publisher drains its command queue  |
| `GET /v1/status`              | member      | relayed live session status         |
| `GET /v1/metrics/latest`      | member      | relayed live metrics                |
| `GET /v1/events`              | member      | relayed live events (`?limit=`)     |
| `POST /v1/markers`            | member      | enqueue a marker for the desktop    |
| `POST /v1/session/start`      | member      | enqueue session start               |
| `POST /v1/session/stop`       | member      | enqueue session stop                |
| `GET /companion`              | none        | companion PWA — installable shell   |

The relayed `/v1/*` GET endpoints mirror the desktop LAN API contract exactly,
so the same companion page works unchanged against both the desktop (LAN) and
the hub (anywhere). Commands never execute on the hub — they queue for the
owning desktop, which drains and executes them on its own GUI thread.

## Design notes

- Sessions are content-addressed — identical uploads deduplicate and any
  corruption is detectable; the archive is plain JSON in a volume, so backup is
  a file copy.
- Only token **hashes** are stored; a stolen data directory leaks no
  credentials. The admin token arrives through the environment, never disk.
- Member tokens are the self-hosted analog of lab token pooling: one lab, many
  members, per-member attribution and revocation.
- Live relay state is memory-only and ephemeral: a publisher that goes silent
  for fifteen seconds is reported offline, so a closed laptop never presents a
  ghost session. Nothing live touches the disk.
- The companion is a standards-based PWA: installable to the home screen,
  offline shell via service worker, live data never cached. No app store, no
  signing account, no review gate — the same zero-install philosophy as the LAN
  pairing, now reachable from anywhere.
- For access from anywhere, put the container behind your usual TLS reverse
  proxy (Caddy/nginx/Traefik) — the hub speaks plain HTTP and trusts the edge to
  terminate TLS, exactly like every self-hosted service.

## Tests

```bash
python -m pytest tests/
```
