# Functional Description - Sewage Pumping Station Control

Document: PS-FD-01, Rev A. Program: `02_plc_program/PumpStation.st`. Setpoints: `01_design_calcs/Pump_Station_Design_Calcs.xlsx`, sheet *Calculations*, section E.

## 1. Purpose and scope

Automatic control of a two-pump sewage lift station. The PLC starts and stops the pumps from wet-well level, shares the duty between them, protects them, and raises alarms. Each pump is a 7.5 kW, 415 V submersible motor started direct-on-line (DOL).

Out of scope: inlet screening, discharge valves, remote telemetry / SCADA, generator changeover.

## 2. Equipment

| Item | Tag | Function |
|---|---|---|
| Pumps / starters | P1 (Q11, KM1), P2 (Q12, KM2) | MPCB + contactor, DOL |
| Level transmitter | LT01 | 0-5 m, 4-20 mA, main control signal |
| Float switches | LSLL, LSHH | Low-low (dry-run) and high-high, hard-wired back-up |
| Pressure transmitter | PT01 | Discharge pressure, 4-20 mA, warning only |
| Phase relay | K0 | Mains phase failure / sequence |
| Door controls | S0-S4, H1-H8 | E-stop, HAND-OFF-AUTO x2, acknowledge, reset, lamps, hooter, beacon |

## 3. Level setpoints (metres above wet-well floor)

| Level | Value | Action |
|---|---|---|
| Low-low | 0.30 | Dry-run lock-out, pumps blocked |
| Stop | 0.60 | Running pump(s) stop |
| Lag stop | 1.10 | Lag pump stops, lead continues to stop level |
| Lead start | 1.54 | Lead pump starts (after 3 s filter) |
| Lag start | 1.84 | Lag pump starts (3 s filter, then 5 s stagger) |
| High-high | 2.14 | Alarm, hooter, beacon |
| Inlet invert | 2.80 | Overflow risk (design limit, not a control level) |

## 4. Modes (per pump, 3-position selector)

- **OFF**: pump stopped, not available.
- **AUTO**: pump follows the sequencer in section 5.
- **HAND**: pump runs while the selector is in HAND, with no level or timer conditions. Protection still applies: MPCB, thermal / seal-leak, e-stop, phase failure and dry-run lock-out stop it.

## 5. Automatic sequence

1. **Lead start.** When level stays at or above 1.54 m for 3 s, the lead pump is called.
2. **Lag start.** If level reaches 1.84 m for 3 s, the lag pump is called 5 s later. Starts are staggered to limit inrush on the supply.
3. **Stop.** The lag pump stops at 1.10 m. The lead pump stops at 0.60 m.
4. **Alternation.** At the end of every pumping cycle the lead role swaps, so the pumps wear evenly.
5. **Availability.** A pump is available when it is in AUTO, its MPCB is on, it has no latched fault, and the interlocks are healthy. If the lead pump is unavailable the other pump becomes lead automatically. If only one pump is available, it handles every call.
6. **Anti-short-cycling.** Each pump has a 30 s minimum off time (this also staggers restart after a power failure) and a 15 s minimum run time.

## 6. Protection and interlocks

| Condition | Response | Reset |
|---|---|---|
| Emergency stop S0 | Coil circuits opened in hardware, PLC stops both pumps | Release S0 |
| Mains phase failure (K0) | Both pumps stop, alarm | Automatic when mains healthy |
| Dry run: LSLL open **or** level below 0.30 m | Both pumps blocked, lock-out latched, alarm. A broken float cable also reads as dry-run (fails safe) | S4 after level has recovered |
| MPCB tripped or switched off | That pump stops, fault lamp | Reset the MPCB |
| Thermal / seal-leak input lost for 2 s | That pump stops, latched fault | Cause cleared, then S4 |
| Contactor feedback missing 3 s after start | That pump stops, latched fault | S4 |
| Contactor feedback still on 3 s after stop (welded / stuck) | Latched fault, alarm | S4 |

## 7. Alarms

| Alarm | Lamp / device | Behaviour |
|---|---|---|
| High-high level (level at or above 2.14 m, or LSHH float, for 2 s) | H5, beacon H8, hooter H7 | Beacon on while active. Lamp flashes until acknowledged, then steady |
| Dry-run lock-out | H6, hooter | As above, latched until reset |
| Pump 1 / Pump 2 fault | H2 / H4, hooter | As above |
| Level transmitter fault (below 3.6 mA or above 21 mA) | Hooter | Automatic clear when signal returns |
| Mains failure, e-stop | Hooter | Automatic clear when healthy |
| Low discharge pressure (below 0.5 bar for 20 s while a pump runs) | Hooter | Warning only, pump keeps running |

S3 *acknowledge* silences the hooter and turns flashing lamps steady. A new alarm sounds the hooter again.

## 8. Failure of the level transmitter

If LT01 is out of range, the PLC raises an alarm and switches to the float back-up: when LSHH closes, the lead pump runs for a fixed 4 minutes (both pumps if LSHH is still closed). LSLL remains the hard stop. This keeps the station pumping with reduced control until LT01 is repaired.

## 9. Counters

The PLC keeps run seconds and start counts for each pump (retained variables), for maintenance planning and later analysis.

## 10. Assumptions and limits

- Pump data, cable data and levels are assumed values for a design exercise, not a real site.
- The program has not been run on PLC hardware. Syntax was checked with a parser and the logic was exercised in a Python model (see `Test_Results.md`).
- Timer values (30 s off, 15 s run, 5 s stagger) are typical starting points to be tuned at commissioning against the actual pump datasheet.
