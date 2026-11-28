# Release Audit Report: `v0.0.1` to `v1.0.1`

## 1. Audit Metadata & Inspected Version Chain

- **Local Source Directory:** `./releases/`
- **GitHub Repository Context:** `AnwarSha771/Ai-Agent-Build` (`https://github.com/AnwarSha771/Ai-Agent-Build.git`)
- **Ordered Version Chain Inspected (Local):** `v0.0.1 -> v0.0.2 -> v1.0.1` (3 releases, 0 intermediate versions skipped)
- **GitHub Remote Status / Evidence Gap:** `git ls-remote` and `origin/main` inspection show `0` Git tags/releases on `AnwarSha771/Ai-Agent-Build` (commits: `eae9cf3` Initial commit, `7d3c5d4` Release & Bug-Fix Intelligence Agent), and no GitHub MCP server is currently mounted in this session. All findings below are grounded in `./releases/v0.0.1.md`, `./releases/v0.0.2.md`, and `./releases/v1.0.1.md`.

---

## 2. Executive Summary

- **Versions Audited:** 3 (`v0.0.1`, `v0.0.2`, `v1.0.1`)
- **Total Bugs Traced:** 6 (`BUG-101` – `BUG-106`)
  - **Fixed:** 4 (`BUG-101`, `BUG-103`, `BUG-105`, `BUG-106`)
  - **Regressed:** 1 (`BUG-102`)
  - **Partially Fixed:** 1 (`BUG-104`)
- **Breaking Changes:** 2 (`BC-01`, `BC-02` in `v1.0.1`)
- **Upgrade Readiness Assessment:** **BLOCKED (`P0`)** — Do not promote `v1.0.1` to production without patching the `BUG-102` UTF-8 webhook signature regression and applying the `BC-01` / `BC-02` configuration and client migrations.

---

## 3. Bug-Fix Traceability Matrix

| Bug ID / Title | First Reported / Introduced In | Fixed In | Affected Modules / Components | Status | Action Required |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BUG-101:** `NullPointerError` when `user.profile` is omitted during onboarding | `v0.0.1` (`releases/v0.0.1.md`, PR #14) | `v0.0.1` (`releases/v0.0.1.md`, PR #14) | `api/onboarding` | `Fixed` | Maintain unit/regression coverage for omitted `user.profile` payloads (`P2`). |
| **BUG-102:** Webhook HMAC-SHA256 signature verification fails on multi-byte UTF-8 payloads | `v0.0.1` (`releases/v0.0.1.md`) | `v0.0.2` (`releases/v0.0.2.md`, PR #42); **regressed in `v1.0.1`** (`releases/v1.0.1.md`, PR #115) | `webhooks/signature` | `Regressed` | **P0:** Patch `WEBHOOK_SIGNING_VERSION=v2` canonicalizer to sign raw UTF-8 bytes (`ensure_ascii=False` / raw buffer) and add UTF-8 signing regression test. |
| **BUG-103:** Rate-limiter counters reset prematurely on worker restarts | `v0.0.1` (`releases/v0.0.1.md`) | `v0.0.2` (`releases/v0.0.2.md`, PR #45) | `middleware/ratelimit` | `Fixed` | Verify Redis availability and atomic `INCR`/`PEXPIRE` behavior in staging (`P2`). |
| **BUG-104:** CSV export silently truncates beyond row cap without cursor pagination | `v0.0.1` (`releases/v0.0.1.md`) | `v0.0.2` partial (`releases/v0.0.2.md`, PR #48: cap raised 10k -> 100k + `X-Total-Count`) | `exports/csv` | `Partially Fixed` | **P1:** Implement `next_cursor` pagination for exports >100,000 rows and add boundary tests. |
| **BUG-105:** Concurrent browser tab token refreshes trigger spurious `401 Unauthorized` | `v0.0.2` (`releases/v0.0.2.md`) | `v1.0.1` (`releases/v1.0.1.md`, PR #112) | `auth/session` | `Fixed` | Add concurrent refresh-token integration test verifying distributed Redis lock (`P1`). |
| **BUG-106:** WebSocket registry memory leak on abrupt client disconnects | `v1.0.1` (`releases/v1.0.1.md`, PR #118) | `v1.0.1` (`releases/v1.0.1.md`, PR #118) | `realtime/ws-registry` | `Fixed` | Add disconnect-without-close-frame soak test (`P2`). |

---

## 4. Regressions & Unresolved Risks

### 1. Regression: `BUG-102` — Webhook HMAC-SHA256 UTF-8 Signature Failure
- **Timeline:**
  - Reported in `v0.0.1` (`releases/v0.0.1.md`).
  - Fixed in `v0.0.2` (`releases/v0.0.2.md`, PR #42) by hashing the raw UTF-8 byte buffer instead of re-serialized JSON.
  - **Regressed in `v1.0.1`** (`releases/v1.0.1.md`, PR #115): The `WEBHOOK_SIGNING_VERSION=v2` canonicalizer re-serializes parsed JSON via `json.dumps()` prior to HMAC-SHA256 signing, causing signature mismatches on payloads containing multi-byte UTF-8 characters.
- **Impact:** Downstream webhook consumers fail signature verification on internationalized/UTF-8 payloads in `v1.0.1`.

### 2. Unresolved Partial Fix: `BUG-104` — CSV Export Cap at 100,000 Rows
- **Timeline:**
  - Reported in `v0.0.1` at 10,000 rows (`releases/v0.0.1.md`).
  - Partially fixed in `v0.0.2` (PR #48) by raising the streaming cap to 100,000 rows and adding `X-Total-Count`.
  - Still partial in `v1.0.1` (`releases/v1.0.1.md`): `next_cursor` pagination remains unimplemented for datasets exceeding 100,000 rows.

---

## 5. Breaking Changes & Upgrade Impact

### `BC-01` (`v1.0.1`) — Legacy Auth Removal & `config/auth.yaml` Schema Change
- **Affected Modules:** `auth/session`, `config/auth.yaml`
- **Details (`releases/v1.0.1.md`):**
  - Removed deprecated `X-Auth-Token` header support and `AUTH_MODE=legacy` fallback.
  - Renamed `config/auth.yaml` key `session.ttlMinutes` to `session.ttlSeconds`.
- **Upgrade Impact:** Legacy clients sending `X-Auth-Token` or environments relying on `AUTH_MODE=legacy` will fail authentication. Leaving `session.ttlMinutes` unmigrated will break or misconfigure session TTLs.

### `BC-02` (`v1.0.1`) — Outbound Webhook Payload v2 & Signing Flag
- **Affected Modules:** `webhooks/dispatcher`, `webhooks/signature`
- **Details (`releases/v1.0.1.md`):**
  - Upgraded outbound webhook schema to `v2`, wrapping payload fields under `data.attributes`.
  - Requires `WEBHOOK_SIGNING_VERSION=v2` in service environment configs.
- **Upgrade Impact:** Existing webhook consumers parsing top-level v1 payload fields will fail until updated for `data.attributes`.

---

## 6. Prioritized Necessary Actions Checklist

### P0 — Critical / Upgrade Blockers
- [ ] **[P0][Code Change]** Fix the `BUG-102` regression in `webhooks/signature` (`WEBHOOK_SIGNING_VERSION=v2`, PR #115) so HMAC-SHA256 signs the exact UTF-8 payload bytes transmitted rather than re-serialized `json.dumps()` output.
- [ ] **[P0][Regression Test]** Add automated webhook signing & verification tests covering multi-byte UTF-8 characters (`é`, `€`, emoji, CJK) under `WEBHOOK_SIGNING_VERSION=v2`.
- [ ] **[P0][Config Update]** Update `config/auth.yaml` across all environments to rename `session.ttlMinutes` to `session.ttlSeconds` (multiply existing value by `60`) and remove `AUTH_MODE=legacy` (`BC-01`, `v1.0.1`).
- [ ] **[P0][Config Update]** Set `WEBHOOK_SIGNING_VERSION=v2` in service environment configurations (`BC-02`, `v1.0.1`).
- [ ] **[P0][Migration]** Migrate all API clients from `X-Auth-Token` to `Authorization: Bearer <token>` (`BC-01`) and update webhook consumers to parse `data.attributes` (`BC-02`) prior to `v1.0.1` rollout.

### P1 — High Priority
- [ ] **[P1][Code Change]** Complete `BUG-104` in `exports/csv` by implementing `next_cursor` pagination for exports exceeding 100,000 rows.
- [ ] **[P1][Regression Test]** Add concurrent token-refresh integration tests for `BUG-105` (`auth/session`) and large-dataset (`>100,000` rows) cursor pagination tests for `BUG-104` (`exports/csv`).

### P2 — Medium / Follow-Up
- [ ] **[P2][Regression Test]** Add WebSocket abrupt-disconnect soak tests (`BUG-106`, `realtime/ws-registry`), onboarding omitted-`user.profile` tests (`BUG-101`, `api/onboarding`), and Redis restart persistence checks (`BUG-103`, `middleware/ratelimit`).
- [ ] **[P2][Config Update]** Connect a GitHub MCP server in Antigravity and publish GitHub releases/tags (`v0.0.1`, `v0.0.2`, `v1.0.1`) on `AnwarSha771/Ai-Agent-Build` if you want remote PR/issue/commit-diff auditing in addition to local `./releases/`.
