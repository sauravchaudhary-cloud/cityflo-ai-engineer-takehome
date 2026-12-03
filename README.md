# Cityflo route lateness: take-home

- **`DECISION.md`**: the verdict for Priya, and the reasoning behind each call.
- **`decisions.jsonl`**: the steering ledger. An `anchor` of `turn N (timestamp)` means the Nth message typed to
  the agent in the transcript. Slash-command records like `/mcp` don't count as turns.
- **`server.py`**: the MCP server.

## Run it

You need [uv](https://docs.astral.sh/uv/). It fetches Python 3.13 and `mcp` on first run.

```sh
uv run --script server.py          # start the MCP server (stdio)
uv run --script test_lateness.py   # run the check, which prints "ok"
```

**Claude Code:** `.mcp.json` registers the server as `cityflo-lateness`. Open Claude Code in this folder, approve the
server, then ask it to run `route_verdicts`.

**Other MCP clients:** use `uv run --script /path/to/server.py` as a stdio command.

## Tools

| Tool | Returns |
|---|---|
| `route_verdicts(trips_csv?, schedule_csv?)` | The headline (worst three, LATE routes, incidents, stuck devices, refund queue), then one line per route |
| `route_detail(route)` | One route, day by day, with every late and unknown trip by id |
| `trip(trip_id)` | One trip: allowed raw columns, IST arrival, delay, status, any fix applied |
| `crm_queue()` | Trip ids for the CRM: apology (>10 min late) and coupon candidates (>45 min), with pending ones listed separately |
| `data_quality()` | Every row a rule touched: unknown trips by reason, offset fixes, stuck devices, incidents |

Every tool takes an optional `trips_csv` path, so you can point it at another week's file. Rule thresholds are the
constants at the top of `server.py`, and `DECISION.md` explains each one.
