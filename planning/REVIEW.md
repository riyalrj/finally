# PLAN.md Review

**Reviewed:** `planning/PLAN.md` Sections 1-12, checked against the built market data code in `backend/app/market/` (commit `14550e1`)
**Date:** 2026-12-22

## Summary

The vision, architecture and stack choices hold up. Single container, SSE, SQLite and a static frontend fit the size of the project, and the market data layer already built matches the plan.

Most gaps are at the boundaries between agents. Frontend, backend and LLM work will be built separately, and the plan doesn't yet fix the data shapes and edge-case rules they share. In a few places two parts of the plan conflict once you follow them into code: the Docker volume path, removing a ticker you hold, and how LLM trade errors reach the user.

Suggested order: settle items 1-7 before building anything else. Each one either causes a bug or leaves two agents to guess the same thing differently.

Earlier review notes that sat in PLAN.md as Section 13 have been folded into this file and removed from the plan, because `CLAUDE.md` loads PLAN.md into every agent's context and open questions there can be read as spec. Keep review notes here, and move decisions into PLAN.md once they're made.

---

## Fix before building

### 1. The volume mount will hide the schema files
*Sections 4, 11*

Section 4 puts schema SQL in `backend/db/`. Section 11 copies `backend/` into the image and mounts the volume at `/app/db`. If the backend lands at `/app` (the usual layout), the schema folder and the volume share a path:

- **Bind mount** (Section 11 text: "the `db/` directory in the project root maps to `/app/db`"): the schema files are hidden behind the mount.
- **Named volume** (Section 11 command: `-v finally-data:/app/db`): Docker copies the image's files into the empty volume on first run, then keeps serving that first copy after the schema changes.

Section 11 also mixes the two: the command uses a named volume, the text describes a bind mount.

**Recommendation:**
- Put schema and seed code inside the Python package at `backend/app/db/`, next to `backend/app/market/`.
- Use a named volume only, mounted at a path with no code in it, such as `/app/data`. Read the file location from a `DB_PATH` env var: `/app/data/finally.db` in the Dockerfile, `<project root>/db/finally.db` by default for local runs.
- A named volume also avoids SQLite WAL trouble on Docker Desktop bind mounts (Windows/macOS), where SQLite's shared-memory file isn't reliable.

### 2. Removing a held ticker from the watchlist kills its price
*Sections 6, 8*

Both data sources call `cache.remove(ticker)` when a ticker is removed (`simulator.py:254`, `massive_client.py:75`). If the user owns NVDA and removes it from the watchlist, NVDA leaves the price cache. The position can't be valued, the heatmap and total value break, and it can't be sold because there's no price to fill at.

**Recommendation:** track the union of watchlist and open positions. Removing from the watchlist stops tracking only if there's no position; selling to zero stops tracking only if the ticker isn't on the watchlist. One backend helper (e.g. `sync_tracked_tickers()`) called after watchlist changes and trades keeps the rule in one place.

### 3. Trading a ticker that isn't tracked has no price
*Sections 8, 9, 10*

The trade bar takes any ticker, and so can the LLM. If the ticker isn't in the price cache, there's nothing to fill at. The plan doesn't say what happens.

**Recommendation:** reject with a clear error ("PYPL is not on your watchlist, add it first"). For the LLM, tell it in the system prompt to add a ticker before trading it, and process watchlist changes before trades (item 9).

**Massive caveat:** `MassiveDataSource.add_ticker` doesn't fetch right away (`massive_client.py:70`, "will appear on next poll"), so a new ticker has no price for up to 15 seconds and "add then buy" in one LLM turn would fail. Have `add_ticker` do an immediate fetch. The simulator already seeds a price on add, so only real data is affected.

### 4. LLM trade errors: the message is written before the trade runs
*Section 9*

The flow is: LLM replies (step 4), then the backend executes trades (step 6). The LLM's text ("Done, bought 10 AAPL") already exists when a trade fails. The plan says "the error is included in the chat response so the LLM can inform the user", which would need a second LLM call that isn't in the 8 steps.

**Recommendation:** no second call.
- Return each action with a status: `executed` (with fill price) or `failed` (with reason).
- The frontend shows actions as inline confirmation/error lines under the message.
- The system prompt tells the LLM to phrase trades as intentions ("Buying 10 AAPL") rather than confirmations.
- Store action results in `chat_messages.actions` and include them in the history sent next turn, so the LLM knows what actually happened.

### 5. Simulator prices reset on every restart
*Sections 6, 7*

Cash and positions persist in SQLite, but `SimulatorDataSource.start()` always starts from `SEED_PRICES`. After a restart every held stock snaps back to its seed price, and unrealized P&L jumps with it. Tickers outside the default 10 are worse: they get a new `random.uniform(50, 300)` price on each restart (`simulator.py:151`), so a PYPL position bought at $120 might be worth $280 after `docker restart`.

**Recommendation:** persist the last price per ticker (a small `last_prices` table, written by the 30-second snapshot task) and seed the simulator from it at startup, falling back to `SEED_PRICES`, then random. This needs a small change so `GBMSimulator` accepts initial prices.

### 6. No shared API contract
*Sections 6, 8*

Section 8 lists endpoints without request or response shapes, so the frontend and backend agents will each guess. Gaps:

- Response bodies for `GET /api/portfolio`, `GET /api/watchlist`, `POST /api/portfolio/trade`, `POST /api/chat`, `GET /api/portfolio/history`.
- Error format: status code and body for a failed trade, e.g. `400 {"error": "Insufficient cash"}`.
- **SSE format doesn't match the code.** Section 6 says each event contains one ticker's data. The built endpoint sends one event per tick with all tickers keyed by symbol, plus `change` and `change_percent` fields (`stream.py:81`). A removed ticker simply disappears from the next event.
- Timestamps: the DB uses ISO strings, SSE uses Unix seconds (float). Both are fine; the contract should say which is where, and that ISO strings are UTC.

Actual SSE payload today:
```
data: {"AAPL": {"ticker": "AAPL", "price": 190.5, "previous_price": 190.42, "timestamp": 1766400000.12, "change": 0.08, "change_percent": 0.042, "direction": "up"}, "GOOGL": {...}}
```

**Recommendation:** add example JSON for every endpoint, in Section 8 or a separate `planning/API_CONTRACT.md`. Back them with Pydantic response models so FastAPI's `/docs` page doubles as a live reference for the frontend agent.

### 7. Trade rules are incomplete
*Sections 7, 8, 12*

The plan covers insufficient cash and insufficient shares. Missing:

- **`quantity > 0` and finite.** Without it, buying -10 shares adds cash. Applies to LLM trades too.
- **Ticker normalization** (uppercase, strip) on every endpoint. The simulator source doesn't do it (`simulator.py:242`); the Massive source does.
- **Selling to zero:** delete the position row. With REAL quantities, 0.3 - 0.1 - 0.2 isn't exactly 0, so treat anything under ~1e-9 as zero.
- **avg_cost:** weighted average on buys, unchanged on sells. Positions table "% change" = (price - avg_cost) / avg_cost.
- **One transaction** per trade: cash update, position upsert, trade insert, snapshot. Use `BEGIN IMMEDIATE` so a manual trade and an LLM trade arriving together can't both pass the cash check.
- **Round cash to cents** after each trade, so float drift doesn't show up as $9,999.999999.

---

## Clarify

### 8. Chat history: no way to reload it, no size limit
*Sections 8, 9*

- No `GET /api/chat` endpoint, so after a page refresh the chat panel is empty while the LLM still sees the old messages. Add one that returns stored messages with their actions.
- "Recent conversation history" has no size. Pick one, e.g. last 20 messages.

### 9. Structured output schema details
*Section 9*

- Make `trades` and `watchlist_changes` required arrays, empty when unused. Strict structured-output modes generally want every field listed as required, and it saves null checks.
- List the allowed values: `side` is `buy | sell`, `action` is `add | remove`. The example only shows `add`.
- Execution order: watchlist changes first, then trades. Each runs independently; a failed trade doesn't undo earlier ones.
- Dollar amounts: users will say "buy $500 of AAPL". The schema only takes quantity, so the system prompt should tell the model to convert using the price in its context.

### 10. LLM failure and missing API key
*Sections 5, 9*

- Timeout, API error or unparseable JSON: the plan doesn't say what the user sees. Suggest a ~30s timeout and a normal chat response with a fixed message ("The assistant is unavailable right now") and no actions.
- Section 5 labels `OPENROUTER_API_KEY` "Required", but only chat needs it. The app should start without it, with chat returning the message above. Relabel to "Required for AI chat".

### 11. LLM_MOCK behavior is undefined
*Sections 9, 12*

The E2E scenario "trade execution appears inline" depends on the mock returning a trade, but the plan only says "deterministic mock responses". Write the rules down so the backend and the test author match, for example:

| Message contains | Mock returns |
|---|---|
| "buy" | buy 1 AAPL |
| "sell" | sell 1 AAPL |
| "add" | watchlist add PYPL |
| anything else | plain message, no actions |

### 12. Main chart has no data source
*Sections 8, 10*

There's no price history endpoint, so the main chart only has what the browser collected from SSE since page load. Click a ticker right after loading and the chart is empty.

**Recommendation:** keep a ring buffer of the last ~1,000 prices per ticker in backend memory (no DB needed) and add `GET /api/prices/{ticker}/history`. Also cap client-side sparkline buffers (e.g. 200 points) so a tab left open for hours doesn't grow without limit.

### 13. "Daily change %" has no definition
*Section 10*

`PriceUpdate.change_percent` is change since the previous tick: 500ms ago with the simulator, 15s with Massive. The simulator has no trading day. Massive's snapshot response does carry a day-change figure, but `massive_client.py` discards it.

**Recommendation:** define it as change since session open. The backend records the first price it sees per ticker (or Massive's previous close) and adds `session_change_percent` to the SSE payload. Label the column "Chg %" rather than "Daily".

### 14. Who computes live portfolio value, and when does the UI refetch?
*Sections 2, 10*

The header shows total value "updating live", but `/api/portfolio` is a one-time fetch. State that the frontend computes live values from the positions list plus SSE prices, and refetches `/api/portfolio` and `/api/watchlist` after a manual trade and after any chat response with executed actions.

### 15. P&L chart is empty on first launch
*Section 7*

The first snapshot comes 30 seconds after startup, so a new user sees an empty chart. Write a $10,000 snapshot when the DB is seeded and one on each startup. Growth (~2,900 rows/day) is fine for SQLite; say no pruning is needed.

### 16. Database init must happen at startup, not first request
*Section 7*

Section 7 allows init "on startup (or first request)". It has to be startup: the market data source needs the watchlist from the DB before it can start. Drop the first-request option and spell out the FastAPI lifespan:

1. Init DB (create tables, seed if empty)
2. Read watchlist and open positions
3. Start market data source with that ticker set
4. Start snapshot task
5. On shutdown: stop snapshot task, stop market data

### 17. SQLite settings and a single worker
*Sections 3, 7, 11*

- Set `PRAGMA journal_mode=WAL` and `PRAGMA busy_timeout=5000` when opening the connection. Snapshot writes, trade writes and portfolio reads overlap; WAL lets reads continue during writes. Cheap insurance at this write volume, not a must.
- Run uvicorn with one worker. The price cache and simulator live in process memory; two workers would mean two simulators showing different prices. Say so in Section 11 so nobody adds `--workers 4`.

### 18. Local development and `.env` loading
*Sections 5, 11*

- Rebuilding Docker for every change is slow. Document a local path: `cd backend && uv run uvicorn app.main:app --reload`, plus `npm run dev` in `frontend/`.
- The dev frontend needs to reach the backend on another port. Next.js rewrites aren't supported with `output: 'export'`, so use a `NEXT_PUBLIC_API_BASE` env var (empty in production, `http://localhost:8000` in dev) and enable CORS for localhost in dev only. (Item 24 removes this problem.)
- `python-dotenv` isn't a dependency, so local uvicorn won't read `.env`. Add it (`uv add python-dotenv`) and load from the project root.
- `docker run --env-file .env` fails if `.env` is missing. Start scripts should copy `.env.example` to `.env` on first run, or stop with a clear message.
- `backend/app/main.py` doesn't exist yet. Name it in the plan along with the lifespan in item 16.

### 19. Ticker input validation
*Sections 8, 9*

Nothing stops "ZZZZ123" or 500 tickers. Suggest: uppercase, 1-5 letters with an optional dot (BRK.B), and a watchlist cap of ~30. Under Massive an invalid ticker never gets a price and sits blank; under the simulator it gets a random price. The plan should say which outcome is acceptable.

### 20. Massive specifics
*Sections 5, 6*

- Section 6 says the poll interval is configurable, but there's no env var for it and `factory.py` always uses 15s. Add `MASSIVE_POLL_INTERVAL` to Section 5, or drop "configurable".
- Outside US market hours real prices don't move. Someone testing in the evening with a Massive key sees a frozen board and no flashes. One line in the README avoids a confusing bug report.

### 21. No reset
*Section 8*

People will experiment and want to start over. `POST /api/portfolio/reset` (cash back to $10k, clear positions, trades and snapshots) is a few lines and saves deleting the Docker volume. Decide whether reset also clears the watchlist and chat.

### 22. Trade history is stored but never shown
*Sections 7, 8*

The `trades` table has no read endpoint and no UI. Either add `GET /api/portfolio/trades` with a small trade log panel, or note that it's an audit log only.

### 23. Cloud deploy won't keep data
*Section 11*

App Runner has no persistent volumes, so the SQLite file resets on each deploy or restart. Fine for a demo; say so in the stretch-goal note.

---

## Simplification opportunities

### 24. Vite instead of Next.js
*Section 3*

With `output: 'export'`, Next.js drops SSR, API routes, middleware, rewrites and default image optimization. What's left is a React build tool. Vite + React produces the same static output, builds faster, and has a working dev proxy (`server.proxy`) that removes the CORS workaround in item 18. Keep Next.js only if the course wants to teach it.

### 25. Make the treemap a stretch goal
*Section 10*

The treemap is the hardest component to get right (layout, labels on small tiles, the one-position case), and Lightweight Charts doesn't include one. A list of position bars (width = weight, color = P&L) covers most of the value. Build the treemap once everything else works.

### 26. Run Playwright locally by default
*Section 12*

The Playwright container setup suits CI but is slow day to day. Make the default `npx playwright test` against the app on localhost:8000, and keep `docker-compose.test.yml` for CI. For the SSE reconnect test, `page.route()` can abort the stream request without restarting the container.

### 27. Smaller schema
*Section 7*

- `watchlist` and `positions`: `(user_id, ticker)` is already unique and nothing looks rows up by UUID. Make it the primary key and drop `id`.
- `user_id` on every table is cheap and fine to keep for teaching, but multi-user would still need auth and sessions. Describe it as forward-looking. The same goes for the multi-user claim in Section 6: the SSE endpoint sends every tracked ticker to every client, so multi-user would need per-client filtering.

### 28. Consider whole shares only
*Sections 7, 10*

Fractional shares bring the epsilon handling in item 7 and a display question (how many decimals?). Whole shares keep the math exact; the cost is that "buy $500 of AAPL" rounds down. If fractional stays, set a display precision (e.g. 4 decimals) and a minimum (e.g. 0.0001).

---

## Errors and nits in the plan text

29. Section 10 calls Recharts "canvas-based". Recharts renders SVG; Lightweight Charts is the canvas one and the better fit for the price and P&L charts.
30. Section 4 shows `backend/db/`, but backend code lives under `backend/app/`. Schema code belongs in `backend/app/db/` (item 1).
31. `.gitignore` covers `db.sqlite3` but not `*.db`, `*.db-wal` or `*.db-shm`, so a locally created `db/finally.db` would be committed. Add those patterns.
32. Section 4's tree is the target state. Add a note that only `backend/app/market/` exists so far, so agents don't go looking for missing files.
33. Price direction is shown by color only. Add a +/- sign or arrow glyph next to change values for color-blind users.
34. State that all DB timestamps are ISO 8601 in UTC (`2026-12-22T10:00:00Z`).

---

## Decisions needed from the plan owner

| # | Decision | Suggested default |
|---|---|---|
| 3 | Trade on an untracked ticker: reject or auto-add? | Reject with clear error |
| 12 | Main chart: backend history buffer or since-page-load only? | In-memory ring buffer |
| 21 | Does reset clear watchlist and chat? | Clear chat, keep watchlist |
| 24 | Next.js or Vite? | Vite, unless Next.js is a course goal |
| 25 | Treemap now or later? | Later; bar list first |
| 28 | Fractional or whole shares? | Fractional, 4-decimal display |
