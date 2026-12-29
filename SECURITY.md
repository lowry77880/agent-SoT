# Security Policy

## Supported Versions

`agent-SoT` is maintained on the `main` branch and tagged releases (`v1.x`).

## Threat Model

Understanding what the append-only hash chain does and does not protect against:

- **What the hash chain alone protects against:** accidental corruption, truncated writes, single-event tampering without recomputing downstream hashes, and silent history rewrites on **synced followers** (`sync --pull` / `remote_pull` enforces fail-closed fork detection against the follower's last known head).
- **What an unsigned, unanchored hash chain does NOT protect against:** anyone with direct write access to a **lone store** can rewrite historical events and recompute every `prev_hash` and `hash` in `events/events.jsonl`, leaving an internally self-consistent log.
- **How `v1.6.0` closes that gap (stdlib only):**
  1. **HMAC-SHA256 signed checkpoints:** pass `--signing-key-file <path>` (or set `SOT_SIGNING_KEY_FILE` / `SOT_SIGNING_KEY`) to `sot.py checkpoint`. Keys live strictly outside the store and are never written into events; checkpoints record only a 16-hex-char `key_id` fingerprint and `signature`.
  2. **External head anchoring:** run `sot.py anchor export --out <external-path>` to emit a compact signed anchor record (`head_event_id`, `head_seq`, `head_hash`, `event_count`, `state_hash`, `timestamp`, `key_id`, `signature`), and store it somewhere the store writer cannot silently edit — for example, a signed git tag or commit in a separate repository, a GitHub Release asset, or a separate host. Verify later with `sot.py verify --anchor <external-path>` (replays the full chain and fails clearly if history was rewritten, truncated, or forked, or if the key/signature does not match).
  3. **Backward compatibility:** `sot.py verify` reports unsigned checkpoints as a warning, not an error, so existing stores continue to work.
- **HTTP MCP authentication (`sot.py mcp --http`):**
  - When `--token` / `SOT_MCP_TOKEN` is set, all endpoints require `Authorization: Bearer <token>`.
  - Query parameter `?token=` is **always rejected** (`HTTP 401`) so bearer tokens never leak into proxy or access logs.
  - Clients that cannot set custom headers on `EventSource` (such as browsers) authenticate with `Authorization: Bearer` to `POST /mcp/events/ticket` to mint a short-lived (60 s), single-use, session-scoped ticket valid only on `GET /mcp/events?ticket=<ticket>`.
  - Tokens and tickets are never written to server logs or echoed in error responses.

## Reporting a Vulnerability

If you discover a security vulnerability (for example, in the HTTP MCP server, authentication token handling, path traversal checks, checkpoint/anchor verification, or bundle import verification):

1. **Preferred:** Use [GitHub Private Vulnerability Reporting](https://github.com/lowry77880/agent-SoT/security/advisories/new) so the issue can be reviewed and patched before public disclosure.
2. **Alternative:** If private reporting is unavailable or the issue is low-severity / non-exploitable, open a [GitHub Issue](https://github.com/lowry77880/agent-SoT/issues) describing the behavior and reproduction steps.

Please include the Python version, `agent-SoT` commit or release tag, and minimal steps to reproduce.
