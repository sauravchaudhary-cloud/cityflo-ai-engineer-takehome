# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["mcp==2.3.0"]
# ///
"""The one check: uv run --script test_lateness.py"""
import json

from server import PHONE, parse, route_verdicts, stuck_units


def row(arr, dep="2026-08-03 08:00", tz="+05:30", **kw):
    return {"trip_id": "T", "route": "R-01", "vehicle_series": "01", "scheduled_departure": dep,
            "scheduled_runtime_min": "40", "actual_arrival": arr, "tz_offset": tz, **kw}


# on-time window is 1 min early .. 5 min late
assert [parse(row(f"2026-08-03 08:{m}"))["status"] for m in ("38", "39", "45", "46")] == ["early", "on_time", "on_time", "late"]
# unreliable arrivals become unknown, never on time
assert parse(row("2026-08-03 08:60"))["status"] == "unknown"
assert parse(row("2026-08-03 07:55"))["status"] == "unknown"
# 03:12 stamped +00:00 is 08:42 IST
t = parse(row("2026-08-03 03:12", tz="+00:00"))
assert t["delay_min"] == 2 and "offset_fixed" in t
# arrival delay = departure delay + road delay, when the column exists
t = parse(row("2026-08-03 08:50", actual_departure="2026-08-03 08:04"))
assert (t["departure_delay_min"], t["road_delay_min"], t["left_early"]) == (4, 6, False)
# stuck units: an invalid time on 3 days flags; a valid time needs 5
days = [f"2026-08-0{d}" for d in range(3, 8)]
assert len(stuck_units([parse(row(f"{d} 08:60", dep=f"{d} 07:00")) for d in days[:3]])) == 1
assert stuck_units([parse(row(f"{d} 07:44", dep=f"{d} 07:00")) for d in days[:4]]) == []
assert len(stuck_units([parse(row(f"{d} 07:44", dep=f"{d} 07:00")) for d in days])) == 1
# phone numbers are redacted; trip ids and timestamps are not
assert PHONE.sub("X", "call 98765 43210 / +919876543210 re T1-06001 at 2026-08-03 17:52") == "call X / X re T1-06001 at 2026-08-03 17:52"

# this week's answer, the one DECISION.md defends
head = json.loads(route_verdicts().splitlines()[0])
assert head["worst_three"] == ["R-14", "R-33", "R-26"], head["worst_three"]
assert sorted(head["late_routes"]) == ["R-14", "R-26", "R-31", "R-33", "R-37"], head["late_routes"]
assert head["unknown_trips"] == 42 and [i["route"] for i in head["incidents"]] == ["R-35"]
assert head["stuck_unit_flags"] == [["27", "08:60", 3]], head["stuck_unit_flags"]
assert head["crm_trips"] == {"apology": 118, "apology_pending": 19, "coupon": 0, "coupon_pending": 16}, head["crm_trips"]
print("ok")
