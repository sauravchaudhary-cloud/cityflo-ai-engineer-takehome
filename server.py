# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["mcp==2.3.0"]
# ///
"""Cityflo route-lateness MCP server (stdio). Run: uv run --script server.py

Every rule behind Priya's verdict is a constant below. DECISION.md says why each is set where it is.
Data-retention memo: tools return computed numbers, trip ids and whitelisted raw columns only, never free
text, and every response passes through PHONE redaction. The ops log is never read.
"""
import csv
import json
import re
import statistics
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from mcp.server.mcpserver import MCPServer

DATA = Path(__file__).parent / "data"
FMT = "%Y-%m-%d %H:%M"
LOCAL = timedelta(hours=5, minutes=30)  # scheduled times are Mumbai wall-clock; arrivals are normalised to it
EARLY, LATE = -1, 5                    # on time = 1 min early .. 5 min late, inclusive
APOLOGY = 10                           # trips >10 min late go to the CRM apology flow (trip ids only)
COUPON = 45                            # trips >45 min late: candidates for Cityflo's "non-completion" free-ride coupon
LATE_SHARE, LATE_DAYS = 0.30, 4        # route LATE: >=30% of known trips late for the week AND on >=4 days
INCIDENT = 15                          # a route-day with median delay >=15 min is a named incident
STUCK_INVALID, STUCK_VALID = 3, 5      # same logged arrival time on this many days for one vehicle series
KEEP = ("trip_id", "route", "vehicle_series", "scheduled_departure", "scheduled_runtime_min",
        "actual_arrival", "tz_offset", "actual_departure")  # the only raw columns ever echoed back
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)|(?<!\d)\d{10,}(?!\d)")
RULES = {"lateness": "actual arrival (IST) - (scheduled departure + scheduled_runtime_min), minutes; minus = early",
         "on_time_window_min": [EARLY, LATE], "route_late_if": f">={LATE_SHARE:.0%} of known trips >{LATE} min late "
         f"for the week AND on >={LATE_DAYS} days", "worst_three": "LATE routes by weekly late %, then median delay",
         "crm_apology": f"trips >{APOLOGY} min late", "coupon_candidate": f"trips >{COUPON} min late",
         "pending": "trips on an incident day wait for verification", "incident": f"route-day median delay >={INCIDENT} min",
         "stuck_unit": f"same logged arrival time on >={STUCK_INVALID} days if invalid, >={STUCK_VALID} if valid",
         "unknown": "arrival missing/unparseable or at/before scheduled departure: excluded from percentages",
         "rec114": "shown for schedule_v2 routes, never used in a verdict"}

server = MCPServer("cityflo-lateness", instructions="Route lateness for Priya's Friday review. Start with "
                   "route_verdicts; drill in with route_detail, trip and data_quality.")


def offset(s):
    m = re.fullmatch(r"([+-])(\d\d):(\d\d)", (s or "").strip())
    if not m:
        raise ValueError(f"bad offset {s!r}")
    d = timedelta(hours=int(m[2]), minutes=int(m[3]))
    return d if m[1] == "+" else -d


def minutes(td):
    return round(td.total_seconds() / 60)


def parse(r):
    t = {k: r[k] for k in KEEP if r.get(k) is not None}
    t.update(date=(r.get("scheduled_departure") or "")[:10], delay_min=None, status="unknown")
    try:
        dep = datetime.strptime(r["scheduled_departure"], FMT)
        planned = int(r["scheduled_runtime_min"])
    except (KeyError, TypeError, ValueError):
        return {**t, "reason": "schedule fields do not parse"}
    try:
        arr = datetime.strptime(r["actual_arrival"], FMT) + LOCAL - offset(r["tz_offset"])
    except (KeyError, TypeError, ValueError):
        return {**t, "reason": "arrival timestamp missing or does not parse"}
    if r["tz_offset"].strip() != "+05:30":
        t["offset_fixed"] = f'{r["tz_offset"]} -> +05:30'
    if arr <= dep:
        return {**t, "reason": "arrival at or before scheduled departure"}
    t["arrival_ist"] = arr.strftime(FMT)
    t["actual_runtime_min"] = minutes(arr - dep)
    t["delay_min"] = d = t["actual_runtime_min"] - planned
    t["status"] = "early" if d < EARLY else "on_time" if d <= LATE else "late"
    if r.get("actual_departure"):  # absent this week; splits delay into departure + road when a file carries it
        try:
            t["departure_delay_min"] = minutes(datetime.strptime(r["actual_departure"], FMT) - dep)
            t["road_delay_min"] = d - t["departure_delay_min"]
            t["left_early"] = t["departure_delay_min"] < EARLY
        except ValueError:
            t["departure_split"] = "actual_departure does not parse"
    return t


def load(trips_csv=""):
    with open(trips_csv or DATA / "trips.csv", newline="") as f:
        return [parse(r) for r in csv.DictReader(f)]


def load_schedule(schedule_csv=""):
    p = Path(schedule_csv) if schedule_csv else DATA / "schedule_v2.csv"
    if not p.exists():
        return {}
    with open(p, newline="") as f:
        return {r["route"]: (int(r["revised_runtime_min"]), r["effective_date"]) for r in csv.DictReader(f)}


def share(ts, status="late"):
    return sum(t["status"] == status for t in ts) / len(ts) if ts else None


def pct(x):
    return None if x is None else round(100 * x, 1)


def median(xs):
    return statistics.median(xs) if xs else None


def group(trips, key=lambda t: t["route"]):
    g = defaultdict(list)
    for t in trips:
        g[key(t)].append(t)
    return g


def incidents(trips):
    days = group([t for t in trips if t["delay_min"] is not None], lambda t: (t["route"], t["date"]))
    return {k: v for k, v in days.items() if median([t["delay_min"] for t in v]) >= INCIDENT}


def stuck_units(trips):
    seen = defaultdict(lambda: defaultdict(list))
    for t in trips:
        logged = (t.get("actual_arrival") or "")[11:]
        if logged:
            seen[(t.get("vehicle_series"), logged)][t["date"]].append(t["trip_id"])
    flags = []
    for (series, logged), days in sorted(seen.items()):
        valid = re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", logged) is not None
        if len(days) >= (STUCK_VALID if valid else STUCK_INVALID):
            flags.append({"vehicle_series": series, "logged_time": logged, "valid_time": valid, "days": sorted(days),
                          "trip_ids": sorted(i for ids in days.values() for i in ids)})
    return flags


def verdict(by_day):
    """{date: [delay_min, ...]} -> (weekly late share, days >=30% late, verdict). The one place the rule lives."""
    late = lambda xs: sum(x > LATE for x in xs) / len(xs)
    delays = [x for xs in by_day.values() for x in xs]
    if not delays:
        return None, 0, "UNKNOWN"
    weekly, days = late(delays), sum(late(xs) >= LATE_SHARE for xs in by_day.values())
    return weekly, days, "LATE" if weekly >= LATE_SHARE and days >= LATE_DAYS else "ON TIME"


def rec114(known, revised, effective):
    by_day = defaultdict(list)
    for t in known:
        by_day[t["date"]].append(t["actual_runtime_min"] - revised if t["date"] >= effective else t["delay_min"])
    weekly, days_late, v = verdict(by_day)
    return {"revised_runtime_min": revised, "effective_date": effective, "late_pct": pct(weekly),
            "median_delay_min": median([x for xs in by_day.values() for x in xs]),
            "days_30pct_late": f"{days_late}/{len(by_day)}", "verdict_if_applied": v}


def summary(route, ts, schedule, inc):
    known = [t for t in ts if t["delay_min"] is not None]
    days = group(known, lambda t: t["date"])
    weekly, days_late, verdict_ = verdict({d: [t["delay_min"] for t in v] for d, v in days.items()})
    s = {"route": route, "verdict": verdict_, "late_pct": pct(weekly), "on_time_pct": pct(share(known, "on_time")),
         "early_pct": pct(share(known, "early")), "median_delay_min": median([t["delay_min"] for t in known]),
         "days_30pct_late": f"{days_late}/{len(days)}", "known": len(known), "unknown": len(ts) - len(known),
         **{k: len(v) for k, v in remedies(known, inc).items()}}
    split = [t for t in known if "departure_delay_min" in t]
    if split:
        s.update(median_departure_delay_min=median([t["departure_delay_min"] for t in split]),
                 median_road_delay_min=median([t["road_delay_min"] for t in split]),
                 left_early=sum(t["left_early"] for t in split))
    if route in schedule:
        s["rec114_view_not_used"] = rec114(known, *schedule[route])
    return s


def out(*objs):
    return PHONE.sub("[redacted-phone]", "\n".join(json.dumps(o, default=str) for o in objs))


def incident_rows(inc):
    return [{"route": r, "date": d, "trips": len(v), "median_delay_min": median([t["delay_min"] for t in v]),
             "pending_ids": [t["trip_id"] for t in v if t["delay_min"] > APOLOGY]} for (r, d), v in sorted(inc.items())]


def remedies(trips, inc):
    """Trip ids per CRM tier. Trips on an unverified incident day go to the *_pending lists."""
    q = {"apology": [], "apology_pending": [], "coupon": [], "coupon_pending": []}
    for t in trips:
        if (t["delay_min"] or 0) > APOLOGY:
            pend = "_pending" if (t["route"], t["date"]) in inc else ""
            q["apology" + pend].append(t["trip_id"])
            if t["delay_min"] > COUPON:
                q["coupon" + pend].append(t["trip_id"])
    return q


@server.tool()
def route_verdicts(trips_csv: str = "", schedule_csv: str = "") -> str:
    """Priya's answer: one verdict per route, the ranked worst three, incidents and data flags.
    Line 1 is the headline; then one JSON line per route (LATE first, by weekly late %).
    trips_csv / schedule_csv: optional paths to another week's files (default: data/)."""
    trips, schedule = load(trips_csv), load_schedule(schedule_csv)
    inc = incidents(trips)
    rows = [summary(r, ts, schedule, inc) for r, ts in group(trips).items()]
    rows.sort(key=lambda s: (s["verdict"] != "LATE", -(s["late_pct"] or 0), -(s["median_delay_min"] or 0), s["route"]))
    late = [s["route"] for s in rows if s["verdict"] == "LATE"]
    head = {"rules": RULES, "trips": len(trips), "unknown_trips": sum(t["delay_min"] is None for t in trips),
            "late_routes": late, "worst_three": late[:3], "incidents": incident_rows(inc),
            "stuck_unit_flags": [(f["vehicle_series"], f["logged_time"], len(f["days"])) for f in stuck_units(trips)],
            "crm_trips": {k: len(v) for k, v in remedies(trips, inc).items()}}
    if not any("departure_delay_min" in t for t in trips):
        head["departure_split"] = "not available: no actual_departure column, so lateness is arrival-only"
    return out(head, *rows)


@server.tool()
def route_detail(route: str, trips_csv: str = "", schedule_csv: str = "") -> str:
    """Click into one route (e.g. R-14): its summary, each day, every late and unknown trip by id."""
    trips = load(trips_csv)
    ts = [t for t in trips if t["route"] == route]
    if not ts:
        return out({"error": f"no trips for route {route!r}"})
    inc = incidents(trips)
    days = []
    for d, v in sorted(group(ts, lambda t: t["date"]).items()):
        known = [t for t in v if t["delay_min"] is not None]
        days.append({"date": d, "known": len(known), "unknown": len(v) - len(known), "late_pct": pct(share(known)),
                     "median_delay_min": median([t["delay_min"] for t in known]), "incident": (route, d) in inc})
    late = [[t["trip_id"], t["scheduled_departure"], t["delay_min"]] for t in ts if t["status"] == "late"]
    unknown = [[t["trip_id"], t["reason"]] for t in ts if t["status"] == "unknown"]
    return out(summary(route, ts, load_schedule(schedule_csv), inc), *days,
               {"late_trips [id, scheduled_departure, delay_min]": late}, {"unknown_trips": unknown})


@server.tool()
def trip(trip_id: str, trips_csv: str = "") -> str:
    """One trip: whitelisted raw columns, the IST-normalised arrival, delay, status and any fix applied."""
    t = next((t for t in load(trips_csv) if t["trip_id"] == trip_id), None)
    return out(t or {"error": f"no trip {trip_id!r}"})


@server.tool()
def crm_queue(trips_csv: str = "") -> str:
    """Trip ids for the CRM. apology: >10 min late. coupon: >45 min late, a candidate for Cityflo's free-ride coupon
    for non-completion of service. *_pending: on an unverified incident day. Ids only: the CRM resolves riders."""
    trips = load(trips_csv)
    return out(remedies(trips, incidents(trips)))


@server.tool()
def data_quality(trips_csv: str = "") -> str:
    """Every row the rules touched: unknown trips by reason, offset fixes, stuck-unit flags, incidents."""
    trips = load(trips_csv)
    unknown = group([t for t in trips if t["status"] == "unknown"], lambda t: t["reason"])
    return out({"trips": len(trips), "unknown_by_reason": {k: [t["trip_id"] for t in v] for k, v in unknown.items()},
                "offset_fixed": [[t["trip_id"], t["offset_fixed"], t["delay_min"]] for t in trips if "offset_fixed" in t],
                "stuck_unit_flags": stuck_units(trips), "incidents": incident_rows(incidents(trips))})


if __name__ == "__main__":
    server.run()
