# Sewage-Pumping-Station-Automation

A complete small-project package for a two-pump sewage lift station: design calculations, PLC program, electrical drawings and documents. It is a **design exercise with assumed data**. It has not been built, commissioned or tested on a real site.

The aim is to show the whole chain that a control-panel job needs: sizing the equipment, writing the control logic, drawing the panel, and documenting how it works.

## What is in 

| Folder | Contents |
|---|---|
| `01_design_calcs/` | Excel workbook with live formulas: pump and motor sizing, starter and cable sizing, wet-well volume, level setpoints, I/O list, cable schedule, bill of materials, cause-and-effect matrix, drawing index |
| `02_plc_program/` | `PumpStation.st`: IEC 61131-3 Structured Text (duty / alternate pumps, interlocks, alarms, counters) |
| `03_drawings/` | Six A3 drawings as DXF (open in AutoCAD / AutoCAD Electrical), a combined PDF and PNG previews |
| `04_documents/` | Functional description, test results, 7-day simulated data set |
| `scripts/` | Python that generates and cross-checks everything (`build_all.sh`) |

## Design basis (assumed)

| Item | Value |
|---|---|
| Pumps | 2 submersible sewage pumps, duty / alternate, 25 L/s each at 15 m head |
| Motor | 7.5 kW, 415 V, 13.9 A full load, DOL start |
| Protection | MPCB 16 A range set to 13.9 A, contactor AC-3 18 A, main MCCB 40 A |
| Cables | Pump feeder 4C x 4 mm2 Cu XLPE, incomer 4C x 10 mm2 |
| Control | 230 V AC contactor coils, 24 V DC PLC, I/O: 16 DI, 10 DO (relay), 2 AI (4-20 mA) |
| Wet well | 2 m x 2 m, 3.75 m3 operating volume (10 min minimum cycle) |
| Levels (m) | Low-low 0.30, stop 0.60, lead start 1.54, lag start 1.84, high-high 2.14 |

Every number above comes from the workbook (sheet *Calculations*). Yellow cells are assumptions: change one and the sizing, BOM, cable schedule and (after re-running the scripts) the drawings follow.

## Drawings

| No. | Title |
|---|---|
| PS-E-00 | Index, general notes, symbol legend |
| PS-E-01 | Power circuit: incomer, two MPCB + contactor starters, phase relay, control tap |
| PS-E-02 | Control circuit: 230 V AC ladder (hard-wired e-stop, contactor coils) and 24 V DC distribution |
| PS-E-03 | PLC digital inputs (16 points, terminals X2) |
| PS-E-04 | PLC relay outputs (X3) and 4-20 mA analog loops (X4) |
| PS-E-05 | Panel general arrangement: door layout and back plate |

![Power circuit](03_drawings/png/PS-E-01_Power.png)

## How the control works (short version)

- Level from a 4-20 mA transmitter starts the lead pump at 1.54 m and the lag pump at 1.84 m (5 s stagger). Both stop on the way down (lag at 1.10 m, lead at 0.60 m).
- The lead role swaps every cycle so the pumps wear evenly. If one pump is unavailable the other takes over.
- Two float switches are a hard-wired back-up: low-low (dry-run lock-out, latched until reset) and high-high (alarm, and a timed pump-down if the transmitter fails).
- Emergency stop is wired directly into the contactor coil circuits, independent of the PLC.
- Alarms have acknowledge and reset buttons, a hooter and a beacon.

Full details: `04_documents/Functional_Description.md`.

## Checks that were run

- **Workbook**: recalculated in LibreOffice, no formula errors.
- **PLC code**: parsed with the `blark` Structured Text parser (syntax only). Not compiled or run on a PLC runtime.
- **Logic model**: `scripts/simulate.py` re-implements the control logic in Python with a simple wet-well model and runs scripted scenarios (alternation, storm, one pump out of service, pump fault, dry-run, transmitter failure, e-stop). All pass. See `04_documents/Test_Results.md`.
- **Consistency**: `scripts/check_st_vs_io.py` confirms that the I/O addresses in the PLC code match the I/O list and that the level setpoints match the workbook.
- **Drawings**: all DXF files pass the `ezdxf` audit with zero errors and render to PDF.

## Simulated data

`04_documents/simulated_week.csv` holds one minute samples for 7 days from the logic model. **It is synthetic**, not measured. It includes a storm on day 4 and a pump-2 thermal trip on day 6.

| | Pump 1 | Pump 2 |
|---|---|---|
| Run hours | 28.5 | 28.5 |
| Starts | 392 | 392 |
| Energy (kWh) | 198.5 | 198.4 |

## How to use it

1. Open the `.dxf` files in AutoCAD / AutoCAD Electrical, or read `03_drawings/PS-E_Drawing_Set.pdf`.
2. Open the workbook in Excel or LibreOffice. Change yellow cells to see the sizing update.
3. To try the program, create a project in OpenPLC Editor or CODESYS, paste the `FB_PumpControl` and `PumpStation` blocks from `PumpStation.st`, and map the addresses. The `CONFIGURATION` block at the end is for tools that do not generate their own. Adjust `RAW_4MA` / `RAW_20MA` to your analog module.
4. To rebuild everything: `pip install -r scripts/requirements.txt`, then `scripts/build_all.sh` (needs LibreOffice for the formula recalculation).

## Limits

- All pump, motor, cable and level data are assumptions. Cable current ratings in `Ref_Tables` are indicative and must be checked against a manufacturer catalogue and the relevant standard before real use.
- Equipment sizes in the panel GA are generic.
- The PLC program has not run on real hardware. Timer values are starting points to tune at commissioning.
- Not covered: short-circuit and earth-fault studies, SCADA / telemetry, generator changeover, screening and valves.
