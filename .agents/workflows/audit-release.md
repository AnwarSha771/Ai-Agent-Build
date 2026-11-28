# Audit Release Workflow (`/audit-release`)

Run a structured multi-version release & bug-fix intelligence audit across local `./releases/` files, a connected GitHub repository (`owner/repo`), or both.

## Instructions

1. **Activate Persona & Skill**
   - Follow `.agents/agents.md` and `.agents/skills/release-audit/SKILL.md`.
   - Identify the target source (`./releases/`, GitHub `owner/repo`, or both) and optional `--from` / `--to` version bounds from the user's request.

2. **Resolve Strict Semantic Version Order**
   - For local releases, run:
     ```bash
     python .agents/skills/release-audit/scripts/version_chain.py ./releases
     ```
     (On Windows if `python` hits the `WindowsApps` Store stub, run `powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/release-audit/scripts/version_chain.ps1 ./releases`.)
   - For GitHub repositories, use GitHub MCP tools to list all releases and tags and sort them strictly by semantic version (`vX.Y.Z`).

3. **Inspect Every Version Sequentially**
   - Read every intermediate release from base to target/latest without skipping any version.
   - When auditing GitHub releases with incomplete notes, use GitHub MCP to inspect linked PRs, closed bug issues, and tag-to-tag commit diffs.

4. **Produce Required Deliverables**
   - Build the **Bug-Fix Traceability Matrix** (`Bug ID / Title`, `First Reported / Introduced In`, `Fixed In`, `Affected Modules / Components`, `Status`, `Action Required`).
   - Flag all **Regressions** and **Breaking Changes** with exact version citations.
   - Conclude with a **Prioritized Necessary Actions Checklist** covering config updates, migrations, regression tests, and code changes.

5. **Save & Follow Up**
   - Write the full Markdown audit report into `./reports/`.
   - Summarize key findings, link the generated report, and execute any requested follow-up tasks (patch notes, regression test checklists, or config updates).
