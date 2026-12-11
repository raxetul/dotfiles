---
description: Start a read-only browser viewer for this project (files + docs) and print the URL and the ssh tunnel line. Also `stop` and `status`.
argument-hint: "[stop|status] [--port N]"
allowed-tools: Bash(*project-browse*)
---

Run the project viewer for the current project. The viewer is read-only. It listens on 127.0.0.1 only.

Arguments: `$ARGUMENTS`

## Steps

1. Pick the subcommand from the arguments:
   - No argument, or only `--port N` → `start`.
   - `stop` or `status` → pass it through, with any `--port N`.
2. Run it from the current project directory. The root defaults to the git top-level of the current directory.

   ```sh
   ${HOME}/.scripts/project-browse <subcommand> [--port N]
   ```

3. For `start`, give the user the `URL:` line and the `ssh -N -L …` tunnel line exactly as printed.
   Keep the `<server>` placeholder. Do not guess the host name. Tell the user to run the tunnel on their own computer.
4. If the command reports that the port serves another project, tell the user and suggest `/browse --port <N>`.

Do not start any other server. Do not change the root with `--root` unless the user asks.
