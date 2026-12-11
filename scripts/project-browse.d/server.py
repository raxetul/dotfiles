#!/usr/bin/env python3
"""project-browse server: a read-only project file and docs viewer.

Standard library only. Binds 127.0.0.1 only. Serves GET/HEAD only.
See doc/project-browse.md for the security model.
"""
import argparse
import fnmatch
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

HERE = os.path.dirname(os.path.realpath(__file__))
STATIC = os.path.join(HERE, "static")
BIND_HOST = "127.0.0.1"
MAX_TEXT_BYTES = 2 * 1024 * 1024
MAX_TREE_FILES = 50000
# How long the git allowed set is reused. A new file shows up within this window.
ALLOWED_TTL_SECONDS = 3.0

# The ONE place that lists what is always hidden and refused (listing AND fetch).
# Directory names match any path component. File globs match the base name.
HIDDEN_DIRS = (".git", ".ssh", ".gnupg")
HIDDEN_FILE_GLOBS = (".env*", "*.pem", "*.key", "*.p12", "*.pfx", "id_*", "*.kdbx")

# Skipped when the root is not a git repo (a plain walk has no .gitignore to use).
WALK_SKIP_DIRS = ("node_modules", "__pycache__", ".venv", "venv", ".cache")

# "style-src 'unsafe-inline'": mermaid writes inline style attributes and <style>
# elements into its SVG. Scripts stay 'self' only, so inline script cannot run.
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)

DOC_DIRS = ("doc", "docs")


def is_hidden(rel):
    """True when a root-relative path (posix separators) is on the hidden list."""
    for part in (p for p in rel.split("/") if p):
        if part in HIDDEN_DIRS or any(fnmatch.fnmatch(part, g) for g in HIDDEN_FILE_GLOBS):
            return True
    return False


class Project:
    def __init__(self, root):
        self.root = os.path.realpath(root)
        self.is_git = self._detect_git()
        self._lock = threading.Lock()
        self._allowed = None  # frozenset of root-relative paths; None = unknown
        self._allowed_at = 0.0

    def _detect_git(self):
        """True when root is inside a git work tree (root may be a subdirectory of it)."""
        cmd = ["git", "rev-parse", "--is-inside-work-tree"]
        try:
            res = subprocess.run(cmd, cwd=self.root, capture_output=True, timeout=30, check=True)
        except subprocess.CalledProcessError:
            return False  # git ran and says: not a work tree
        except (OSError, subprocess.SubprocessError):
            # git is missing or hung. Look for a .git on the way up, so a repo is never served open.
            here = self.root
            while True:
                if os.path.lexists(os.path.join(here, ".git")):
                    return True
                parent = os.path.dirname(here)
                if parent == here:
                    return False
                here = parent
        return res.stdout.strip() == b"true"

    def allowed_set(self, force=False):
        """The set of files the server may serve in a git root: the same set the Files tab lists.

        Returns None when git fails, so the caller refuses (fail closed). Thread-safe.
        """
        with self._lock:
            fresh = self._allowed is not None and time.monotonic() - self._allowed_at < ALLOWED_TTL_SECONDS
            if force or not fresh:
                files = self._git_files()
                if files is None:
                    self._allowed = None
                    return None
                self._allowed = frozenset(files)
                self._allowed_at = time.monotonic()
            return self._allowed

    def is_served(self, real):
        """Final gate for a resolved real path. Non-git root: always True (hidden list + containment only)."""
        if not self.is_git:
            return True
        allowed = self.allowed_set()
        if allowed is None:
            return False
        rel = os.path.relpath(real, self.root).replace(os.sep, "/")
        return rel in allowed

    def resolve(self, rel):
        """Map a request-relative path to a real file inside root, else None."""
        if "\x00" in rel or rel.startswith("/") or "\\" in rel:
            return None
        norm = os.path.normpath(rel)
        if norm == ".." or norm.startswith("../"):
            return None
        rel_posix = norm.replace(os.sep, "/")
        if is_hidden(rel_posix):
            return None
        real = os.path.realpath(os.path.join(self.root, norm))
        if real != self.root and not real.startswith(self.root + os.sep):
            return None
        real_rel = os.path.relpath(real, self.root).replace(os.sep, "/")
        if is_hidden(real_rel):
            return None
        return real

    def list_files(self):
        """Root-relative file paths, hidden entries removed, sorted."""
        if self.is_git:
            allowed = self.allowed_set(force=True)
            files = sorted(allowed) if allowed is not None else []  # git failed: list nothing
        else:
            files = self._walk_files()
        out = []
        for rel in files:
            if is_hidden(rel):
                continue
            full = os.path.join(self.root, rel)
            if not os.path.isfile(full):
                continue
            real = self.resolve(rel)
            if real is None or not self.is_served(real):
                continue
            out.append(rel)
            if len(out) >= MAX_TREE_FILES:
                break
        return sorted(set(out), key=lambda p: (p.lower(), p))

    def _git_files(self):
        """Tracked and untracked-not-ignored paths, or None when git fails."""
        cmd = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
        try:
            res = subprocess.run(cmd, cwd=self.root, capture_output=True, timeout=30, check=True)
        except (OSError, subprocess.SubprocessError):
            return None
        return [p for p in res.stdout.decode("utf-8", "replace").split("\x00") if p]

    def _walk_files(self):
        found = []
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in HIDDEN_DIRS and d not in WALK_SKIP_DIRS)
            for name in filenames:
                full = os.path.join(dirpath, name)
                found.append(os.path.relpath(full, self.root).replace(os.sep, "/"))
        return found

    def docs(self, files):
        """The subset of files that count as documentation."""
        out = []
        for rel in files:
            low = rel.lower()
            base = low.rsplit("/", 1)[-1]
            top = rel.split("/", 1)[0]
            if base.startswith("readme") or low.endswith((".md", ".markdown")) or (
                top in DOC_DIRS and "/" in rel and low.endswith((".md", ".markdown", ".txt", ".rst"))
            ):
                out.append(rel)
        return out


def looks_binary(chunk):
    if b"\x00" in chunk:
        return True
    try:
        chunk.decode("utf-8")
    except UnicodeDecodeError as err:
        # A multibyte char cut at the end of the sample is fine.
        return err.start < len(chunk) - 4
    return False


class Handler(BaseHTTPRequestHandler):
    server_version = "project-browse"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    project = None  # set by main()
    allowed_hosts = ()  # set by main(); blocks DNS-rebinding requests

    # -- plumbing ----------------------------------------------------------
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))

    def _headers(self, status, ctype, length, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for key, val in (extra or {}).items():
            self.send_header(key, val)
        self.end_headers()

    def _send(self, status, ctype, body, extra=None):
        self._headers(status, ctype, len(body), extra)
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, status=200):
        self._send(status, "application/json; charset=utf-8", json.dumps(obj).encode("utf-8"))

    def _err(self, status, msg):
        self._send(status, "text/plain; charset=utf-8", (msg + "\n").encode("utf-8"))

    def _method_not_allowed(self):
        self._send(405, "text/plain; charset=utf-8", b"method not allowed\n", {"Allow": "GET, HEAD"})

    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_TRACE = do_CONNECT = _method_not_allowed

    # -- routing -----------------------------------------------------------
    def do_GET(self):
        if (self.headers.get("Host") or "") not in self.allowed_hosts:
            return self._err(403, "forbidden host")
        parts = urlsplit(self.path)
        path = unquote(parts.path)
        query = parse_qs(parts.query)
        if path == "/api/tree":
            return self._tree()
        if path == "/api/file":
            return self._file(query.get("path", [""])[0])
        if path == "/raw":
            return self._raw(query.get("path", [""])[0])
        return self._static(path)

    do_HEAD = do_GET

    def _static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        rel = path.lstrip("/")
        full = os.path.realpath(os.path.join(STATIC, rel))
        if not full.startswith(STATIC + os.sep) or not os.path.isfile(full):
            return self._err(404, "not found")
        with open(full, "rb") as fh:
            body = fh.read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, ctype, body)

    def _tree(self):
        files = self.project.list_files()
        self._json({
            "root": os.path.basename(self.project.root) or self.project.root,
            "files": files,
            "docs": self.project.docs(files),
        })

    def _open(self, rel):
        real = self.project.resolve(rel)
        if real is None:
            self._err(403, "forbidden")
            return None
        # Git root: a file outside the Files-tab set (ignored, or git failed) answers 404, like a missing file.
        if not self.project.is_served(real) or not os.path.isfile(real):
            self._err(404, "not found")
            return None
        return real

    def _file(self, rel):
        real = self._open(rel)
        if real is None:
            return
        size = os.path.getsize(real)
        if size > MAX_TEXT_BYTES:
            return self._json({"path": rel, "kind": "refused", "reason": "larger than 2 MB", "size": size})
        with open(real, "rb") as fh:
            data = fh.read(MAX_TEXT_BYTES + 1)
        if looks_binary(data[:8192]):
            return self._json({"path": rel, "kind": "refused", "reason": "binary file", "size": size})
        self._json({"path": rel, "kind": "text", "size": size, "text": data.decode("utf-8", "replace")})

    def _raw(self, rel):
        """Serve a file as-is. Only images are rendered inline; the rest is a download."""
        real = self._open(rel)
        if real is None:
            return
        ctype = mimetypes.guess_type(real)[0] or "application/octet-stream"
        extra = {}
        # SVG can carry script, so it is never rendered as a document. As <img> it is inert.
        if ctype.startswith("image/"):
            extra["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        else:
            ctype = "application/octet-stream"
            extra["Content-Disposition"] = "attachment"
        size = os.path.getsize(real)
        if size > 50 * 1024 * 1024:
            return self._err(413, "too large")
        with open(real, "rb") as fh:
            body = fh.read()
        self._headers(200, ctype, len(body), extra)
        if self.command != "HEAD":
            self.wfile.write(body)


def main():
    ap = argparse.ArgumentParser(description="project-browse server")
    ap.add_argument("--root", required=True)
    ap.add_argument("--port", type=int, required=True)
    args = ap.parse_args()
    if not os.path.isdir(args.root):
        sys.exit("project-browse: root is not a directory: " + args.root)
    Handler.project = Project(args.root)
    Handler.allowed_hosts = ("127.0.0.1:%d" % args.port, "localhost:%d" % args.port)
    httpd = ThreadingHTTPServer((BIND_HOST, args.port), Handler)
    httpd.daemon_threads = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
