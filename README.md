# DispatchBoard

A dispatch tracker for time-critical medical shipments, built as a personal
portfolio project. It models the problem I work with every day as a ground
logistics coordinator — a shipment whose pickup window is missed is a
failure, even if it is eventually delivered — and turns it into software:
a board that always shows a dispatcher the most urgent work first.

**Stack:** Python (standard library only — `http.server` + `sqlite3`),
REST API, SQL, vanilla HTML/CSS/JavaScript dashboard, `unittest` test suite.
No dependencies to install.

## Run it

```bash
python3 seed.py                 # load 5 fictional demo shipments
python3 app.py                  # http://localhost:8000 — dashboard + API
python3 -m unittest discover tests -v   # 9 tests
```

## What it does

- **REST API** — create, list, fetch, and update shipments
  (`GET/POST /api/shipments`, `GET/PATCH /api/shipments/<id>`)
- **Status workflow** — SCHEDULED → PICKED_UP → IN_TRANSIT → DELIVERED,
  enforced in code; skipping a step returns HTTP 409, and nothing can move
  after DELIVERED
- **Overdue detection** — a shipment still SCHEDULED after its `pickup_by`
  deadline is flagged overdue
- **Dispatch ordering** — the board sorts overdue first, then STAT →
  URGENT → ROUTINE, then earliest pickup deadline: the order a dispatcher
  actually works a board in
- **Dashboard** — vanilla-JS page that reads the API and advances a
  shipment's status with one click

## Design choices worth talking about

- **Domain logic is separated from I/O.** `core.py` holds the pure rules
  (transitions, overdue, ordering, validation) and is fully unit-tested;
  `db.py` is the only file that talks to SQLite; `app.py` is the only file
  that talks HTTP. A bug in a rule can be reproduced in a test without
  starting a server.
- **Standard library only, on purpose.** It keeps the project runnable
  anywhere with zero setup, and forced me to understand what frameworks
  normally hide (routing, JSON parsing, status codes).
- **A real bug I hit and fixed:** the first smoke test crashed with
  `sqlite3.ProgrammingError` — `ThreadingHTTPServer` serves each request on
  a new thread and SQLite connections are thread-bound by default. Fixed by
  creating the connection with `check_same_thread=False` in `db.py`, with a
  comment explaining why.

## Layout

```
app.py            HTTP server + REST routes
core.py           domain rules (pure functions, tested)
db.py             SQLite schema + queries
seed.py           fictional demo data
static/           dashboard (index.html, app.js, styles.css)
tests/test_core.py  9 unit tests for the domain rules
```

## Next steps (honest roadmap)

Add authentication, swap SQLite for Postgres, containerize, deploy to a
small cloud host, and add an integration test that boots the real server.

## Interview walkthrough (2 minutes)

1. "I coordinate time-critical ground transport for organ transplant
   operations, so I built the tool I wished my team had."
2. "The core insight is ordering: the board isn't chronological, it's
   triage — overdue pickups first, then priority, then deadline."
3. "I kept the rules in pure functions so I could test them — 9 tests
   cover transitions, overdue detection, ordering, and validation."
4. "The hardest bug was a threading crash from SQLite's thread-bound
   connections under a threading HTTP server — here's how I found and
   fixed it."
5. "Next I'd add auth, Postgres, and a deployment."
