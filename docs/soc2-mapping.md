# SOC 2 Trust Services Criteria Mapping

> **Important scope note:** SOC 2 (AICPA Trust Services Criteria) audits an **organization and the service it operates**—including its people, policies, hosting, networking, monitoring, and vendor management—not a standalone open-source library. `agent-SoT` cannot "pass" a SOC 2 audit on its own. This document maps how `agent-SoT` (as of `v1.8.0`) supports a host organization's SOC 2 controls, what remains the host's responsibility, and which gaps remain on the roadmap.

## Controls Mapping Table

| Criterion | Control Objective (Summary) | Status | Mechanism / Guidance |
|---|---|---|---|
| **CC6.1** | Logical access security over protected assets | **Supported by agent-SoT** (with host TLS) | HTTP MCP Bearer auth (`--token` or `--principals-file`), `?token=` rejected (HTTP 401), single-use SSE tickets (`POST /mcp/events/ticket`), non-loopback Origin CSRF guard, and fail-closed `authority_policy` (`v1.8.0`). Host provides TLS termination and token lifecycle management. |
| **CC6.2** | Register, authorize, and bind user/agent identities | **Supported by agent-SoT** (HTTP) / **Host responsibility** (IdP) | `--principals-file` binds HTTP Bearer tokens to server-side `{actor, role}` principals, rejects role/actor spoofing (JSON-RPC `-32003`), and records `actor_assurance: "token_bound"` on events. CLI/stdio record `actor_assurance: "self_asserted"`. Host manages identity provisioning and token rotation. |
| **CC6.3** | Role-based access & least privilege (including separation of duties) | **Supported by agent-SoT** | Declarative `authority_policy` rules (`allow`/`deny` by role, action, kind, subject, field), explicit deny precedence, `read_scopes` filtering, and `separation_of_duties` preventing self-approval of CRs/waivers and self-resolution of conflicts (`v1.8.0`). |
| **CC6.6 / CC6.7** | Restrict network boundaries and protect data in transit | **Host responsibility** | `agent-SoT` refuses non-loopback HTTP binding without auth, but does not terminate TLS. Host must place `sot.py mcp --http` behind TLS (reverse proxy / mTLS / private VPC). |
| **CC7.1 / CC7.2** | System monitoring, anomaly detection, and audit logging | **Supported by agent-SoT** (writes + optional HTTP reads) / **Host responsibility** (SIEM) | Every mutation is an immutable, timestamped, hash-chained event in `events/events.jsonl`. Optional HTTP `--audit-log <path>` (`v1.8.0`) appends JSONL records for every HTTP read and write request. Host ships logs to SIEM and alerts on failed auth / policy denials. |
| **CC7.3** | Detect unauthorized modification of historical records | **Supported by agent-SoT** | SHA-256 hash chain (`prev_hash`/`hash`), HMAC-SHA256 signed checkpoints (`sot.py checkpoint --signing-key-file`), external head anchoring (`sot.py anchor export` + `sot.py verify --anchor`), and fail-closed fork detection on `sync --pull`. |
| **CC8.1** | Authorize, assess, approve, and track changes to baselines | **Supported by agent-SoT** | Composable frozen discipline baselines (`sot.py baseline create --change-control enforce`), field-scoped Change Requests (`sot.py cr create --fields`), transitive impact analysis (`sot.py impact`), separation-of-duties approval, overlapping CR detection, partial-implementation rejection flags, and scoped waivers with expiry and residual risk (`v1.8.0`). |
| **CC3.2 / CC4.1** | Identify, assess, and continuously monitor risks and deviations | **Supported by agent-SoT** | Deterministic `view suspect` queue (document revisions, stale provenance, calc staleness, overlapping CRs, rejected partial CRs, waiver basis/condition/expiry/hierarchy flags), `view waivers` residual-risk register, and CI test suite across Python 3.10–3.13. |
| **A1.2 / A1.3** | Availability, backups, and disaster recovery | **Host responsibility** (with SoT tooling) | `agent-SoT` provides hash-verified portable backups (`sot.py export-bundle` / `import-bundle`), signed external anchors (`anchor export`), and follower replication (`sync --pull`). Host owns backup scheduling, off-site storage, RTO/RPO, and failover. |
| **C1.1** | Identify and restrict confidential information | **Supported by agent-SoT** (partial) / **Host responsibility** | `authority_policy.read_scopes` redacts restricted kinds/fields in role-scoped `context-pack`. Encryption at rest (disk/volume encryption) is the host's responsibility. |
| **C1.2** | Dispose of / erase confidential data per retention policy | **Gap / Roadmap** | The append-only hash-chained log has no built-in erasure or redaction mechanism yet. See *Honest Gap List* below. |
| **PI1.2 / PI1.4** | Processing integrity — complete, accurate, valid outputs | **Supported by agent-SoT** | Atomic write gate with JSON Schema validation, floor-layer requirement predicates, pinned vs live calculation currency (`pinned_freshness` / `live_freshness`), fresh provenance enforcement on value changes, and stale-read CAS guards (`--expected-version` / `--if-match`). |

## Honest Gap List

An auditor evaluating a service built on `agent-SoT` will ask about five areas where the current stdlib-only core either has a real gap or delegates to the host:

1. **Shared-key HMAC lacks per-signer non-repudiation (Gap / Roadmap).**
   - `v1.6.0` checkpoint and anchor signatures use HMAC-SHA256 with a shared external key because Python's standard library does not include asymmetric signing (Ed25519/ECDSA/RSA).
   - That proves the log was not silently rewritten without the signing key, **not** which individual human or agent approved a specific event.
   - **Roadmap option:** an optional external signer hook (e.g., shelling out to `ssh-keygen -Y sign`, `gpg`, or a host KMS/HSM plugin) that signs per-event or per-approval digests with per-principal asymmetric keys while keeping core zero-dependency.

2. **Read-access logging beyond HTTP mode (Partial / Roadmap).**
   - `v1.8.0` adds `sot.py mcp --http --audit-log <path>` to record JSONL entries for all HTTP read and write requests (including actor, role, `actor_assurance`, tool, and status).
   - Local CLI and stdio MCP reads are not centrally logged; hosts requiring full read auditing should expose the store exclusively through HTTP MCP with `--principals-file` and `--audit-log` forwarded to a SIEM.

3. **Encryption at rest and TLS in transit (Host responsibility).**
   - `events/events.jsonl`, materialized views, and snapshots are stored as plaintext JSON/Markdown on disk, and `mcp --http` serves plain HTTP.
   - **Host requirement:** store data on encrypted volumes (e.g., LUKS, EBS KMS, FileVault), restrict filesystem permissions, and terminate TLS at a reverse proxy or service mesh.

4. **Backups, replication, and disaster recovery (Host responsibility).**
   - `agent-SoT` is a local-first file store, not a managed HA database.
   - **Host guidance:** schedule periodic `sot.py export-bundle --out <backup.tar.gz>` snapshots to immutable object storage, publish signed `sot.py anchor export` records to an independent repository or bucket, and verify restores with `sot.py import-bundle --verify-only` + `sot.py verify --anchor`.

5. **Append-only immutability vs. data erasure & retention (Gap / Roadmap — case M12).**
   - Deleting or mutating an old event breaks the SHA-256 hash chain, which conflicts with GDPR/CCPA erasure requests or accidental secret/PII ingestion.
   - **Recommended design option (roadmap):** keep sensitive payloads or PII **outside** `events.jsonl` in encrypted external blobs referenced by content hash, encrypted with per-record keys ("crypto-shredding"). Destroying the key renders the payload unrecoverable, and a signed `redaction.recorded` event documents the erasure while keeping the hash chain 100% verifiable.
