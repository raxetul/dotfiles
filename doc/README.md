# Documentation index

This folder has one doc for each significant artifact: the package inventory, the theming palette, and the
reference for each command and each hook. The frontmatter `claude-rule:` on each page is a contract. When an agent
edits the source of a doc, the agent edits the doc too.

## Architecture at a glance

```mermaid
graph TD
    SU[setup.sh]
    SU -->|macOS| B["brew bundle<br/>packages/Brewfile"]
    SU -->|Linux| L["distro detect<br/>via /etc/os-release"]
    L -->|apt| LA["packages/apt.list<br/>+ apt-desktop.list"]
    L -->|pacman| LP["packages/pacman.list<br/>+ pacman-desktop.list"]
    L -->|dnf| LD["packages/dnf.list<br/>+ dnf-desktop.list"]
    L -->|fallback| LF[aur.list / snap.list]

    SU --> SL["scripts/symlinks.sh<br/>install"]
    SL --> CFG["configurations/&lt;app&gt;/"]
    SL --> HOME["~/.config/, ~/.vimrc, ~/.zshrc, …"]

    SU --> SH[chsh -s zsh]
    SU --> LH[lefthook install]
```

## Top-level

| File                | Doc                                  |
| ------------------- | ------------------------------------ |
| `setup.sh`          | (this README) — bootstrap entrypoint |
| `scripts/symlinks.sh` | (inline help via `--help`) — symlink driver |
| `scripts/update-dotfiles` | (inline help) — refresh entrypoint |
| `scripts/dotfiles-state.sh` | [state-management.md](state-management.md) — realized-state ledger |
| `scripts/uninstall.sh` | (inline help via `--help`) — one-pass uninstall: symlinks + ledger-recorded plugins/bootstraps + `.path` segments + rmdir-only empty-dir pruning, optional ledger-driven `--purge` (native managers and script-lane `~/.local/bin`) and `--shell` revert |
| `scripts/gpg-setup.sh` | (inline help) — GPG signing wizard |
| `scripts/claude-worktree` | [claude-worktrees.md](claude-worktrees.md) — parallel Claude sessions in git worktrees |
| `setup.sh --light` | [light-profile.md](light-profile.md) — second account on an already-provisioned machine: config symlinks only, no package install |
| `install.sh` | [opt-dotfiles-install.md](opt-dotfiles-install.md) — one-line installer: shared `/opt/dotfiles` + per-user attach, both axes |
| `scripts/provision-shared-group.sh` | (inline help via `--help`) — Linux-only root step: `dotfiles` group, ownership, setgid on `/opt/dotfiles` |
| `scripts/migrate-to-opt.sh` | (inline help via `--help`) — move an existing checkout to `/opt/dotfiles`, idempotent, `DRY_RUN=1` honored |
| `scripts/dotfiles-dir.sh` | sourced by every script needing `DOTFILES_DIR`'s default: explicit env > `/opt/dotfiles` > `${HOME}/gel-ort/dotfiles` |
| `configurations/herdr/config.toml` | [herdr.md](herdr.md) — herdr keybindings, the ctrl+alt navigation layer, mode inventory |
| `scripts/nix-uninstall.sh` | (inline help) — legacy Nix cleanup |
| `scripts/leak-guard` | [leak-guard.md](leak-guard.md) — keeps project/workplace data out of this public repo |
| `scripts/dc-image-update` | [dc-image-update.md](dc-image-update.md) — interactive docker compose image pull/recreate helper |
| `scripts/claude-reset.sh` | [claude-folder-reset.md](claude-folder-reset.md) — fully automatic, backup-first `~/.claude` cleanup |
| `scripts/agent-skills` | [agent-skills.md](agent-skills.md) — global skills repo shared by Claude Code + opencode, its private mirror |
| `scripts/agent-repos` | [agentic-templates.md](agentic-templates.md) — private agent-templates repo agents read first; `check` warns when the skills or templates repo is missing |
| `scripts/add-ssh-key-for-host` | (inline help via `--help`) — add a `Host <alias>-<type>` block (typed key, `IdentityFile` / `IdentitiesOnly yes`) in `~/.ssh/config`; see [keys.md](keys.md) |
| `scripts/backup-configs.sh` | (inline help via `--help`) — scoped pre-symlink backup of repo-managed configs (dry-run default, `--apply` to run) |
| `scripts/mldsa-gen` | [keys.md](keys.md) — generate an ML-DSA key pair `~/.keys/<name>_ml-dsa-<level>.pem`, no passphrase (special-purpose: file signing, own certificates, PQ tests) |
| `scripts/ssh-gen` | [keys.md](keys.md) — generate an ECDSA P-384 SSH key `~/.ssh/<name>_<type>`, no passphrase (standard key: SSH, GitHub, web, servers); prints the short key type on stdout, `--type` prints it only |
| `scripts/ssh-get-pub-key` | (inline help via `--help`) — print the public half of a named SSH key in `~/.ssh/` (`<name>.pub`, else `<name>_<type>.pub`, type from `ssh-gen --type`) |
| `scripts/ssh-push-terminfo` | (inline help via `--help`) — install the local terminal's terminfo on a remote host over ssh (fixes `tput: unknown terminal` + degraded zle) |
| `scripts/git-filter-repo` | (vendored upstream, b486a4e) — git history rewriting, the `filter-branch`/BFG replacement |
| `scripts/clean-package-cache.sh` | (inline help via `--help`) — on-demand disk reclaim: package-manager caches, orphans, language-tool caches (also `update-dotfiles --only=cache-clean`) |
| `scripts/run-custom-install-hook` | (inline help via `--help`) — runs one `packages/custom-install/<pkg>/{before,after}.sh` hook, teed live + to the state log |
| `scripts/run-script-installers` | script lane for `packages/script-install.list` — upstream installer commands, fired only when the probe binary is missing from PATH |
| `scripts/init-load` | creates the gitignored per-host `.load` shell-init centre (idempotent, never clobbers a hand-edited file) |
| `scripts/herdr-team` | (inline help via `--help`) — workspace-scoped control of herdr team members; refuses any cross-workspace target |
| `scripts/herdr-upgrade` | [herdr-upgrade.md](herdr-upgrade.md) — restart running herdr servers onto the installed binary; destructive, confirms first, `--dry-run` honored |
| `scripts/project-browse` | [project-browse.md](project-browse.md) — read-only project file + docs viewer in the browser over an ssh tunnel; `/browse` command |

## Packages

| Doc                                              | Purpose                                                                 |
| ------------------------------------------------ | ----------------------------------------------------------------------- |
| [packages-native.md](packages-native.md)         | Single lookup table — every package, per OS, with fallback notes.       |
| [packages-summary.md](packages-summary.md)       | Flat summary — one row per package, per-OS install lane.                |

## Slash commands (`.claude/commands/*.md`)

| Command         | Doc                                            |
| --------------- | ---------------------------------------------- |
| `/apply`        | [commands/apply.md](commands/apply.md)         |
| `/update`       | [commands/update.md](commands/update.md)       |
| `/commit`       | [commands/commit.md](commands/commit.md)       |
| `/check`        | [commands/check.md](commands/check.md)         |
| `/migrate-config` | [commands/migrate-config.md](commands/migrate-config.md) |

## Hooks (`.claude/hooks/*.sh`)

| Hook               | Doc                                              |
| ------------------ | ------------------------------------------------ |
| `pre-commit.sh`    | [hooks/pre-commit.md](hooks/pre-commit.md)       |
| `commit-msg.sh`    | [hooks/commit-msg.md](hooks/commit-msg.md)       |
| `post-tool-use.sh` | [hooks/post-tool-use.md](hooks/post-tool-use.md) |

## Refactor history

| Doc                                                         | Purpose                                                                 |
| ----------------------------------------------------------- | ----------------------------------------------------------------------- |
| [v3-native-inventory.md](v3-native-inventory.md)            | The v2→v3 plan: maps every former Nix-managed surface to its native equivalent and tracks phase status. |

## Cross-cutting

| Topic              | Doc                                                                                                 |
| ------------------ | --------------------------------------------------------------------------------------------------- |
| Shared install      | [opt-dotfiles-install.md](opt-dotfiles-install.md) — `/opt/dotfiles`, `install.sh`, group provisioning, migration. |
| Animations         | [animations/README.md](animations/README.md) — lifecycle GIFs (install, update, uninstall, migrate) and how to render them. |
| Theming            | [theming.md](theming.md) — Catppuccin Mocha palette + per-app mapping.                              |
| Shell history      | [atuin.md](atuin.md) — atuin key map (Ctrl+R, Up/Down widgets), all pinned to global scope.     |
| Project init       | [init-proj.md](init-proj.md) — the `/init-proj-*` command family and how per-project standards layer. |
| Parallel Claude    | [claude-worktrees.md](claude-worktrees.md) — `claude-worktree` / `cwt`: a worktree + Claude session per branch. |
| Footprint / state  | [state-management.md](state-management.md) — the realized-state ledger that records what got planted (and what we may safely remove). |
| Agentic promotion  | [agentic-promotion.md](agentic-promotion.md) — lifting rules from repo-local `.claude/` to global. |
| Claude settings    | [claude-settings.md](claude-settings.md) — tracked `settings.json` vs. gitignored `settings.local.json`, and the atomic-save symlink-break failure mode. |
