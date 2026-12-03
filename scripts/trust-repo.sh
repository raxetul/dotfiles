#!/usr/bin/env sh
# scripts/trust-repo.sh — per-user git `safe.directory` entry for a shared repo.
#
# Sourced (not executed) by scripts/update-dotfiles and install.sh. Defines one
# function:
#
#   trust_repo <repo-dir> [dry-run: 0|1]
#
# Why: /opt/dotfiles is owned by one user (group `dotfiles`). Any other account
# that runs `git pull` there gets "fatal: detected dubious ownership". git only
# honors safe.directory from the user's own/system config, never from the repo.
#
# Rules:
#   - Skip when the current user owns the repo (nothing to trust).
#   - Skip when the effective config already trusts the repo (or "*").
#   - Write to "${HOME}/.gitconfig" with `--file`, NEVER `--global`. Without a
#     ~/.gitconfig, `--global` writes ~/.config/git/config — a symlink into the
#     shared configurations/git/gitconfig — and the per-user exception would
#     land in the shared repo.
#
# POSIX sh — install.sh runs under plain `sh`.

trust_repo() {
    _tr_repo="$1"
    _tr_dry="${2:-0}"

    [ -d "${_tr_repo}" ] || return 0
    command -v git >/dev/null 2>&1 || return 0

    # Current user owns it: git trusts it without help. `[ -O ]` is not
    # POSIX (fails under dash); find -uid is portable across GNU/BSD.
    if [ -n "$(find "${_tr_repo}" -maxdepth 0 -uid "$(id -u)" -print 2>/dev/null)" ]; then
        return 0
    fi

    # Already trusted by any config layer (exact path or the "*" wildcard).
    if git config --get-all safe.directory 2>/dev/null \
        | grep -Fxq -e "${_tr_repo}" -e '*'; then
        return 0
    fi

    if [ "${_tr_dry}" = "1" ]; then
        printf '   [dry-run] would: git config --file %s/.gitconfig --add safe.directory %s\n' \
            "${HOME}" "${_tr_repo}"
        return 0
    fi

    printf '   trusting %s (safe.directory in %s/.gitconfig)\n' "${_tr_repo}" "${HOME}"
    git config --file "${HOME}/.gitconfig" --add safe.directory "${_tr_repo}"
}
