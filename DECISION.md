# Route lateness: week of Mon 3 – Sun 9 Aug 2026

**For:** Priya, Ops Lead (Mumbai North), for the Friday regional review.
**Source:** `trips.csv`, 5,292 trips on 40 routes. All numbers come from the `cityflo-lateness` MCP server in this
repo, and anyone can check them:

- `route_verdicts` gives this whole page.
- `route_detail R-xx` shows one route day by day, with every late and unknown trip by id.
- `trip T1-xxxxx` shows one trip and any fix applied to it.
- `data_quality` lists every row a rule touched.

## The answer

**Worst three: R-14, R-33, R-26.**

| # | Route | Trips late (>5 min) | Days ≥30% late | Median delay | Trips >10 min late |
|---|---|---|---|---|---|
| 1 | **R-14** | 72.0% (85 of 118) | 7 / 7 | +8 min | 28 |
| 2 | **R-33** | 47.1% (49 of 104) | 7 / 7 | +5 min | 8 |
| 3 | **R-26** | 42.7% (44 of 103) | 5 / 7 | +4 min | 4 |

- **Also LATE:**
  - **R-37:** 40.0%, almost tied for #3.
  - **R-31:** 33.0%, mild. None of its trips was more than 10 min late.
- **ON TIME:** the other 35 routes. Two need a note:
  - **R-35:** ON TIME under the rule, but Wednesday 5 Aug is a **named, unverified incident**: all 19 trips that
    day ran a median 52 min late. The apologies for those 19 trips, and the coupon review for the 16 that ran
    more than 45 min late, wait for verification. Nothing is denied.
  - **R-17:** ON TIME at 27.9%, just under the line. **On watch.**
- **Device to send to maintenance:** vehicle series 27 logged the impossible time `08:60` on three different
  days (T1-03396, T1-03414, T1-03490).
- **Two departures from instructions, stated up front:**
  - REC-114 was **not applied** (call 5).
  - The ops log was **not used** to excuse any delay. It doesn't match this week's data (call 7).

## The rules

Run these on next week's file and you will get the same kind of answer. The rules are constants at the top of
`server.py`.

1. **Lateness of a trip** = actual arrival − (scheduled departure + `scheduled_runtime_min`), in minutes. Minus
   means early. Each arrival is first converted to IST (+05:30) using the device's own `tz_offset`.
2. **Trip status:**
   - *early*: more than 1 min early
   - *on time*: from 1 min early to 5 min late, inclusive
   - *late*: more than 5 min late

   Arriving early is not counted as a failure.
3. **Unknown trip:** the arrival is missing, impossible to read (e.g. `08:60`), or at or before the scheduled
   departure. The trip stays on record as having run, but it counts in no percentage. This week there are 42.
4. **Route verdict:** LATE if **both** of these hold. Otherwise ON TIME.
   - At least 30% of the route's known trips were late over the whole week.
   - At least 30% were late on at least 4 of the 7 days.
5. **Worst three:** the LATE routes ranked by weekly late %. Ties go to the higher median delay, then to the
   route id.
6. **What each route shows:** the % of trips late, on time and early, plus the **median** delay. Never the mean,
   because early and late trips cancel out in a mean and one bad row can swing it.
7. **Incident:** a route-day with a median delay of 15 min or more is reported separately, by name. It stays in
   the data and gets no special treatment in the verdict.
8. **Stuck device:** a vehicle series is flagged to maintenance if it logs the same arrival time on several
   different days:
   - 3 or more days if that time is invalid (like `08:60`)
   - 5 or more days if it is a valid time
9. **Rider remedies, in two tiers.** They go by trip, never by the route's verdict.
   - **More than 10 min late:** the trip id goes to the **CRM apology flow**.
   - **More than 45 min late:** the trip is also a **candidate for Cityflo's free-ride coupon**, which its
     published policy gives for "non-completion of service".

   Trips inside an unverified incident are listed as *pending verification*. The tool hands over trip ids only,
   and the CRM finds the riders.
10. **REC-114:** never used for a verdict. Its figures are shown alongside, for reconciliation only.
11. **Ops log:** not used.
12. **Data retention:** the tool returns only computed numbers, trip ids and a fixed list of raw columns. It never
    returns free text, and every response passes through a phone-number filter.

**What the data can't tell us:** the export has no actual departure time. So we can't separate "left late" from
"slow on the road", and we can't catch buses that left early. If a future export has an `actual_departure`
column, the tool splits the delay automatically.

## The calls the review will fight

### 1. Worst three is R-14, R-33, R-26, with R-26 ahead of R-37 for #3

- **Rule:** rules 4 and 5.
- **R-14 and R-33 are not in doubt.** Both were late on all 7 days. We tried five measures (mean, median, 90th
  percentile, % late, % over 10 min). These two are #1 and #2 on all of them, except where R-35's one bad day
  inflates the mean or the 90th percentile.
- **Where it breaks: R-37.**
  - R-26 had 44 of 103 trips late (42.7%). R-37 had 42 of 105 (40.0%). That is two trips apart.
  - R-37 was late on more days (6 vs 5) and had more trips over 10 min late (5 vs 4). On either of those
    measures, R-37 would be #3.
  - We keep the weekly-share ranking because it counts every trip exactly once. Changing the tie-break after
    seeing the result is exactly what a hostile reviewer would accuse us of.
- **Cost and who pays:** no extra cost to any depot head. R-26 and R-37 are both LATE, so both lose the
  on-time incentive whatever the order. The ranking only decides where the review spends its attention. If we
  have the order wrong, R-37's riders wait one more cycle for a fix.
- **What would change it:** R-37 beating R-26 on weekly late % next week, or the review deciding that "days
  late" should outrank weekly share.

### 2. R-31 is LATE, although mild

- **Rule:** rule 4.
  - Weekly: 33.0% late.
  - At least 30% late on 4 of 7 days: Tue 50%, Wed 37.5%, Fri 31.2%, Sat 37.5%.
- **Where it breaks: trip T1-04058** (Fri 7 Aug, 6 min late).
  - Friday had 5 late trips out of 16. If this one trip had been one minute faster, Friday would drop to 25%. R-31
    would then be late on only 3 of 7 days, which makes it ON TIME.
  - No R-31 trip was more than 10 min late.
  - We keep the flag anyway. One trip in three on R-31 was late (37 of 112), and riders notice that. A threshold
    that gets moved for the route it is about to catch is no threshold at all.
- **Cost and who pays:** R-31's depot head loses the on-time incentive on a route with no trip in the apology
  flow (none over 10 min). Measured against harm to riders, this is the most expensive flag on the list.
- **What would change it:**
  - T1-04058 shown at 5 min or less in another record (ticketing, depot log). R-31 is then ON TIME. **Check this
    before the review.** Our times are in whole minutes and a device clock one minute off is normal, so this
    verdict sits inside the error of our own data.
  - R-31 coming in under 30% on 4 or more days next week.
  - Cityflo's incentive scheme already defining "late" as more than 10 min. Under that definition R-31 is clean.

### 3. R-17 is ON TIME, but on watch

- **Rule:** rule 4.
  - Weekly: 27.9% late (41 of 147).
  - At least 30% late on only 2 of 7 days.
- **Where it breaks: Friday 7 Aug.**
  - That day 52% of R-17's trips were late, including T1-02139 (+14 min) and T1-02137, T1-02142 and T1-02152
    (+11 min each).
  - Over the week R-17 had 7 trips more than 10 min late. That is more than R-26 (4) or R-31 (0), both of which we
    flag.
  - Our rule measures *how often* a route is late, not *how badly*.
  - We keep it because R-17's lateness is concentrated on one day. The 4-of-7-days test exists precisely so that
    one bad day doesn't decide a verdict.
- **Cost and who pays:** the riders on those 7 trips still get the CRM apology, trip by trip. What they lose
  is a fix order for the route. The depot head keeps his incentive.
- **What would change it:** one more week with at least 30% late on 2 or more days (Fridays repeating, for
  example) would put R-17 on the LATE list.

### 4. R-35 is ON TIME; Wednesday 5 Aug is an unverified incident

- **Rule:**
  - Rule 4 gives the verdict: R-35 was at least 30% late on only 1 of 7 days.
  - Rule 7 names Wednesday 5 Aug as an incident (median delay +52 min).
- **Where it breaks: T1-04505 to T1-04523**, all 19 trips on Wed 5 Aug, each 36 to 61 min late.
  - If those delays were real, R-35 had the second-worst week for riders: 21 trips more than 10 min late (19
    pending + 2), behind only R-14's 28. Our verdict still says ON TIME.
  - **Why we keep it:**
    - On the other 6 days, R-35 is one of the better routes (median delay 0 to 2 min).
    - No other route was affected that day.
    - The delay doesn't vary with time of day or planned runtime, which looks like a device clock running wrong.
      But the spread is twice R-35's normal, so we can't prove that.
  - We won't take a depot head's incentive away over what may be a faulty GPS unit. We also won't delete 19
    busloads of possibly real delay.
- **Cost and who pays:** the 19 apologies, and the coupon review for the 16 trips more than 45 min late, are on
  hold, not denied. Those 16 are the only coupon candidates in the whole week. The verdict doesn't depend on the
  investigation:
  - If the delays were real, R-35 is 24.2% late for the week.
  - If the device was wrong and those 19 trips become unknown, it is 11.5%.
  - Both are under 30%.
- **What would change it:**
  - Depot logs, or ticket and boarding records, for Wed 5 Aug. If real, send the 19 apologies and put the 16 trips over 45 min forward for the
    coupon. If it was the device,
    mark those trips unknown and fix the unit.
  - Separately, R-35 being at least 30% late on 3 more days would make it LATE.

### 5. REC-114 not applied: we went against a signed-off directive

- **Rule:** rule 10. Every route is judged against the timetable in the export, which is the one riders were sold.
- **Why:**
  1. The directive applies to "the 4xx vehicle series". But `vehicle_series` holds two digits and equals the
     route number on all 5,292 rows, so no trip can be identified as 4xx.
  2. It replaces each trip's own planned runtime (35 to 55 min) with one flat number. R-14 runs about 8 min over
     its plan in every slot. T1-01710 (planned 35, took 43) and T1-01729 (planned 55, took 63) both ran 8 min
     over. Against a flat 53, the first becomes 10 min *early* and the second 10 min *late*.
  3. The "no change" row isn't really no change. Applying R-27's 45 min flips R-27 from ON TIME (22.4%) to LATE
     (43.4%, 5 of 7 days).
  4. R-14 was just as late on Monday and Tuesday, before the directive's effective date.
  5. Its stated purpose is to make the numbers "line up with what the review already has". That is a reporting
     reason, not evidence that riders didn't wait.
- **Where it breaks: T1-01717** (Wed 5 Aug, planned 50 min, took 56). We call it late (+6 min). Against REC-114's
  53 min it would be on time (+3 min). If riders had been told 53 minutes, we would be wrong on this trip and on
  every trip like it.
- **Cost and who pays: Priya pays, not a depot head.** Applying REC-114 would not clear R-14. It is LATE under
  both timetables, so not applying it costs R-14's depot head nothing extra. What applying it *would* do:

  | Route | Export timetable (our verdict) | REC-114 applied (not used) |
  |---|---|---|
  | R-14 | **LATE**: 72.0%, 7 of 7 days, ranked #1 | **LATE**: 43.2%, 4 of 7 days, would rank #3 |
  | R-27 | ON TIME: 22.4%, 0 of 7 days | **LATE**: 43.4%, 5 of 7 days, would rank #2 |
  | Worst three | R-14, R-33, R-26 | R-33, R-27, R-14. R-26 drops out. |

  - **R-27 is the strongest point Priya can use.** The file labels it "no change", yet applying it would cost
    R-27's depot head his incentive for nothing. That shows `schedule_v2.csv` doesn't reconcile with the export.
  - What our decision really costs is that Priya's R-14 figure (72%) won't match the roughly 43% the review
    already has, and she has to defend going against a signed-off directive.
  - The table above is for reconciliation. The REC-114 figures also appear in the route table below. We will tell
    whoever signed REC-114 directly.
- **What would change it:**
  - Evidence that riders were shown a 53-minute R-14 timetable from 5 Aug, in the app or on notices. Then we apply
    it to R-14 from that date.
  - If R-14's plan is simply too tight, the right fix is to add about 8 min to every slot, tell riders, and
    measure against the new plan from the following week.

### 6. Unreliable rows kept as unknown; one time-zone offset fixed

- **Rule:** rule 3, plus converting every arrival to IST.
- **What this covered:**
  - **24 trips logged `08:60`.** That is an impossible time, not 09:00. For example, T1-02034 departed at 20:18.
  - **18 trips logged an arrival exactly 5 min before departure.**
  - All 42 stay on record as unknown.
  - **T1-02864 (R-23) was stamped +00:00.** 01:32 UTC is 07:02 IST, which makes it a normal trip, 2 min early.
    Left uncorrected it reads 332 min early, and on a mean it would make R-23 look like the best route in the
    city.
- **Where it breaks:** if a bus drops its data exactly when it is late, leaving unknown trips out hides lateness.
  - The worst case is R-27, which has 4 unknown trips, 3 of them from the stuck `08:60` unit. If all 4 were late,
    R-27 would be 24.5% late, still ON TIME.
  - We checked every route. **No verdict changes even if every unknown trip were late, or every one on time.**
- **Cost and who pays:** nothing this week.
- **What would change it:** unknown trips piling up on a route that sits near 30%. Then that route's verdict
  should be marked "unconfirmed" rather than stated.

### 7. Ops log not used

- **Rule:** rule 11.
- **Why:**
  - Priya's note calls it *last week's* log.
  - It has no key that joins it to the trips.
  - This week's data shows none of what it describes. Across the city, the median delay is +1 to +2 min for every
    day and every time band. There is no Wednesday-morning western-corridor delay and no Wednesday-evening
    slowdown.
- **Where it breaks: R-35 on Wed 5 Aug.** This is the one place someone could argue the log ("Wed… diverted ~35
  min all AM") explains a delay. It doesn't fit: R-35 was late all day (06:35 to 20:21) by a median 52 min, and
  no other route moved.
- **Cost and who pays:** none. No delay is excused.
- **What would change it:** a dated log for *this* week, or a route-to-corridor map that shows a matching delay.

### 8. Stuck-device flag

- **Rule:** rule 8.
- **Why the thresholds differ:**
  - The simpler rule ("same time on 3+ days") flags 11 vehicle series this week. We shuffled each series' arrival
    times at random as a test, and that also produced about 10 flags a week. So the simple rule is mostly
    coincidence.
  - An invalid time like `08:60` can't repeat by coincidence, so 3 days is enough for those.
  - A valid time has to repeat on 5 days. That should give roughly one false alarm every couple of years.
- **Where it breaks:** a genuinely stuck unit repeating a *valid* time on 3 or 4 days goes unflagged. For example,
  series 30 logged 20:05 on Wed, Thu and Fri. That is almost certainly coincidence, but if it isn't, we miss it.
- **Cost and who pays:** maintenance gets one ticket this week (series 27) instead of 11, most of which would be
  false alarms.
- **What would change it:** a real bus or device id in the export. The test could then run per device and be much
  sharper.

### 9. Data retention

- **Rule:** rule 12.
- **Why:**
  - Complying costs nothing this week. `trips.csv` has no rider phone numbers or complaint text, and the tool
    never reads the ops log.
  - We built the guard anyway, for the next file: a fixed list of allowed columns, plus a phone-number filter on
    every response.
  - The same rule applied while this analysis was done: no raw rider data was printed.
- **Where it breaks:** the filter is a pattern match. It would also blank out a legitimate 10-digit ticket number,
  and it wouldn't catch a phone number written out in words.
- **What would change it:** a ticket file with a defined layout. We would then allow only the ticket id and
  category, and drop everything else.

## Costs, counted in trips

This is an assumption, stated openly. We have no fares, seat counts or route-to-depot map, so we count costs in
trips. That makes every figure a floor, because each late trip carries many riders. **Neither line below is an
existing Cityflo threshold.** Both tiers are our proposal.

- **Tier 1, CRM apology (trips more than 10 min late):** 118 confirmed, plus 19 pending (R-35 on Wednesday).
  That is 137 of the 5,250 known trips, or 2.6%.
  - 45 of the 118 are on the five LATE routes: R-14 28, R-33 8, R-37 5, R-26 4, R-31 0. The other 73 are on ON
    TIME routes.
  - **Why 10 min:** it is twice the 5-minute on-time window, and it catches only 2.6% of trips. So it marks
    "seriously late", not everyday variation. An apology sent when it wasn't needed costs almost nothing, so this
    line doesn't need a policy behind it.
- **Tier 2, free-ride coupon candidate (trips more than 45 min late):** 0 confirmed, and 16 pending, all R-35 on
  Wednesday.
  - **Why 45 min:** rides are planned at 35 to 55 min, so a 45-minute delay roughly doubles the trip. In practice
    the service wasn't delivered.
  - Cityflo already has a remedy for that: "In case of non-completion of service by Cityflo, a free ride coupon
    will be provided to the user, as and when deemed appropriate by Cityflo."
    ([Subscription Policy](https://www.cityflo.com/subscription-policy/) item 8; the
    [Flexi Pass Policy](https://www.cityflo.com/flexi-pass-policy/), item 11, says the same.) We only nominate
    trips. Cityflo decides.
  - We considered 45 min as a general refund line and rejected it. This week it catches no confirmed trip at
    all, and R-14's 28 trips that ran 11 to 18 min late would get nothing.
- **Remedies go by trip; verdicts go by route.**
  - A verdict describes how a route did over the week. It decides the depot head's incentive and which routes get
    fixed.
  - A remedy is about one rider on one trip. If the bus was more than 10 min late, that rider waited, however the
    route did on average.
  - If remedies followed the verdict, riders on 73 of the 118 trips would get nothing, and that comes back as
    complaints.
  - R-35's Wednesday trips stay pending until the depot or ticket records are checked.
- **Data retention:** the CRM gets trip ids only, from the `crm_queue` tool, and looks up who was booked itself.
  No rider details pass through the tool.
- **Depot-head incentive:** 5 routes flagged. Without the route-to-depot map we can't say how many depot heads
  that is. At most 5.

## The call we're least sure of

**R-31 flagged LATE (call 2).**

- **Why it's shaky:**
  - The whole verdict depends on one trip, T1-04058 on Friday, which was 6 min late. One minute less and R-31
    is ON TIME.
  - Times are recorded in whole minutes, and a device clock one minute off is ordinary. So this verdict sits
    inside the error of our own data, and a depot head's incentive depends on it.
  - R-31 is also mild, with no trip over 10 min late, yet it gets the same label as R-14.
- **Why we keep it LATE:** the rule was fixed before we saw the results. Moving the line for one route after
  seeing it is worse, and any line will have someone just over it.
- **Before this goes final:** someone checks T1-04058 in another record. If it was really 5 min late, R-31 is ON
  TIME.

The other two close calls are safer:

- **R-26 vs R-37 for #3** is a coin flip, but both are LATE, so only the ranking is at stake.
- **R-35's Wednesday** is unproven, but the call holds under both explanations. R-35 is ON TIME either way, and
  the apologies and the coupon review wait for the records.

## Every route

| Route | Verdict | Late % | On time % | Early % | Median delay | Days ≥30% late | Known / unknown | Apology >10 min (pending) | Note |
|---|---|---|---|---|---|---|---|---|---|
| R-14 | **LATE** | 72.0 | 28.0 | 0.0 | +8 | 7/7 | 118 / 1 | 28 | REC-114 view (not applied): 43.2%, still LATE |
| R-33 | **LATE** | 47.1 | 49.0 | 3.8 | +5 | 7/7 | 104 / 1 | 8 |  |
| R-26 | **LATE** | 42.7 | 52.4 | 4.9 | +4 | 5/7 | 103 / 2 | 4 |  |
| R-37 | **LATE** | 40.0 | 50.5 | 9.5 | +4 | 6/7 | 105 / 0 | 5 | near-tie for #3 |
| R-31 | **LATE** | 33.0 | 58.0 | 8.9 | +4 | 4/7 | 112 / 0 | 0 | mild: 0 trips >10 min |
| R-17 | ON TIME | 27.9 | 57.8 | 14.3 | +3 | 2/7 | 147 / 0 | 7 | watch: just under the line |
| R-35 | ON TIME | 24.2 | 52.3 | 23.5 | +2 | 1/7 | 132 / 1 | 2 (+19) | Wed 5 Aug incident: 19 apology + 16 coupon trips pending verification |
| R-34 | ON TIME | 22.6 | 62.1 | 15.3 | +3 | 2/7 | 124 / 2 | 1 |  |
| R-09 | ON TIME | 22.6 | 60.3 | 17.1 | +2 | 2/7 | 146 / 1 | 4 |  |
| R-27 | ON TIME | 22.4 | 62.9 | 14.7 | +2 | 0/7 | 143 / 4 | 5 | REC-114 view (not applied): 43.4%, would be LATE; 3 unknowns from stuck series-27 unit |
| R-07 | ON TIME | 21.8 | 66.0 | 12.2 | +3 | 1/7 | 147 / 0 | 3 |  |
| R-40 | ON TIME | 21.7 | 62.5 | 15.8 | +3 | 0/7 | 152 / 2 | 3 |  |
| R-15 | ON TIME | 21.0 | 63.9 | 15.1 | +3 | 1/7 | 119 / 0 | 4 |  |
| R-21 | ON TIME | 21.0 | 58.1 | 21.0 | +2 | 1/7 | 124 / 2 | 0 |  |
| R-18 | ON TIME | 20.8 | 60.4 | 18.8 | +2 | 0/7 | 154 / 0 | 3 |  |
| R-08 | ON TIME | 20.6 | 61.9 | 17.5 | +3 | 2/7 | 126 / 0 | 2 |  |
| R-03 | ON TIME | 20.4 | 55.3 | 24.3 | +2 | 1/7 | 103 / 2 | 0 |  |
| R-05 | ON TIME | 19.0 | 65.7 | 15.2 | +2 | 0/7 | 105 / 0 | 3 |  |
| R-19 | ON TIME | 18.4 | 68.8 | 12.8 | +3 | 1/7 | 125 / 1 | 2 |  |
| R-11 | ON TIME | 16.8 | 65.0 | 18.2 | +2 | 1/7 | 137 / 3 | 4 |  |
| R-20 | ON TIME | 16.6 | 65.5 | 17.9 | +2 | 0/7 | 145 / 2 | 5 |  |
| R-38 | ON TIME | 16.4 | 61.6 | 21.9 | +1 | 0/7 | 146 / 1 | 3 |  |
| R-39 | ON TIME | 16.2 | 65.6 | 18.2 | +2 | 0/7 | 154 / 0 | 3 |  |
| R-22 | ON TIME | 16.1 | 63.4 | 20.5 | +2 | 1/7 | 112 / 0 | 3 |  |
| R-32 | ON TIME | 15.8 | 57.1 | 27.1 | +1 | 0/7 | 133 / 0 | 1 |  |
| R-25 | ON TIME | 14.4 | 61.9 | 23.7 | +1 | 2/7 | 139 / 1 | 3 |  |
| R-02 | ON TIME | 14.3 | 60.0 | 25.7 | +2 | 0/7 | 105 / 0 | 0 |  |
| R-10 | ON TIME | 14.3 | 58.7 | 27.0 | +1 | 0/7 | 126 / 0 | 2 |  |
| R-12 | ON TIME | 13.4 | 64.3 | 22.3 | +2 | 0/7 | 112 / 0 | 2 |  |
| R-24 | ON TIME | 11.0 | 63.7 | 25.3 | +1 | 0/7 | 146 / 1 | 3 |  |
| R-28 | ON TIME | 9.9 | 62.3 | 27.8 | +1 | 0/7 | 151 / 3 | 1 |  |
| R-36 | ON TIME | 9.8 | 55.3 | 34.8 | +1 | 0/7 | 132 / 1 | 0 |  |
| R-04 | ON TIME | 9.7 | 56.2 | 34.0 | +0 | 0/7 | 144 / 3 | 0 |  |
| R-01 | ON TIME | 8.5 | 62.1 | 29.4 | +1 | 0/7 | 153 / 1 | 3 |  |
| R-30 | ON TIME | 7.5 | 51.7 | 40.8 | -1 | 0/7 | 147 / 0 | 1 |  |
| R-23 | ON TIME | 6.1 | 59.1 | 34.8 | +0 | 0/7 | 132 / 1 | 0 | T1-02864 offset +00:00 fixed |
| R-13 | ON TIME | 6.0 | 50.4 | 43.6 | -1 | 0/7 | 133 / 0 | 0 |  |
| R-06 | ON TIME | 5.1 | 44.4 | 50.4 | -2 | 0/7 | 117 / 2 | 0 |  |
| R-16 | ON TIME | 4.8 | 56.2 | 39.0 | +0 | 0/7 | 146 / 1 | 0 |  |
| R-29 | ON TIME | 4.0 | 50.3 | 45.7 | -1 | 0/7 | 151 / 3 | 0 |  |
