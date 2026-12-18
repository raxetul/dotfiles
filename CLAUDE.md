# Dotfiles — agent ground rules

Scope: this file applies to any work an agent does inside this repo
(`raxetul/dotfiles`). Repo-local; nothing here is promoted to
`~/.claude/`. If you want to lift a rule out of this repo into a
global one, see [doc/agentic-promotion.md](doc/agentic-promotion.md).

## Hard rules

1. **Any new app config goes under `configurations/<app>/`** and is
   symlinked into the live tree by `scripts/symlinks.sh`. Add the
   mapping to the `COMMON_LINKS` (or platform-specific) array in that
   script — never duplicate config content inline in setup code.
   Edits in `configurations/` take effect immediately, no re-run needed.
2. **Commit messages follow Conventional Commits.** Types: `feat`,
   `fix`, `refactor`, `chore`, `docs`, `style`, `perf`, `build`,
   `ci`, `test`, `revert`. Scope is optional but encouraged
   (`feat(gpg): …`, `docs(roadmap): …`). The `commit-msg` lefthook
   rejects anything that doesn't match `^(<type>)(\(<scope>\))?!?: <subject>`.
3. **Line length is 120 columns.** Never collapse a multi-line
   construct (shell heredoc, YAML loop, JSON dict) into one line just
   because it would fit — preserve the user's line breaks. This rule
   is repeated in the user's global `~/.claude/CLAUDE.md`; it's loud
   here because most of this repo is heavily multi-line by design.
4. **Keep BOTH package docs in lockstep with the install lists.**
   Adding a package to `packages/Brewfile` or any `packages/*.list`
   (`apt.list`, `apt-desktop.list`, `pacman.list`,
   `pacman-desktop.list`, `dnf.list`, `dnf-desktop.list`, `aur.list`,
   `snap.list`) requires a matching row **in the same change** in:
   - [`doc/packages-native.md`](doc/packages-native.md) — the detailed
     reference: fill every manager column (brew / apt / pacman / dnf);
     `—` is fine when the package isn't in that repo, but then the
     *Fallback* column must say how it gets installed there.
   - [`doc/packages-summary.md`](doc/packages-summary.md) — the flat
     summary table (one row per package; per-OS cell = the install
     *lane*: `brew`/`apt`/`arch`/`dnf`/`aur`/`snap`/`custom`/… per its
     Legend). Removing or renaming a package updates both docs too.

   The `post-tool-use.sh` hook flags a `Write`/`Edit` to a list that
   didn't touch **either** doc in the same turn.
5. **Preserve Nerd Font / PUA glyphs in `configurations/starship/starship.toml`
   (and any other terminal config that uses them: tmux, ghostty,
   waybar, vim status lines).** The prompt string, `[os.symbols]`,
   `[directory.substitutions]`, every `symbol = "…"`, the powerline
   separators `       ` (U+E0B0 / U+E0B4 / U+E0B6), the prompt
   chevrons `❯` `❮` (U+276F / U+276E), the clock glyph in
   `cmd_duration`, and the time-icon glyph in `[time].format` are
   load-bearing — stripping them produces a broken prompt with
   visible empty `[]` boxes.
   - Some agent input/output channels silently normalize Private Use
     Area codepoints (U+E000–U+F8FF, plus most U+F000–U+FFFF Nerd
     Font ranges) to empty strings. **If you can't see a glyph in
     the diff view of this conversation, assume it's there in the
     file and don't "tidy" it.** Hex-check with `xxd` before
     concluding a line is empty.
     ```sh
     sed -n '78p' configurations/starship/starship.toml | xxd
     # if bytes between the quotes are `ee 9c 98` etc., the glyph is live
     ```
   - When you need to edit such a file and the `Write`/`Edit`
     channel is dropping glyphs, **don't retype them by hand**.
     Slice the glyph-bearing chunks out of the existing file (or
     out of git history via `git show <ref>:<path>`) with `sed -n
     'A,Bp'`, and only construct the non-glyph structural lines via
     `printf` or here-docs. The byte-exact copy is the source of
     truth.
   - If you must add a brand-new glyph the file doesn't already
     contain, fetch the literal UTF-8 byte sequence from the
     upstream Nerd Font cheat sheet (`https://www.nerdfonts.com/cheat-sheet`)
     or from another file in this repo that uses it. Never substitute
     a "close enough" ASCII fallback — the whole point of the
     Catppuccin Mocha terminal stack is that those glyphs render.
6. **Package install lane policy.** Primary install vector is the
   native package manager: `brew` on macOS,
   `apt`/`pacman`/`dnf` on Linux (selected by distro detection).
   Fall back to **AUR** (Arch-only — `makepkg`/`yay`/`paru`
   builds, pacman-installable) or **Snap** (Debian/Fedora) only
   when the native repo lacks the package. Language-specific
   installers (`cargo install`, `go install`, `pipx`) and upstream
   release binaries are last-resort fallbacks, recorded in the
   *Fallback* column of [`doc/packages-native.md`](doc/packages-native.md).
   **Flatpak is intentionally out of scope** — don't propose it.
   The lane order applies to **every install**: permanent or ad-hoc,
   by anyone, agents included (example: `brew install manim` to
   render docs).
   1. Native package manager first: `brew`, `pacman -S`, `apt`, `dnf`.
   2. Secondary channel only when native lacks the package: AUR
      (after `pacman -S`), Snap (after `apt`/`dnf`).
   3. Script or repo installs last: `curl | sh`, upstream release
      binaries, `git clone` builds, `cargo install`, `go install`,
      `uv`, `pipx`, `pip`, `npx`.

   "Ephemeral" is not a reason to skip a higher lane.
7. **Package install lists live in `packages/` at repo root, not
   under `configurations/`.** `configurations/<app>/` is for app
   config files the user edits live (symlinked into `~/.config/`).
   `packages/` is the inventory of what gets installed
   (`Brewfile` + `<pkgmgr>.list` files + `aur.list` / `snap.list`
   fallbacks). The separation is load-bearing: a glance at the
   tree should show "configure" vs "install" without opening
   files. Don't put install lists back under `configurations/` and
   don't put `.conf`/`.toml` config under `packages/`.
8. **Custom-install hooks live in `packages/custom-install/<pkg>/`,
   one folder per package, with REQUIRED `before.sh` and `after.sh`
   slots.** `before.sh` runs *before* the package install step
   (register a third-party APT/COPR repo, accept an upstream key,
   pre-create a config dir); `after.sh` runs *after* the install +
   AUR/Snap fallback (provision a toolchain — canonical example:
   `rustup default stable` to materialize `cargo`/`rustc` in
   `~/.cargo/bin/`, enable a service, run a self-test).
   - **Both files MUST exist** for every `<pkg>/` directory, even
     when one side has no work. The unused side is a stub:
     `#!/usr/bin/env bash` + `set -euo pipefail` + `exit 0`. This
     keeps the layout uniform and the log timeline linear (every
     package contributes one `before ----` and one `after ----`
     banner per run, with `(no-op stub)` output when the script
     just exits).
   - **PATH additions go through `$HOME/.dotfiles/path`.** When
     the package adds binaries to PATH (rustup → `~/.cargo/bin`,
     future tools likewise) or defines a `FOO_HOME`-style env var,
     the `after.sh` MUST write a segment into the per-user
     `$HOME/.dotfiles/path` file (rule #15 — never the shared repo,
     which may be root:dotfiles-owned), bracketed by markers so
     re-runs are idempotent:

     ```sh
     # >>> rustup begin
     [ -d "${HOME}/.cargo/bin" ] && case ":${PATH}:" in
         *":${HOME}/.cargo/bin:"*) ;;
         *) PATH="${HOME}/.cargo/bin:${PATH}"; export PATH ;;
     esac
     # >>> rustup end
     ```

     The hook strips any existing `# >>> <pkg> begin …  end`
     section before appending the fresh one — `sed -i.bak
     '/^# >>> <pkg> begin$/,/^# >>> <pkg> end$/d'`. `path` is
     sourced from `load`, which is sourced from
     `configurations/{zsh,bash}/rc`. Neither is tracked by git — they
     live in `$HOME/.dotfiles/`, outside the repo entirely (a legacy
     in-repo `.load`/`.path` pair is read as a fallback until a host
     migrates — see rule #15); `scripts/init-load` ensures `load`
     exists. Don't put one-off `PATH=…` lines in the shell rc
     files; they belong in `path`.
   - Every script must be executable, idempotent (re-running with
     the work already done is a no-op), skip cleanly if the package
     isn't installed, honor `DRY_RUN=1`, and use `$DOTFILES_DIR` to
     find anything in the repo.

   `setup.sh` (Step 2 before-pass, Step 5 after-pass) and
   `scripts/update-dotfiles` (`stage_packages_custom_before` /
   `stage_packages_custom_after`, addressable via
   `--only=custom-install`, `--only=custom-install-before`, or
   `--only=custom-install-after`) iterate the directory in lexical
   order through `scripts/run-custom-install-hook`, which logs each
   hook to `~/.local/state/dotfiles/custom-install.log` and streams
   to the terminal. See
   [`packages/custom-install/README.md`](packages/custom-install/README.md)
   for the full contract. Anything that's *configuration* (lives in
   `~/.config/<app>/`) belongs in `configurations/<app>/`, not here.
9. **`path` is the single source of truth for per-package PATH and
    env. Centralized, clean, one bracketed segment per package.** Any
    package that installs binaries outside the bootstrap dirs, or that
    needs a `FOO_HOME`-style env var, gets exactly one segment in
    `$HOME/.dotfiles/path`:

    ```sh
    # >>> <pkg> begin
    export FOO_HOME="${HOME}/.foo"
    [ -d "${FOO_HOME}/bin" ] && case ":${PATH}:" in
        *":${FOO_HOME}/bin:"*) ;;
        *) PATH="${FOO_HOME}/bin:${PATH}"; export PATH ;;
    esac
    # >>> <pkg> end
    ```

    - **The segment is written by that package's
      `custom-install/<pkg>/after.sh`** (rule #8), which strips the old
      segment (`sed -i.bak '/^# >>> <pkg> begin$/,/^# >>> <pkg> end$/d'`)
      and re-appends before adding the fresh one — idempotent. `path`
      is sourced by `load`, which is sourced by
      `configurations/{zsh,bash}/rc`.
    - **The `[ -d ]` and `case` guards are mandatory** — they keep the
      segment a no-op on hosts where the dir doesn't exist and
      idempotent across shell reloads. A segment may be written on
      every host even if only one platform needs it (the guards make
      the others harmless), so behavior doesn't fork per distro.
    - **The only non-package PATH entries** are the generic bootstrap
      dirs `~/.scripts` and `~/.local/bin`, set once in `load` (via
      `scripts/init-load`). A tool that installs *into* `~/.local/bin`
      needs no segment; one that installs elsewhere (atuin →
      `~/.atuin/bin`, rustup → `~/.cargo/bin` + toolchain) does.
    - **Never** put `PATH=…` / `export FOO_HOME=…` lines in `setup.sh`,
      `scripts/*`, `configurations/{zsh,bash}/rc`, or any other shell
      file. If a tool needs a path, it gets a `path` segment via its
      `after.sh`. No exceptions — that's what "centralized" buys us.
10. **Reference the home directory through `${HOME}`, never a static
    path.** Anywhere a path under the user's home is needed — in any
    `configurations/<app>/` file, in `load`, in `path`, and in the
    scripts/hooks that generate them — write `${HOME}/…` (or `$HOME/…`),
    never a hardcoded `/home/<user>/…` or `/Users/<user>/…`. The same
    config is symlinked across hosts and both OSes where the home root
    differs (`/home/emrah` vs `/Users/emrah`), so a baked-in absolute
    path breaks portability and the one-pass uninstall.
    - Prefer the braced `${HOME}` form for quoting safety; bare `~`
      only expands unquoted and at word start, so it silently fails
      inside quotes or mid-string — don't rely on it in config files.
    - For the repo root specifically, use the `${DOTFILES_DIR}`
      variable, resolved by `scripts/dotfiles-dir.sh` (explicit env >
      `/opt/dotfiles` > `${HOME}/gel-ort/dotfiles`) — never a literal
      path. See rule #15.
11. **Migrating a live config into the repo follows one fixed
    procedure** — the same one used for `claude` and `ghostty`. To
    bring an app's existing config under management:
    1. **Probe for secrets and runtime state first.** Move only the
       files the user hand-edits; never the credential/cache/history
       artifacts (the `claude` migration deliberately left
       `.credentials.json`, `history.jsonl`, `projects/`, `sessions/`
       behind). If a file's sensitivity is unclear, ask before moving.
    2. **Move (don't copy)** the file into `configurations/<app>/`,
       preserving its path layout under `~/.config` (a nested
       `~/.config/<app>/sub/foo` → `configurations/<app>/sub/foo`).
    3. **Symlink it back** with `ln -sfn <repo-src> <live-dst>` so the
       user's edits keep taking effect live.
    4. **Register the mapping** in the `COMMON_LINKS` (or a
       platform-specific) array in `scripts/symlinks.sh`, with a
       `${HOME}`-relative `dst` (rule #1, #10). A whole directory may
       be linked as one entry (see `scripts::.scripts`).
    5. **Verify**: `scripts/symlinks.sh list` shows the new entry and
       `readlink` on the live path resolves into the repo.
    The `/migrate-config` command automates steps 2–5 (and prompts on
    step 1). Use it rather than doing the moves ad hoc.
12. **Centralized Claude commands and rules are always tracked.** Every
    slash command under `configurations/claude/commands/` and every
    global rule in `configurations/claude/CLAUDE.md` must be committed
    — never left untracked. Both are symlinked globally (the whole
    `commands/` dir and `CLAUDE.md` into `~/.claude/`), so an untracked
    file works on this host but silently vanishes on a fresh clone. When
    a new command or global rule appears there (often authored live via
    `~/.claude/`), commit it in the same pass; don't leave it dangling.
13. **Plugin sets are declarative — the repo config is the source of
    truth, so reconcile (install declared + prune undeclared) on every
    update.** For any app whose plugins are managed by a manifest in
    `configurations/<app>/` (tmux's `@plugin` lines in `tmux.conf`,
    vim's `Plug` directives in `vimrc`, and any future plugin-managed
    tool), the update path must do both halves: install the plugins the
    config declares **and** delete the on-disk checkouts it no longer
    declares. Installing-only lets a dropped plugin (e.g. tmux-resurrect
    / tmux-continuum) keep running from its stale `~/.config/<app>/plugins/…`
    or `~/.vim/plugged/…` dir long after the `@plugin`/`Plug` line is
    gone — the classic "I removed it from the config but it's still
    active" bug. The reconcile lives in `scripts/update-dotfiles`'s
    `run_configurations` stages, using each manager's own prune verb,
    never a hand-rolled `rm`:
    - **TPM** → `bin/install_plugins` then `bin/clean_plugins`
      (`stage_configurations_tpm`).
    - **vim-plug** → `vim +PlugInstall +PlugClean! +qa --headless`; the
      `!` skips the interactive confirm so it's headless-safe
      (`stage_configurations_vim_plug`).
    Adding a new plugin-managed app means wiring the same two-step
    (install + manager-native clean) into its own `run_configurations`
    stage. `setup.sh` only *bootstraps* the managers; the install/prune
    reconcile is an update concern, reachable via `/update` (or
    `update-dotfiles --only=configurations`).
14. **Project initialization is the `/init-proj-*` command family, and
    per-project standards live in the project — never in the global
    Claude config.** The aim is a small global footprint: a rule loads
    only inside the project it governs, so each session's context stays
    lean. The family and its layering are documented in
    [`doc/init-proj.md`](doc/init-proj.md) — keep that doc in lockstep
    with the command files (same spirit as rule #4 for packages).
    - `/init-proj-common` writes the shared baseline into a project's
      own `./CLAUDE.md` + scaffolds it: `git init`, lefthook with
      conventional-commit `commit-msg` + `pre-commit`, and the common
      rules (dependency injection, unit testing, logging, pre-CLI
      briefs).
    - Each `/init-proj-<type>` (`backend`, `frontend`,
      `embedded-firmware`, `kernel-driver`, `cli`, `desktop`, `mobile`)
      runs `common` first (idempotent — it skips steps already done),
      then layers type-specific rules and scaffolding, **invoking** the
      standalone building blocks (`/logging`, `/rfc9457`,
      `/backend-stack`) rather than duplicating their rule text.
    - `common`'s features are **named and overridable** (defaults all
      on); a type command may **disable** the ones that don't fit and
      supply its own replacement — e.g. `kernel-driver` disables
      `logging`, `dependency-injection`, and `unit-testing` in favor of
      `pr_*`, `ops`-struct seams, and KUnit.
    - `/init-proj-monorepo` asks which types to include, lays down one
      root baseline, and gives each package its own nested `CLAUDE.md`
      via the matching type command.
    - Every side-effecting step is previewed as a pre-CLI brief table
      and every destructive one is confirmed before running. New types
      follow this layering; new command files are committed (rule #12).
15. **Two axes: the shared repo, and each user's attachment to it.**
    The repo itself lives at `/opt/dotfiles` and ALWAYS has group
    `dotfiles` (group-readable, setgid so new files inherit the group —
    see `scripts/provision-shared-group.sh`); the owner may be root or
    the admin user. `scripts/migrate-to-opt.sh` exits non-zero when the
    group is wrong. It is installed either "light"
    (config only) or "hard" (default: + packages) — `setup.sh` without
    `--light` is "hard"; there is no `--hard` flag. Independently, each
    user attaches their shell to that repo, again light or hard.
    Everything user-specific lives OUTSIDE the repo, under `$HOME`:
    `$HOME/.dotfiles/` (`load`, `path` — see rules #8, #9) and
    `$HOME/.local/state/dotfiles/` (the realized-state ledger). A dev
    checkout that never migrates to `/opt/dotfiles` keeps working: every
    reader falls back to `${HOME}/gel-ort/dotfiles` and the legacy
    in-repo `.load`/`.path` pair. `install.sh` has three lanes: root
    default (`/opt/dotfiles`), `--attach` (an existing repo), and
    `--home` (a private checkout in `${HOME}/gel-ort/dotfiles`, never
    root, never `/opt`; it pins that choice in a `dotfiles-dir` segment
    at the top of `$HOME/.dotfiles/load`, so it wins over an existing
    `/opt/dotfiles`). See
    [`doc/opt-dotfiles-install.md`](doc/opt-dotfiles-install.md) (the
    `install.sh` one-liner and `scripts/migrate-to-opt.sh`) and
    [`doc/light-profile.md`](doc/light-profile.md) (the light/hard
    per-user axis).

## Soft conventions

- OS detection in shell scripts: branch on `$(uname)` (`Darwin` vs
  `Linux`), then for Linux distros source `/etc/os-release` and case
  on `${ID}`. `scripts/symlinks.sh` and `setup.sh` are the reference
  implementations.
- Backup scope: only configs **this repo manages**. Anything else
  under `~/.config/` is left alone. `scripts/backup-configs.sh`
  is the authority on what's in scope.
- Theming: terminal apps use Catppuccin, dark **Mocha** flavour by
  default. Two intentional exceptions exist: **tmux**, which runs the
  light **Latte** flavour (`@catppuccin_flavour 'latte'` +
  `configurations/themes/tmux/catppuccin-latte.conf`) for a
  light-background status bar; and **Claude Code**, which runs a custom
  **Atom One Dark** theme (`configurations/themes/claude/one-dark.json`,
  selected via `"theme": "custom:one-dark"`) to match the palette of the
  herdr pane it runs inside (`theme.name = "one-dark"` in
  `configurations/herdr/config.toml`) — see
  [`doc/theming.md`](doc/theming.md) for the full rationale and the
  limits of what Claude Code's theme file can actually control. When
  adding a new app, source its palette from `configurations/themes/` if
  a palette file is needed, not from inline hexes.
- Aliases: cross-shell via portable `alias name='cmd'` syntax in
  `configurations/aliases/*.sh`, sourced from both zsh and bash. No
  third-party multi-shell alias manager.

## Slash commands

See `.claude/commands/` for the full set. Quick map:

| Command   | What it does                                                                                       |
| --------- | -------------------------------------------------------------------------------------------------- |
| `/apply`  | Runs `setup.sh`. Forwards `--desktop` / `--update` when asked.                                     |
| `/update` | Runs `scripts/update-dotfiles`. Forwards `--dry-run` / `--desktop` / `--only=…` when asked.        |
| `/commit` | Builds a Conventional Commit message from `git diff --cached`.                                     |
| `/check`  | Runs `shellcheck scripts/*.sh setup.sh`, validates `packages/*.list`, and `commitlint --from origin/main`. |
| `/migrate-config` | Brings a live `~/.config/<app>` config under the repo: probe → move → symlink back → wire `COMMON_LINKS` → verify (per hard rule #11). |

## Skills

- `doc-author` — keeps `doc/*.md` files in lockstep with the scripts
  and configurations they document. Read when you change `setup.sh`,
  `scripts/*`, or a `packages/*.list` and need to refresh its companion
  doc. It lives in the global `${AGENT_SKILLS_DIR}` repo, **not here** —
  a skill never sits in a project repo, least of all a public one (see
  the global `CLAUDE.md`'s Skills rule and `doc/agent-skills.md`). Its
  `description` scopes it to this repo so it stays dormant elsewhere.

The private `${AGENT_TEMPLATES_DIR}` repo (templates, `STYLE.md`, `AGENTS.md`, `SDD.md`) follows the same rule:
referenced from here, never copied in. `scripts/agent-repos check` warns when it or the skills repo is
missing. See [doc/agentic-templates.md](doc/agentic-templates.md).

## Hooks

- `pre-commit.sh` — wraps `lefthook run pre-commit`. The lefthook
  pre-commit pipeline already runs `shellcheck`, so this is a thin
  shim invoked from `/commit`.
- `commit-msg.sh` — validates a candidate commit message against the
  same regex `lefthook.yml` uses, before the agent actually runs
  `git commit`. Lets `/commit` reject its own draft and retry.
- `post-tool-use.sh` — registered as a `PostToolUse` Claude Code
  hook in `.claude/settings.json`, filtered to `Write`/`Edit`. If
  the touched file is a `packages/*.list` or `packages/Brewfile`
  and the same edit didn't also touch `doc/packages-native.md`, it
  prints a warning (non-blocking) so the doc doesn't silently rot.
