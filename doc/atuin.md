---
source: configurations/atuin/config.toml
maintainer: raxetul@gmail.com
claude-rule: "Keep this file in sync whenever configurations/atuin/config.toml changes."
---

# atuin — encrypted, fuzzy shell history

atuin replaces the old zsh-histdb and `HISTORY_IGNORE` regex setup. It runs only on the local machine
(`auto_sync = false`). No data leaves the machine.

## Key map

| Key | Action | Provided by |
| --- | --- | --- |
| Ctrl+R | atuin search TUI (full screen). One Enter runs the command. Tab puts it on the line to edit. | `atuin init`, `enter_accept = true` |
| Up / Down | Step through atuin history in the line. No picker. See "Up and Down widgets". | `atuin-walk-up` / `atuin-walk-down` in `scripts/init-load` |
| Enter (while stepping) | Selects the command. Stepping ends, the command stays on the line. The next Enter runs it. | `atuin-walk-accept` |
| Alt+C | Off. | `FZF_ALT_C_COMMAND=""` in `configurations/zsh/exports.sh` |
| Ctrl+T, `**<Tab>`, `... \| fzf` | fzf, unchanged. | `fzf --zsh` |

Ctrl+R belongs to atuin. fzf does not bind it, for two reasons:

- `FZF_CTRL_R_COMMAND=""` makes `fzf --zsh` and the fzf bash key bindings skip the Ctrl+R binding.
- In zsh, `scripts/init-load` loads fzf first and atuin second, and binds `^R` to the atuin widget again at the end.

`atuin init` runs with `--disable-up-arrow`. Without it, Up opens an inline TUI. Enter selects there and a second
Enter runs. The widgets below replace that. In bash, Up and Down keep the readline defaults.

## Up and Down widgets (zsh)

`scripts/init-load` defines the widgets. They are bound in the `emacs` and `viins` keymaps to `^[[A`, `^[OA`
(Up), `^[[B`, `^[OB` (Down), and `^M`, `^J` (Enter). In `vicmd`, `k` and `j` do the same. `EDITOR=nvim` puts zsh in
vi mode, so `viins` is the main keymap on this setup.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Walking: Up (load list for typed prefix, show newest of this shell)
    Walking --> Walking: Up (older: this shell, then this folder, then the rest) / Down (newer)
    Walking --> Idle: Down past newest (typed prefix is restored)
    Walking --> Selected: Enter (command stays on the line)
    Walking --> Idle: any edit (line differs from the shown command)
    Selected --> [*]: Enter (runs the command)
    Idle --> [*]: Enter (runs the line)
```

### Order

| Up press | Shows | Order |
| --- | --- | --- |
| 1 to a | Commands of this shell (`$ATUIN_SESSION`), any folder | Newest first |
| a+1 to b | Commands of this folder (`$PWD`), run in other shells | Newest first |
| b+1 and more | All other commands | Newest first |
| Down | The same path, backwards | Past the newest, the typed prefix returns |

- "This folder" is the exact `$PWD` when the walk starts. It is not the git repository.
- The typed prefix filters every pass (`--search-mode prefix`).
- A command that repeats shows once, at its first place. The widget checks pass 1, then pass 2, then pass 3.
- If `ATUIN_SESSION` is empty, pass 1 is empty. The walk starts with the commands of this folder.

The widget does the sorting itself, for two reasons:

| Reason | Measured on atuin 18.25.1 |
| --- | --- |
| `atuin search` prints oldest first. The newest command is the LAST line. | The widget reads the records from the end. |
| `--filter-mode session` does nothing in non-interactive `atuin search`. | With a false `ATUIN_SESSION`, it still returned results. With the real one, it returned the same count as `global`. |

`--print0 --format '{session}\t{directory}\t{command}'` gives each record its session id and its folder. The widget
splits a record at the FIRST and SECOND tab only, because a command can hold tabs and newlines.

| Step | What happens |
| --- | --- |
| First Up | The widget saves the typed text as the prefix. It runs `atuin search --print0 --limit 1000 --search-mode prefix --filter-mode global --format '{session}\t{directory}\t{command}' -- "$prefix"` once. It builds the list in the order above and removes duplicates. The first load takes about 120 ms with 1000 records (measured: 116 to 139 ms, zsh, real database). |
| Next Up / Down | The widget moves in the list. It sets `BUFFER` and puts the cursor at the end. |
| Down past the newest | The widget restores the typed prefix. |
| Enter while stepping | The widget drops the list and keeps the command on the line. It does not run it. |
| Edit, or a new prompt | The list is dropped (`BUFFER` differs from the shown command, or `precmd` runs). The next Up reads the new text as the prefix. Enter then runs the edited line at once. |
| Multi-line buffer, no walk | Up and Down use the zsh line movement (`up-line-or-history`). |

`--filter-mode global` keeps the policy below: Up never hides history. The list holds at most 1000 matching commands.

## Agent shells are not recorded

atuin must record what you type. It must not record what an AI agent runs. Two separate writers exist. Each has its
own stop.

| Writer | How it records | Stop |
| --- | --- | --- |
| `atuin hook claude-code` | Claude Code runs it as a `PreToolUse`, `PostToolUse` and `PostToolUseFailure` hook on each Bash call. It writes the row with author `claude-code`. The shell is non-interactive and has no zsh hook, so this was the only writer. | The three hook entries are not in `configurations/claude/settings.json`. |
| zsh/bash hooks from `atuin init` | `preexec` and `precmd` in an interactive shell. | `scripts/init-load` skips `atuin init` in an agent shell and in a non-interactive shell. |

`scripts/init-load` detects an agent shell with these checks:

| Check | True when | Result |
| --- | --- | --- |
| `case "$-" in *i*` | The shell is interactive | If false, no atuin |
| `CLAUDECODE` set | Claude Code started the shell (the variable is inherited by every child shell) | No atuin |
| `OPENCODE` set | opencode started the shell (`OPENCODE=1` in `packages/opencode/src/index.ts`; also `AGENT=1`) | No atuin |

Your own pane shell does not have these variables, so it still records. An agent shell inherits `ATUIN_SESSION` from the
pane shell. That does not matter, because no hook runs in the agent shell.

Test (throwaway `HOME` and `ATUIN_DB_PATH`, daemon off). Only the plain interactive shell wrote a row:

| Command | Recorded |
| --- | --- |
| `zsh -i` (plain) | yes |
| `CLAUDECODE=1 zsh -i` | no |
| `OPENCODE=1 zsh -i` | no |
| `CLAUDECODE=1 zsh -lc '…'` | no |
| `zsh -lc '…'` (plain) | no |

Feeding a `PreToolUse` and a `PostToolUse` event to `atuin hook claude-code` wrote a row with author `claude-code`.
This proves that the hook is the writer.

Rows that agents wrote before this change stay in the database. Find them with `atuin search --author '$all-agent'`.
This change does not delete them.

`configurations/claude/settings.json` takes effect through the `~/.claude/settings.json` symlink. It reaches the main
checkout only after the merge.

## Policy: no surface may HIDE history

Three UI surfaces read the same local history DB (`~/.local/share/atuin/history.db`). All three are **global**. A
command that you type in one tab is visible from every other tab, session, and host, on every surface.

The ↑ key used `session-preload` for two weeks, and then the setting was reverted. See "Why ↑ is back on `global`"
below for the measurement that ended it. You can narrow a surface, but the change must pass this test: **how much
history does it hide in a real session that is long-lived and has many panes?** Test with that kind of session.
Do not test with a new single shell.

```mermaid
flowchart LR
    DB[("atuin history.db<br/>local, encrypted")]

    CtrlR["Ctrl+R<br/>atuin search -i<br/>GLOBAL — everything"] -->|reads| DB
    UpKey["↑ ↓ widgets<br/>atuin search --filter-mode global<br/>GLOBAL — everything"] -->|reads| DB
    Suggest["grey autosuggestion<br/>zsh-autosuggestions strategy<br/>GLOBAL"] -->|reads| DB

    classDef surface fill:#89b4fa,stroke:#1e1e2e,color:#1e1e2e
    class CtrlR,Suggest,UpKey surface
```

| Surface | Invocation | Config key(s) read | Value |
| --- | --- | --- | --- |
| Ctrl+R search | `atuin search -i` | `filter_mode` | `"global"` |
| Up / Down widgets | `atuin search --print0 --search-mode prefix --filter-mode global --format '{session}\t{directory}\t{command}'` | none (flag in the widget) | `"global"` |
| Grey autosuggestion | `_zsh_autosuggest_strategy_atuin` (from `atuin init zsh`) → `ATUIN_QUERY="$1" atuin search --cmd-only --author '$all-user' --limit 1 --search-mode prefix` | `filter_mode` (no override) | `"global"` |

### Why ↑ is back on `global`

↑ ran `session-preload` from 2026-08-24 to 2026-09-06. Its SQL is

```sql
WHERE session = '<this session>' OR timestamp < <this session's start time>
```

This query shows the commands of this terminal first, newest first. It hides what other sessions ran after this
session started. When the team adopted the mode, the estimate of the hidden part was ~30%. A new measurement on
2026-09-06 used a shell that was open since 2026-09-03:

| Since this session started | Commands |
| --- | --- |
| Total recorded | 865 |
| This session's own | **7** |
| Hidden from ↑ | **858 across 12 sessions (99%)** |

The mode assumes that you type most commands in the session where you work. herdr keeps a dozen long-lived panes,
and each pane is its own atuin session. For this setup the assumption is false. The hidden part grows with the
session age and with the pane count. A ↑ key that hides 99% of recent history is a broken key, not a preference.
The setting went back to `global`.

`session-preload` stays in `search.filters`. You can reach it with the Ctrl+R cycle key. Use it for one search when
you want only the commands of this pane. Do not use it as the default for every ↑ press.

**Do not use plain `session`.** It has the same problem, and it is worse. It also drops the `OR timestamp <` clause,
so it hides all older history too.

## TUI height: full screen

| Key | Value | Why |
| --- | --- | --- |
| `inline_height` | `0` | Ctrl+R uses the full-screen TUI. The inline TUI (`40`) drew over the starship prompt and garbled it. |
| `enter_accept` | `true` | In Ctrl+R, one Enter runs the command. Tab puts it on the line to edit. |

Up and Down do not open a TUI now, so `inline_height_shell_up_key_binding` is not set. The old delay of the ↑ key
came from the alternate-screen switch (measured earlier: atuin p50=20ms, max=110ms; starship 30ms; no sqlite
lock). It cannot occur now, because no TUI starts.

Two more keys prevent other ways to narrow the search scope:

| Key | Value | Why |
| --- | --- | --- |
| `workspaces` | `false` | Disables workspace-scoped filtering (limiting to the current git repo tree) entirely. |
| `[search].filters` | `["global"]` | Only `"global"` is enabled as a cycle-able filter mode, so no keybinding (e.g. the ctrl-r cycle key) can switch search into `session`, `directory`, `host`, `workspace`, or `session-preload` scoping. |

`YOU SHOULD VERIFY` — The list of filter-mode values (`global`, `host`, `session`, `session-preload`, `directory`,
`workspace`) and the `[search].filters` key come from `atuin default-config` on atuin 18.18.1. A future atuin
release can add or rename modes.

## Recording-time filter (separate from search scope)

atuin evaluates `history_filter` when it **saves** a command, not when you search. The filter never limits a
search to one session. It keeps noise and secrets out of the DB:

```mermaid
flowchart LR
    CMD[command typed] --> F{"matches<br/>history_filter regex?"}
    F -->|yes| DROP[not recorded]
    F -->|no| DB["(history.db)"]
```

The current patterns guard the first word of common secret shapes. They also match the two noisiest commands, so
that these commands do not hide useful entries: `^aws `,
`^secret`, `^password`, `^token`, `^api[-_]?key`,
`^export .*(SECRET|TOKEN|API|KEY|PASSWORD|PASS)=`, `^pass `, `^cat `,
`^ls$`, `^ls .*`.

One more pattern, `^[0-9]+;[0-9]+;[0-9]+[Mm]`, drops leaked SGR mouse reports (text such as `0;51;12M` that a
terminal sent as input by mistake). The filter does not delete old entries. Existing leaked entries stay in the DB
until you delete them.

## Grey autosuggestion: atuin-only, no strategy fallback

`atuin init zsh` sets `ZSH_AUTOSUGGEST_STRATEGY`. It *adds* its own `atuin` strategy before the existing value. If
the zsh-autosuggestions default (`history`) is already set, the result is `(atuin history)`. `scripts/init-load`
overrides this value directly after `eval "$(atuin init zsh)"`:

```sh
ZSH_AUTOSUGGEST_STRATEGY=(atuin)
```

Trade-off (on purpose): if atuin is not available, the grey suggestion does not appear. There is no silent
fallback to the plain `history` strategy. That strategy reads `~/.zsh_history` and skips the atuin filter.

## `HISTORY_IGNORE` (zsh): recall-time mirror of `history_filter`

`history_filter` (above) stops only atuin from *recording* a command. `~/.zsh_history` records commands on its own,
because atuin does not change the `setopt` history options. For this reason, `scripts/init-load` sets the zsh
variable `HISTORY_IGNORE` to a glob version of the same rules. It applies to `↑` and `history` on that file also.
zsh `HISTORY_IGNORE` takes **one** pattern. The script joins all rules into one `(a|b|c)` alternation.

**Do not use `setopt EXTENDED_GLOB`.** It makes `^` a glob operator. Then common commands without quotes, such as
`git show HEAD^` and `git diff HEAD^^`, fail with "no matches found". This is a measured result, not an
assumption. This command shows it: `zsh -f -c 'setopt extended_glob; eval "print -r -- HEAD^"'`. The `(a|b|c)`
alternation works without EXTENDED_GLOB. One rule needed `#` (zero or more repeats, for `api[-_]#key*`). The
script now writes that rule as an explicit alternation, `(apikey*|api-key*|api_key*)`. It has no repeat operator.

| `history_filter` regex | `HISTORY_IGNORE` glob | Why the difference |
| --- | --- | --- |
| `^ls$` | `ls` | glob match is whole-string already, no anchors needed |
| `^ls .*` | `ls *` | `.*` (regex) → `*` (glob), both "anything after" |
| `^cat ` | `cat *` | trailing-space token → literal + `*` |
| `^aws ` | `aws *` | same |
| `^pass ` | `pass *` | same |
| `^secret` | `secret*` | prefix match either way |
| `^password` | `password*` | prefix match either way |
| `^token` | `token*` | prefix match either way |
| `^api[-_]?key` | `(apikey*\|api-key*\|api_key*)` | regex `?` (0-or-1 on `[-_]`) has no plain-glob equivalent, so it's spelled out as an explicit alternation instead of the EXTENDED_GLOB-only `#` (0-or-more) operator |
| `^export .*(SECRET\|TOKEN\|API\|KEY\|PASSWORD\|PASS)=` | `export *(SECRET\|TOKEN\|API\|KEY\|PASSWORD\|PASS)=*` | regex `(a\|b)` alternation is native to zsh glob too — no translation needed |

## Daemon

```toml
[daemon]
enabled = true
autostart = true
```

The daemon makes sync and search faster. It does not change the scope. The keys `filter_mode`, `workspaces`, and
`[search].filters` above set the scope.
