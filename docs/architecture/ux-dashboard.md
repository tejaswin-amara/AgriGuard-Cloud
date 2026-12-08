# Dashboard UX specification (Field Monitor, route `/cloud`)

Implemented in `frontend/src/cloud/`. Audience: a farmer or farm manager who glances at the page between tasks, often on a phone.

## Layout

```
+--------------------------------------------------------------------------+
| Field monitor  [SIMULATED]   [ North field (rice) v ]   [1h][24h][7d]    |
+--------------------------------------------------------------------------+
| LATEST READINGS                                                          |
| +--------------------+  +--------------------+  +--------------------+   |
| | d001   [ONLINE]    |  | d002   [ONLINE]    |  | d003   [OFFLINE]   |   |
| | Field A1           |  | Field A2           |  | Field B1           |   |
| | Soil   Temp  Hum   |  | Soil   Temp  Hum   |  | No readings yet    |   |
| | 31.2%  29.5  58%   |  | 27.0%  31.1  54%   |  |                    |   |
| | [SIMULATED] 12 s   |  | [SIMULATED] 9 s    |  | [SIMULATED] never  |   |
| +--------------------+  +--------------------+  +--------------------+   |
| TRENDS                                                                   |
| [ Soil moisture % ]   [ Temperature C ]   [ Humidity % ]                 |
| OPEN ALERTS                                                              |
| HEAT STRESS . d002   Temperature 41.2 C above 38 C       [Acknowledge]   |
+--------------------------------------------------------------------------+
```

## Behaviour

| Element | Rule |
| :-- | :-- |
| SIMULATED badge | Shown in the header and on every tile; tooltip says the values are not field observations (project rule) |
| Farm selector | Defaults to the first farm; changing it refreshes everything |
| Range buttons | 1h uses 1-minute buckets, 24h uses 5-minute, 7d uses 1-hour; `aria-pressed` marks the active one |
| Polling | Latest and alerts every 10 s, trends every 30 s (TanStack Query); no manual refresh needed |
| Status chip | online (emerald), offline (rose), unknown (grey); offline means no reading for three times the device interval |
| Freshness | "12 s ago" from `last_seen`; "never seen" when absent |
| Alerts | Critical in rose, warning in amber; acknowledging removes the alert from the open list |
| Empty states | No farms: explains how to register one and start the simulator. No readings: "No readings yet" on the tile. No alerts: "No open alerts." |
| Errors | The API's error message appears in a `role="alert"` region; the rest of the page keeps working |
| Loading | A plain "Loading…" text per section, no layout jump |

## Accessibility and responsiveness

- Colour is never the only signal: statuses and severities carry text labels.
- Buttons are real `<button>` elements with visible labels; the farm selector has an `aria-label`.
- Grids collapse to one column on narrow screens (`md` and `lg` breakpoints).
- Targets for the next iteration: a keyboard-only pass, contrast check of the emerald and amber chips, and a table alternative for the charts.

## Not built (listed so nobody assumes otherwise)

Login, per-user farms, map view, push notifications, unit toggle (°F), and a farm registration form (registration uses the admin API).
