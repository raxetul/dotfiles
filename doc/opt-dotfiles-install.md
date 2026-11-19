# `/opt/dotfiles` — shared install, one-line bootstrap, migration

Two independent axes control how these dotfiles get onto a machine.
For the per-user half (axis 2), see [light-profile.md](light-profile.md).
This doc covers the shared-repo half (axis 1) and the tools for it.

```mermaid
graph TD
    A["AXIS 1 — the shared repo<br/>/opt/dotfiles, owned root:dotfiles"]
    A -->|"install.sh (root)<br/>default: hard"| A1["clone/update + group setup<br/>+ packages (via the invoking user)"]
    A -->|"install.sh --light (root)"| A2["clone/update + group setup only<br/>no packages, no attach"]

    H["HOME lane — private copy"]
    H -->|"install.sh --home [--light] (no root)"| H1["clone/update ~/gel-ort/dotfiles<br/>+ dotfiles-dir segment in load<br/>+ setup.sh"]

    B["AXIS 2 — each user's attach<br/>to the shared repo"]
    B -->|"install.sh --attach (no root)"| B1["setup.sh — full symlink set<br/>+ packages (needs this user's own sudo)"]
    B -->|"install.sh --attach --light (no root)"| B2["setup.sh --light — LIGHT_LINKS only<br/>no packages, no root ever"]
```

![Install lifecycle: install.sh, then each setup.sh step; --light skips the package steps](animations/install.gif)

## Where things live

| What | Where | Owner |
| --- | --- | --- |
| The repo itself | `/opt/dotfiles` (or `${HOME}/gel-ort/dotfiles` for a plain dev checkout or the `--home` lane) | `/opt/dotfiles`: group is ALWAYS `dotfiles`, group-readable, setgid. Owner is root or the admin user. |
| Per-user shell-init (`load`, `path`) | `$HOME/.dotfiles/` | that user |
| Realized-state ledger | `$HOME/.local/state/dotfiles/` | that user — no change, it was already per-user |

`scripts/dotfiles-dir.sh` is the one place that sets the `DOTFILES_DIR` resolution
order: explicit env var → `/opt/dotfiles` if it exists → `${HOME}/gel-ort/dotfiles`.
Every script sources this file and does not repeat the expression. The two rc
files contain an inline copy. At shell startup, the rc files do not yet know where the repo is
(see the comment there).

The `--home` lane must win over an existing `/opt/dotfiles`. The rc stub resolves
`DOTFILES_DIR` first, and then sources `load`. So `install.sh --home` writes a
`dotfiles-dir` segment at the **top** of `$HOME/.dotfiles/load`, before `load` uses the
variable. The segment overrides the rc value for all later lines of `load`.

## `install.sh` — the one-line installer

```sh
# Machine half (root) — provision /opt/dotfiles + the shared group,
# then (unless --light) attach the invoking user too, packages included:
curl -fsSL https://raw.githubusercontent.com/raxetul/dotfiles/<SHA>/install.sh \
  | sudo sh -s --

# Machine half, light — just the shared repo + group, no packages, no attach:
curl -fsSL https://raw.githubusercontent.com/raxetul/dotfiles/<SHA>/install.sh \
  | sudo sh -s -- --light

# Home lane (no root, never /opt) — private checkout in ~/gel-ort/dotfiles:
curl -fsSL https://raw.githubusercontent.com/raxetul/dotfiles/<SHA>/install.sh \
  | sh -s -- --home [--light]

# Per-user half (no root, ever) — attach THIS account:
curl -fsSL https://raw.githubusercontent.com/raxetul/dotfiles/<SHA>/install.sh \
  | sh -s -- --attach --light
```

🔴 Pin the URL to a commit SHA. Do not use `.../main/install.sh`. This
lane runs remote code as root. The SECURITY note in `scripts/run-script-installers`
requires a reviewed, pinned entry and never a moving branch. `install.sh` also pins
a second time inside the script (`INSTALL_PIN_SHA`). This is the commit that the script
checks out in the fresh `/opt/dotfiles` clone before `git pull` takes over.
On a release, review the diff at the new commit. Then change **both** pins together.

The script uses POSIX `sh`, not bash. It runs before the machine must have
any other tool, bash included.

### What each half actually does

| Half | Root? | Steps |
| --- | --- | --- |
| Machine (default / "hard") | yes | clone or fast-forward `/opt/dotfiles` → `scripts/provision-shared-group.sh` (group, ownership, setgid) → `sudo -u "$SUDO_USER" /opt/dotfiles/setup.sh` (packages + full attach for the invoking user) |
| Machine `--light` | yes | clone or fast-forward + group setup only — stops there |
| Home (`--home`) | no | clone or fast-forward `${HOME}/gel-ort/dotfiles` (pinned to `INSTALL_PIN_SHA` on first clone) → write the `dotfiles-dir` segment at the top of `$HOME/.dotfiles/load` (old segment stripped first, so re-runs are safe) → `setup.sh` (`--light` if given). Cannot be combined with `--attach`. |
| Attach (`--attach`) | no | `setup.sh` on an already-provisioned `/opt/dotfiles` (full symlink set; needs this account's own sudo for packages) |
| Attach `--light` (`--attach --light`) | no | `setup.sh --light` — `LIGHT_LINKS` only, never touches packages |

🟡 A hard **machine** install also attaches the invoking user (with
`sudo -u`). This is a convenience. On a box with one admin, this is the whole
install in one command. On a shared server, after the admin runs the
machine half, all *other* users run `--attach --light` (no root needed).

## `scripts/provision-shared-group.sh` — group + ownership

This script works on Linux only. macOS has no `groupadd`/`usermod`, and the
semantics of `dseditgroup` are different. A guess is worse than a refusal, so the
script detects Darwin and exits with this explanation. The script is a separate
step that root runs. It is **not** part of a normal user install, and `setup.sh` never
calls it. The machine half of `install.sh` calls it one time for each machine.
Later, an admin can run it again by hand to add the membership of another user:

```sh
sudo scripts/provision-shared-group.sh <user> [<user> ...]
```

```sh
groupadd -f dotfiles
chgrp -R dotfiles /opt/dotfiles
chmod -R g+rX /opt/dotfiles
find /opt/dotfiles -type d -exec chmod g+s {} +   # setgid: NOT optional —
                                                    # without it, files a
                                                    # `git pull` creates
                                                    # don't inherit the group
usermod -aG dotfiles <user>
```

## `safe.directory` — "detected dubious ownership"

A user who is not the owner of `/opt/dotfiles` gets this error on `git pull`:

```text
fatal: detected dubious ownership in repository at '/opt/dotfiles'
```

Git refuses a repo owned by another user. Group membership does not change this.
The fix is a per-user `safe.directory` entry. `scripts/trust-repo.sh` adds it.

```text
update-dotfiles (git-pull stage)          install.sh --attach
            \                                  /
             +--> trust_repo <repo> ----------+
                    |
                    +-- owner is me?              -> skip
                    +-- already in safe.directory -> skip
                    +-- --dry-run                 -> print only
                    +-- else: git config --file ~/.gitconfig --add safe.directory <repo>
```

| Rule | Reason |
| --- | --- |
| Write with `git config --file "${HOME}/.gitconfig"` | The entry stays in this user's file. |
| 🔴 Never use `git config --global` | With no `~/.gitconfig`, `--global` writes `~/.config/git/config`. That path is a symlink into the shared `configurations/git/gitconfig`. The per-user entry would land in the shared repo. |
| Idempotent | The helper checks the effective `safe.directory` list (and `*`) first. |

The machine side sets `git config core.sharedRepository group` in `/opt/dotfiles`
(`scripts/provision-shared-group.sh` and `scripts/migrate-to-opt.sh`). Files that git
creates in `.git` are then group-writable. It is skipped when `.git/config` is not writable.

## `scripts/migrate-to-opt.sh` — moving an existing install

![Migration: dev checkout to /opt/dotfiles](animations/migrate-to-opt.gif)

Use this script for a host that already has a plain `${HOME}/gel-ort/dotfiles` (or
`$DOTFILES_DIR`) checkout and must move to the shared layout.
The script is idempotent and honors `DRY_RUN=1`. It asks for confirmation before each
destructive step. The `--yes` flag or `YES=1` skips the prompts:

```sh
scripts/migrate-to-opt.sh              # interactive
DRY_RUN=1 scripts/migrate-to-opt.sh    # preview only, touches nothing
scripts/migrate-to-opt.sh --yes        # no prompts
```

1. The script stops if the source repo has uncommitted changes.
2. The script moves `$HOME/.load` / `$HOME/.path` (the legacy in-repo files) to
   `$HOME/.dotfiles/{load,path}` **first**. This happens before the repo moves.
   A `mv` of the repo directory on the same device then cannot take the files
   into the shared tree.
3. The script relocates the repo. When it is safe, the script does a `mv` on the same device
   to `/opt/dotfiles`. To create `/opt/dotfiles` the first time, the script needs root.
   If it cannot, it prints the command to run first:
   `sudo groupadd -f dotfiles && sudo install -d -o "$(id -un)" -g dotfiles -m 2775 /opt/dotfiles`.
   When a move is not safe, the script does a fresh `git clone` from the old checkout
   and leaves the old directory in place. A move is not safe when
   `/opt/dotfiles` already exists, or when the move is across devices.
   An existing **empty**, writable `/opt/dotfiles` (made by the command above) gets a clone.
   `mv` cannot replace an existing directory. `rmdir` + `mv` would lose the group and setgid
   bit that the command set. An existing directory that is not empty and has no `.git` stops the script.
   After a clone, the script does these steps:
   - It sets `origin` of the new repo to the `origin` URL of the old checkout
     (the clone has the local path as `origin`).
   - It warns about local branches that are not on `origin`. They stay in the old checkout.
   - It warns about ignored files that a clone does not copy
     (`.leak-guard-patterns`, `.claude/settings.local.json`).
   - It reminds you to run `lefthook install` and `git fetch origin` in the new checkout.
4. The script checks that `/opt/dotfiles` has group `dotfiles` (`stat -c %G`, Linux only).
   If not, it exits with an error and prints
   `sudo /opt/dotfiles/scripts/provision-shared-group.sh <user>`. Run it, then run the migration again.
5. The script runs `scripts/symlinks.sh install` again, so that each symlink points to
   the new location. It then checks that there are **zero dangling links**
   and reports the count (`N/N links resolve; 0 dangling`).
6. The script **never deletes the old directory**. The user decides this
   after they confirm that the new location works.

Group and ownership setup (`provision-shared-group.sh`) is a separate step.
The migration moves only the checkout of *this user*. The machine half
shares the checkout with other accounts.
