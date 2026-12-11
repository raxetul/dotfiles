---
status: source-of-truth
claude-rule: "scripts/project-browse and scripts/project-browse.d/ are documented here and MUST be kept in lockstep with them — every subcommand, flag, state-file field, hidden-file rule and security header. The hidden-file list lives in ONE place (HIDDEN_DIRS / HIDDEN_FILE_GLOBS in server.py); change the table below in the same commit. Use only placeholders such as <server> — never a real host, user, IP or key."
---

# project-browse — read-only project viewer over an ssh tunnel

`project-browse` starts a small web server for one project. The server shows the project files and the
project documentation. You open it in the browser on your own computer through an ssh tunnel.

## Flow

```mermaid
flowchart LR
    B["Browser<br/>your computer<br/>http://127.0.0.1:PORT/"]
    T["ssh -N -L PORT:127.0.0.1:PORT &lt;server&gt;<br/>(tunnel)"]
    S["server.py<br/>127.0.0.1:PORT only"]
    R[("Project root<br/>read-only")]
    B --> T --> S --> R
```

## Usage

| Command                                | Effect                                                                    |
| -------------------------------------- | ------------------------------------------------------------------------- |
| `project-browse start [--root DIR] [--port N]` | Start a viewer in the background. Print the URL and the tunnel line. |
| `project-browse stop [--port N]`       | Stop the viewer on that port. Without `--port`: stop all your viewers.    |
| `project-browse status`                | List your running viewers.                                                |
| `project-browse --help`                | Show the help text.                                                       |
| `/browse [stop\|status] [--port N]`    | Claude Code command. Runs the same script in the current project.         |

| Option   | Default                                  | Notes                                           |
| -------- | ---------------------------------------- | ----------------------------------------------- |
| `--root` | git top-level of `$PWD`, else `$PWD`     | The directory that the viewer serves.           |
| `--port` | `8765`                                   | Allowed range: 1024–65535.                      |

`start` prints a tunnel line with the literal placeholder `<server>`. Replace it with the ssh name of the server.
Run the line on your own computer:

```sh
ssh -N -L 8765:127.0.0.1:8765 <server>
```

Then open `http://127.0.0.1:8765/`.

| Situation                          | Result                                                                |
| ---------------------------------- | --------------------------------------------------------------------- |
| Viewer already runs, same root     | Report it, print the URLs, exit 0.                                    |
| Viewer already runs, other root    | Error. Use `--port` to pick another port, or `stop` first.            |
| Port used by another program       | Error with the last log lines. No state is kept.                      |

## Layout

```text
scripts/project-browse                    entry point (POSIX sh): start / stop / status
scripts/project-browse.d/server.py        server (python3, standard library only)
scripts/project-browse.d/static/          index.html, app.js, style.css
scripts/project-browse.d/static/vendor/   marked + mermaid, pinned (see VENDORED.md)
```

The script resolves its own real path with `readlink -f`. The `scripts/` directory is symlinked to `~/.scripts`,
so the server and the static files are found next to the real script.

## State

One state file for each port: `${HOME}/.local/state/project-browse/<port>.state` (directory mode `0700`).

| Field  | Meaning                                  |
| ------ | ---------------------------------------- |
| `pid`  | Process id of the server.                |
| `port` | TCP port on 127.0.0.1.                   |
| `root` | Real path of the served project.         |

The server log is `${HOME}/.local/state/project-browse/<port>.log`. `stop` removes both files.
A state file whose process is gone (or is not `server.py`) is removed on the next `start` or `status`.

## The viewer

| Part        | Behavior                                                                                           |
| ----------- | -------------------------------------------------------------------------------------------------- |
| Docs tab    | `README*`, every `*.md`, and text files in `doc/` or `docs/`. Grouped by folder.                    |
| Files tab   | All files. In a git repo: `git ls-files --cached --others --exclude-standard`, so ignored files stay hidden. |
| Markdown    | Rendered with `marked`. ` ```mermaid ` blocks are drawn by `mermaid`. Relative links open in the viewer. |
| Other files | Plain text with line numbers. Binary files and files over 2 MB are refused with a short message.   |
| URL         | `#/<path>` or `#/<path>#<anchor>`. A reload or a shared link reopens the file.                      |

The page makes no external network request. `marked` and `mermaid` are served from `static/vendor/`.

## Security model

| Control            | Implementation                                                                                  |
| ------------------ | ----------------------------------------------------------------------------------------------- |
| Network scope      | Binds `127.0.0.1` only. Never `0.0.0.0`. Reach it only through the ssh tunnel.                   |
| Methods            | `GET` and `HEAD`. Every other method returns `405`.                                              |
| Host header        | Only `127.0.0.1:<port>` and `localhost:<port>`. Other values return `403` (DNS rebinding).       |
| Path containment   | `os.path.realpath` of every path must stay inside the real root. Blocks `..`, `%2e%2e`, absolute paths, symlinks that point outside. |
| Hidden files       | Refused in the listing and on direct fetch. Table below.                                         |
| No listing outside the API | Only `/api/tree`, `/api/file`, `/raw`, and the static assets exist.                      |
| No command from input | `git ls-files` runs with fixed arguments, `cwd` = root. No request value reaches a command.   |
| Response headers   | `X-Content-Type-Options: nosniff`, `Content-Security-Policy`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`. |
| Markdown safety    | Raw HTML in Markdown is shown as text. Links other than `http(s):` and `mailto:` become plain text. External images are blocked. Mermaid runs with `securityLevel: 'strict'`. |
| `/raw`             | Images only are shown inline (with a sandbox CSP). Other types download as `application/octet-stream`. |

CSP: `default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;
connect-src 'self'`. Only `style-src` allows `'unsafe-inline'`: mermaid writes inline style attributes into its
SVG. Scripts stay `'self'`, so no inline script can run.

Hidden list (one place: `HIDDEN_DIRS` and `HIDDEN_FILE_GLOBS` in `server.py`; matched on every path component):

| Pattern                            | Covers                          |
| ---------------------------------- | ------------------------------- |
| `.git/`, `.ssh/`, `.gnupg/`        | Directories, at any depth       |
| `.env*`                            | Environment files               |
| `*.pem`, `*.key`, `*.p12`, `*.pfx` | Keys and certificates           |
| `id_*`                             | ssh private keys                |
| `*.kdbx`                           | Password databases              |

Limits to know:

- In a git work tree, the server serves a file only if it is in the Files-tab set (tracked, or untracked and not
  ignored). Every other path, an ignored file included, answers `404`, the same as a missing file. This holds
  for all file routes. The hidden list above still applies on top, also to tracked files.
- The set is read with `git ls-files --cached --others --exclude-standard` (fixed arguments, run in the root).
  It is cached for 3 seconds and is refreshed on each Files-tab load. A new file can take up to 3 seconds to
  become fetchable. A symlink is checked by its target path too.
- If `git` fails in a git root, the request is refused (fail closed) and the Files tab is empty.
- A root that is not in a git work tree is unchanged: hidden list and containment in the root only.
- The viewer has no login. Anyone who can reach `127.0.0.1:<port>` on the server can read the project.
  Do not run it on a shared server for a project that other users must not read.
