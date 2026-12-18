---
description: Initialize a backend/API project — runs the common baseline, then pins framework (via /backend-stack), RFC 9457 errors (via /rfc9457), and layered-architecture rules into the project's ./CLAUDE.md.
allowed-tools: Read, Write, Edit, Skill, Bash(git*), Bash(lefthook*), Bash(mkdir*), Bash(ls*), Bash(test*), Bash(cat*)
---

Initialize a **backend / server / API** project in the **current
directory**. Follow the pre-CLI-brief + confirm-destructive contract,
and keep every step idempotent.

Procedure:

1. **Run the common baseline first** — invoke `/init-proj-common`. It is
   idempotent, so in a monorepo package where the root already has
   git + lefthook it simply writes this package's `./CLAUDE.md` and
   skips the root-level steps.

2. **Pin the framework** — invoke `/backend-stack` so the backend
   framework is fixed by language (its rule text lives there, not here).

3. **Pin the error format** — invoke `/rfc9457` so error responses use
   RFC 9457 Problem Details.

4. **Backend rules → `./CLAUDE.md`** (append the missing sections):

   ```
   ## Backend architecture

   - **Layered**: transport/handler → service/use-case → repository.
     Business logic never imports the web framework or the DB driver
     directly; both sit behind interfaces (the DI seam from the common
     baseline), so services are unit-tested against in-memory repos.
   - **Configuration** comes from the environment / a config object
     injected at the composition root — no reading env vars deep in
     handlers.
   - **API**: version the surface; validate every request at the edge;
     never leak internal errors — map them to RFC 9457 problems.
   - **Persistence** and outbound calls go through repository/client
     interfaces with in-memory fakes for tests.

   ## Schema, migrations & seed data

   - **Schema comes only from migrations** — the ORM/DB framework's own
     migration mechanism (Loco/SeaORM, Flyway or Liquibase, TypeORM or
     Prisma). No hand-edited schema dumps, no schema changes applied
     directly to a database; every change is a migration committed to
     the repo.
   - **Every migration change updates seed data in the SAME commit** —
     adding, editing, or deleting a migration, and squashing pre-release
     migrations, all included. A migration with stale seed data is an
     incomplete change.
   - **Seed filenames stay parallel to migration filenames** — same
     timestamp/sequence number and slug, e.g.
     `migrations/20260804120000_create_users.*` ↔
     `seeds/20260804120000_create_users.*`. If migrations are squashed,
     seeds are squashed the same way and remapped to the new names.
   - **Migrations freeze once released** — a later change is a new
     migration (and its own new seed file), never an edit to a released
     one.
   - **Docker: separate `migrate` and `seed` containers** consume these
     files; the app container never runs migrations. Compose order is
     `migrate` → `seed` → `app` (via `depends_on` + healthchecks), and
     both containers read the same migration/seed directories as the repo.

   ## Time, timezones & DST

   - **Instants follow the global "Timestamps" rule** in `~/.claude/CLAUDE.md`
     (absolute instant + its offset, in one typed field) — reference it, do
     not restate or contradict it. In PostgreSQL: a composite over
     `timestamptz`, e.g. `CREATE TYPE zoned_ts AS (at timestamptz, "offset" text)`
     with offsets like `+03:00`. Do NOT store an IANA zone id instead of the
     offset, and do NOT use a bare `timestamptz` (it drops the input offset).
   - **No naive timestamps** (`timestamp without time zone`), no relying on
     server/session zone; containers run with `TZ=UTC` and include tzdata.
   - **Every persisted instant carries its own offset** — events,
     `task_due_date`, reminders, and derived deadlines too — so the record
     can be reproduced the way its author saw it.
   - **The API serves the instant with its offset** (ISO 8601, e.g.
     `2025-09-04T21:33:54.567+03:00`); the client renders it in the viewer's
     current zone (profile or request). A user must be able to see both "the
     time in my zone" and "the time where it was created".
   - Tests cover a **DST transition boundary** (e.g. a record created the
     night of a spring-forward change, rendered in a viewer zone with a
     different offset).
   ```

5. **Report** files created/edited and building-block commands invoked;
   suggest committing with the Conventional Commit convention.

Note — two layers: this command (and its building blocks) scaffold the
**strict, enforced rules** into `./CLAUDE.md`. The matching **auto-loading
skills** carry the evolving implementation depth and load only when relevant:
`backend-stack-patterns`, `rfc9457-problem-details`, `logging-patterns`. Rules
are guaranteed and versioned in the repo; skills are maintained centrally and
never drift into each project.

## Writing style

Write this command's replies and any docs it writes in ASD-STE100 style, per the global
`CLAUDE.md` "Writing" section. Style only: no STE rules or compliance claims go into the
project's files.
