# Legacy Modernization Skill

A portable **Agent Skill (`SKILL.md`)** that guides **your own LLM and IDE** (Claude Code, GitHub Copilot, OpenCode, Codex, Antigravity) through a disciplined **6-stage Human-in-the-Middle (HITL) legacy modernization lifecycle**.

> **Core Principle:** Keep **100% of business logic unchanged** (proven by deterministic `RULE-*` provenance & parity fixtures) while **elevating UI, UX, performance, and security** beyond the legacy application.

## 6-Stage HITL Lifecycle

1. **Parse & Extract Logic** — Inventory legacy artefacts, exclude sensitive paths (`.env`), extract deterministic `RULE-*` rules and open business questions.
2. **Document Legacy App** — Produce `LEGACY_ARCHITECTURE.md` and `LEGACY_FUNCTIONALITIES.md`.
3. **Plan Modern Architecture** — Map legacy rules to target stack layers and backward-compatible data strategies.
4. **Create Plan Document** — Emit `MODERNIZATION_PLAN.md` (architecture, design, epics, user stories) and `client_approval.json`.
5. **Client Approval Gate (HITL)** — **STOP** until the client reviews the plan and answers open questions.
6. **Develop & Verify** — Build inside `modernized/<project-name>/{backend,frontend}`, upgrade UI/UX/performance/security, and validate Coverage Gate (`COV-001`–`COV-005`) + parity fixtures.

## Clone the Skill

```bash
git clone https://github.com/Sonooo/legacy-modernization-skill.git
cd legacy-modernization-skill
```

## Use with Your AI Tool

### 1. Claude Code
Copy the skill into your project (`.claude/skills/`) or globally (`~/.claude/skills/`):

```bash
# Project-level
mkdir -p .claude/skills
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization .claude/skills/

# Global (all projects)
mkdir -p ~/.claude/skills
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization ~/.claude/skills/
```

Prompt inside Claude Code:
> *"Modernize this legacy application using the `legacy-modernization` skill."*

---

### 2. GitHub Copilot (VS Code)
Copy the skill into your repository's `.github/copilot-instructions.md` (or reference `SKILL.md` in `.github/instructions/`):

```bash
mkdir -p .github
cp /path/to/legacy-modernization-skill/skills/legacy-modernization/SKILL.md .github/copilot-instructions.md
```

*(Optional)* Keep the checklists alongside it for reference:
```bash
mkdir -p .github/legacy-modernization
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization/{references,templates} .github/legacy-modernization/
```

Prompt inside Copilot Chat:
> *"Follow `.github/copilot-instructions.md` to analyze and modernize this legacy repository stage by stage. Stop at Stage 5 for my approval."*

---

### 3. OpenCode
Add the skill to your project or global OpenCode config:

```bash
# Project-level
mkdir -p .opencode/skills
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization .opencode/skills/

# Or reference in AGENTS.md at project root
cp /path/to/legacy-modernization-skill/skills/legacy-modernization/SKILL.md AGENTS.md
```

Prompt inside OpenCode:
> *"Use the `legacy-modernization` skill to execute Stages 1–4 and pause at Stage 5 for approval."*

---

### 4. OpenAI Codex (CLI / App)
Copy the skill into Codex's skills folder or `AGENTS.md`:

```bash
# Global Codex skills directory
mkdir -p ~/.codex/skills
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization ~/.codex/skills/

# Or project-level AGENTS.md
cp /path/to/legacy-modernization-skill/skills/legacy-modernization/SKILL.md AGENTS.md
```

Run in your legacy project root:
```bash
codex "Use the legacy-modernization skill to modernize this repo. Complete Stages 1-4 first and stop at Stage 5 for my approval."
```

---

### 5. Antigravity
Copy the skill into your global or workspace skills directory:

```bash
# Global (all workspaces)
# macOS / Linux:
mkdir -p ~/.gemini/antigravity/skills
cp -r /path/to/legacy-modernization-skill/skills/legacy-modernization ~/.gemini/antigravity/skills/

# Windows (PowerShell):
New-Item -ItemType Directory -Force "$HOME\.gemini\antigravity\skills" | Out-Null
Copy-Item -Recurse -Force ".\skills\legacy-modernization" "$HOME\.gemini\antigravity\skills\"
```

Prompt inside Antigravity:
> *"Modernize this legacy application using the `legacy-modernization` skill."*

---

## Repository Structure

```
legacy-modernization-skill/
├── skills/legacy-modernization/
│   ├── SKILL.md                     # Main 6-stage HITL instructions
│   ├── references/
│   │   ├── lifecycle.md             # Stage exit criteria & guardrails
│   │   ├── security_checklist.md    # Secrets, mass assignment, CORS, legacy hash upgrade
│   │   └── ux_performance.md        # UI/UX & performance elevation rubric
│   └── templates/
│       ├── MODERNIZATION_PLAN.md    # Stage 4 plan template
│       └── client_approval.json     # Stage 5 HITL sign-off record
└── README.md
```

## Companion Agent Repo

For the optional deterministic Python validator agents (`inventory_agent`, `rule_extraction_agent`, `documentation_agent`, `planning_agent`, `approval_agent`, `coverage_gate`, `parity_runner`), see [legacy-modernization-agent](https://github.com/Sonooo/legacy-modernization-agent).
