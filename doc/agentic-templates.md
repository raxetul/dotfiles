---
status: source-of-truth
maintainer: raxetul@gmail.com
claude-rule: "Agent templates live ONLY in ${AGENT_TEMPLATES_DIR} (default ${HOME}/gel-ort/agentic-templates) — a PRIVATE git repo of its own, like ${AGENT_SKILLS_DIR}. They are never copied into this public repo or any project repo. This repo only references them: the global CLAUDE.md 'Agent templates' section, and scripts/agent-repos, which warns (exit 0, never an error) when the skills or templates repo is missing. Keep this doc in lockstep with scripts/agent-repos and the callers in setup.sh and scripts/update-dotfiles. NEVER put real account names, hosts, URLs or keys in this doc — use <owner> placeholders."
---

# Agent templates — the private repo agents read first

`agentic-templates` is a private git repo of human-readable templates for code, docs, reports and benchmarks.
It also holds three rule files that agents must follow. It sits beside the private skills repo. See
[agent-skills.md](agent-skills.md).

Templates carry knowledge, like skills do. They stay private. This public repo never contains them. It only
*references* them.

## At a glance

| Item | Value |
| --- | --- |
| Location | `${AGENT_TEMPLATES_DIR}` (default `${HOME}/gel-ort/agentic-templates`) |
| Visibility | Private. Never copy it into a public repo |
| Owner | You. Each user keeps their own repo (`<owner>/agentic-templates`) |
| Read by | Claude Code, through the global `CLAUDE.md` "Agent templates" section |
| Checked by | `scripts/agent-repos check` |

## Layout

| Path (in the templates repo) | Purpose |
| --- | --- |
| `AGENTS.md` | Entry point. Rules for agents. Agents read it first. |
| `STYLE.md` | The one coding style. Templates link to its rule IDs. |
| `SDD.md` | Spec-driven development. Requirement analysis comes first. |
| `spec/` | Requirements, analysis, feature spec, plan, tasks. |
| `docs/` | Project docs: six pillars, runbook, how-to. |
| `reports/` | Status, test, review, incident and benchmark reports. |
| `benchmarks/` | Benchmark method, spec template, runnable sample. |
| `web/` | Web stacks: NestJS, Spring Boot, React, Rust Loco. |
| `devops/` | Docker, Kubernetes, Terraform, Ansible. Listed in the README; not on `main` yet. |
| `embedded/` | Linux kernel, Zephyr, FreeRTOS, bare MCU, Yocto. Listed in the README; not on `main` yet. |
| `patterns/` | Design patterns (strategy, factory, builder, ...). Planned. |

The templates repo's `README.md` is the source of truth for its layout (DRY). This table is a summary only.
When the two differ, the `README.md` wins.

## How agents use it

```mermaid
flowchart LR
    T[Task: code, docs,<br/>report, benchmark] --> E{AGENT_TEMPLATES_DIR<br/>exists?}
    E -->|yes| R[Read AGENTS.md<br/>follow STYLE.md + SDD.md]
    E -->|no| W[Say so once,<br/>continue]
```

- Agents read `${AGENT_TEMPLATES_DIR}/AGENTS.md` before they write code, docs, reports or benchmarks.
- Agents may *propose* a template change. They never edit a template without permission.
- If the folder is missing, the agent says so once and continues.

## The warning

`scripts/agent-repos check` prints a `WARNING` when `${AGENT_SKILLS_DIR}` or `${AGENT_TEMPLATES_DIR}` is
missing or is not a git repo. It says what the repo is for and how to set it up. It always exits 0.
It stays silent when both repos exist. It needs no network and no GitHub access.

| Caller | When |
| --- | --- |
| `setup.sh` | Last step, every profile (also `--light`). `install.sh` always ends in `setup.sh`, so it is covered. |
| `scripts/update-dotfiles` | Last `configurations` stage `agent-repos`. Run alone with `--only=agent-repos`. |

```sh
scripts/agent-repos check    # warn if a repo is missing
scripts/agent-repos paths    # print the two resolved paths
```

The check only reads. `--dry-run` does not change it.

## Set up your own

1. Create a private repo for your templates, or clone the one you already have:

   ```sh
   git clone <your-private-templates-url> "${HOME}/gel-ort/agentic-templates"
   # or, to start empty:
   git init "${HOME}/gel-ort/agentic-templates"
   ```

2. Keep the repo on a private remote. A repo with no backup is lost with the disk.
3. To use another path, export `AGENT_TEMPLATES_DIR=<path>` in your shell setup. Do the same for
   `AGENT_SKILLS_DIR` if your skills repo is elsewhere.
4. Run `scripts/agent-repos check`. No output means both repos are found.

## Why `scripts/agent-repos`, not `scripts/agent-skills`

`scripts/agent-skills` manages one repo: init, mirror, bundle, vendor. The check covers two repos and has no
side effect. A separate small script keeps `agent-skills` focused. The default path for
`AGENT_TEMPLATES_DIR` lives in `scripts/agent-repos` only.
