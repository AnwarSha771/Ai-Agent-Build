---
name: release-audit
description: >-
  Audit product releases across multiple semantic versions using local release
  files in ./releases/ and/or connected GitHub repositories via GitHub MCP.
  Use when asked to audit releases, trace bug fixes across intermediate
  versions, detect regressions or breaking changes, or generate release action
  checklists and reports.
---

# Release & Bug-Fix Intelligence Audit

Perform a thorough, sequential multi-version release audit across every semantic version from a base release to a target/latest release. Never skip intermediate versions.

## 1. Determine Audit Scope & Sources

Clarify (from the user prompt or workspace defaults):
- **Source Mode**:
  - **Local**: Release files in `./releases/`
  - **GitHub**: Repository `owner/repo` via connected GitHub MCP tools (defaults to `AnwarSha771/Ai-Agent-Build` if omitted)
  - **Hybrid**: Both local `./releases/` and GitHub `owner/repo` cross-referenced
- **Version Range**:
  - Base version (default: earliest version in the resolved chain)
  - Target version (default: latest stable version in the resolved chain)

## 2. Resolve the Ordered Version Chain

### Local Resources
Run the semantic version helper script first so versions such as `v0.0.10` sort strictly after `v0.0.2`:

```bash
python .agents/skills/release-audit/scripts/version_chain.py ./releases
```

On Windows environments where `python` points to the Microsoft Store `WindowsApps` stub, run the included PowerShell wrapper instead:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/release-audit/scripts/version_chain.ps1 ./releases
```

Optionally pass `--from <base>` and `--to <target>` (or `--json` for structured output). Inspect **every** listed file in the exact printed order.

### GitHub Resources (via GitHub MCP)
When the user specifies a GitHub repository (`owner/repo`):
1. Use the connected GitHub MCP tools to list all releases and tags for `owner/repo`.
2. Sort all discovered tags/releases in strict semantic version order (`vMAJOR.MINOR.PATCH`).
3. Filter to the inclusive chain from the base version through the target/latest version without skipping any intermediate tag or release.
4. For **each** version `vN` in the chain:
   - Fetch the GitHub release notes and metadata.
   - Fetch linked pull requests and closed bug issues (by milestone, release notes references, PR labels/titles, or merge window between `v(N-1)` and `vN`).
   - If release notes are missing, sparse, or ambiguous, fetch the commit diff / compare view between `v(N-1)` and `vN` via GitHub MCP to identify undocumented bug fixes, reverts, dependency bumps, or breaking changes.

## 3. Sequential Inspection & Regression Detection

Read every version in the resolved chain from oldest to newest and maintain a running state of all bugs, modules, and interfaces:
1. Record when each bug is first reported, introduced, or acknowledged.
2. Record the exact version where a fix lands, along with affected modules/components and evidence references (filename/section or GitHub PR/issue/commit).
3. Cross-check every previously fixed bug against all **subsequent** versions:
   - Mark `Regressed` if a later release reverts the fix, reintroduces the symptom, breaks the same module/behavior in Known Issues/commits, or breaks dependent callers.
   - Mark `Partially Fixed` if a fix only covers part of the bug, requires a follow-up patch, or leaves known edge cases unresolved.
   - Mark `Fixed` only if the fix remains intact through the target/latest version.
4. Record all **Breaking Changes** (API signatures, auth flows, config keys, environment variables, database schemas, CLI flags, or dropped support) with exact version citations and migration impact.

## 4. Required Output Sections

Every audit output and saved report must contain these sections:

1. **Audit Metadata & Inspected Version Chain**
   - Source (`./releases/`, `owner/repo`, or both), exact ordered version chain (`vA -> vB -> ... -> vZ`), and any incomplete release notes or gaps observed.
2. **Executive Summary**
   - Total versions audited, total bugs traced, counts of `Fixed` / `Regressed` / `Partially Fixed`, count of breaking changes, and overall upgrade readiness risk.
3. **Bug-Fix Traceability Matrix**
   Use this exact table structure:

   | Bug ID / Title | First Reported / Introduced In | Fixed In | Affected Modules / Components | Status | Action Required |
   | :--- | :--- | :--- | :--- | :--- | :--- |

   - Allowed `Status` values: `Fixed`, `Regressed`, `Partially Fixed`.
   - Cite exact versions and evidence references in every row.
4. **Regressions & Unresolved Risks**
   - Detailed breakdown of any `Regressed` or `Partially Fixed` items, explaining which version introduced the fix, which later version caused the regression, and the exact technical impact.
5. **Breaking Changes & Upgrade Impact**
   - Version-by-version list of breaking changes, affected surfaces, and exact migration steps required.
6. **Prioritized Necessary Actions Checklist**
   - Ordered by priority (`P0` Immediate / Blocker, `P1` High, `P2` Medium / Follow-up) and tagged by category (`[Config Update]`, `[Migration]`, `[Regression Test]`, `[Code Change]`):
     - `- [ ] **[P0][Regression Test]** ...`
     - `- [ ] **[P0][Migration]** ...`

## 5. Save Report & Support Follow-Up Tasks

1. Save the full audit report as a clean Markdown file in `./reports/`, e.g.:
   - `./reports/audit-local-<base>-to-<target>.md`
   - `./reports/audit-<owner>-<repo>-<base>-to-<target>.md`
2. Present a concise summary in your reply with a clickable link to the saved report and highlight P0 actions.
3. Ask or execute any follow-up tasks requested by the user (e.g., drafting patch notes, writing regression test checklists, updating config files, or generating migration scripts).
