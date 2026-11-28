"""Builds 01_design_calcs/Pump_Station_Design_Calcs.xlsx (live formulas)."""
import os, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))
from io_data import DI, DO, AI

OUT = os.path.join(os.path.dirname(__file__), "..", "01_design_calcs", "Pump_Station_Design_Calcs.xlsx")

wb = Workbook()
HDR = PatternFill("solid", fgColor="1F3864")
SEC = PatternFill("solid", fgColor="D9E2F3")
INP = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)


def hdr(ws, row, labels, widths=None):
    for i, t in enumerate(labels, 1):
        c = ws.cell(row=row, column=i, value=t)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BOX
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w


def body(ws, r0, rows, wrap_cols=()):
    for r, row in enumerate(rows, r0):
        for c, v in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BOX
            cell.alignment = Alignment(vertical="top", wrap_text=True)


# ------------------------------------------------------------------ Ref_Tables
ref = wb.active
ref.title = "Ref_Tables"
ref["A1"] = "Reference tables used by the calculation sheet"
ref["A1"].font = Font(bold=True, size=12)
ref["A2"] = ("Standard ratings are common catalogue steps. Cable current ratings / resistances are INDICATIVE "
             "values for Cu XLPE armoured 4-core cable - verify against the selected manufacturer's catalogue "
             "and IS 7098 / IEC 60364-5-52 before any real use.")
ref["A2"].alignment = Alignment(wrap_text=True)
ref.merge_cells("A2:H2")
ref.row_dimensions[2].height = 45

hdr(ref, 4, ["Std motor kW", "MPCB max setting (A)", "Contactor AC-3 (A)", "MCCB frame (A)", "SMPS 24 V (A)"],
    [14, 20, 18, 16, 14])
std_motor = [0.75, 1.1, 1.5, 2.2, 3, 3.7, 5.5, 7.5, 9.3, 11, 15, 18.5, 22, 30, 37]
std_mpcb = [1, 1.6, 2.5, 4, 6.3, 10, 16, 25, 32, 40]
std_cont = [9, 12, 18, 25, 32, 40, 50, 65, 80]
std_mccb = [16, 20, 25, 32, 40, 50, 63, 80, 100]
std_smps = [1.3, 2.5, 5, 10, 20]
for i in range(15):
    for col, lst in enumerate([std_motor, std_mpcb, std_cont, std_mccb, std_smps], 1):
        if i < len(lst):
            c = ref.cell(row=5 + i, column=col, value=lst[i])
            c.border = BOX

ref["G4"], ref["H4"], ref["I4"], ref["J4"], ref["K4"] = "Cable mm2", "Iz indicative (A)", "R at 90C (ohm/km)", "X (ohm/km)", ""
for c in ("G4", "H4", "I4", "J4"):
    ref[c].font = Font(bold=True, color="FFFFFF"); ref[c].fill = HDR; ref[c].border = BOX
cab = [(2.5, 26, 9.45, 0.100), (4, 35, 5.88, 0.095), (6, 44, 3.93, 0.090), (10, 60, 2.34, 0.085),
       (16, 80, 1.47, 0.082), (25, 105, 0.93, 0.080), (35, 130, 0.67, 0.078)]
for i, row in enumerate(cab):
    for j, v in enumerate(row):
        c = ref.cell(row=5 + i, column=7 + j, value=v); c.border = BOX
for col in "GHIJ":
    ref.column_dimensions[col].width = 18

# ------------------------------------------------------------------ Calc sheet
ws = wb.create_sheet("Calculations", 0)
ws.sheet_view.showGridLines = False
hdr(ws, 1, ["Ref", "Parameter", "Value", "Unit", "Basis / remarks"], [7, 52, 16, 10, 78])
ws["A2"] = ("Yellow cells = ASSUMED design inputs (change them and everything recalculates). "
            "White cells = formulas. All inputs are assumptions for a portfolio design exercise, not site data.")
ws["A2"].alignment = Alignment(wrap_text=True)
ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 32

K = {}          # key -> cell address on Calculations
row = [3]


def sec(title):
    r = row[0]
    for c in range(1, 6):
        ws.cell(row=r, column=c).fill = SEC
    ws.cell(row=r, column=1, value=title).font = Font(bold=True)
    row[0] += 1


def add(key, label, val, unit="", note="", inp=False, fmt=None):
    r = row[0]
    n = len([k for k in K]) + 1
    ws.cell(row=r, column=1, value=f"{n}")
    ws.cell(row=r, column=2, value=label)
    c = ws.cell(row=r, column=3, value=val)
    ws.cell(row=r, column=4, value=unit)
    ws.cell(row=r, column=5, value=note)
    for col in range(1, 6):
        ws.cell(row=r, column=col).border = BOX
        ws.cell(row=r, column=col).alignment = Alignment(vertical="top", wrap_text=True)
    if inp:
        c.fill = INP; c.font = Font(color="0000FF")
    if fmt:
        c.number_format = fmt
    K[key] = f"$C${r}"
    row[0] += 1


def f(s):  # replace {key} with cell address
    for k, v in K.items():
        s = s.replace("{" + k + "}", v)
    return s


sec("A. HYDRAULIC DUTY AND PUMP MOTOR SELECTION")
add("Q", "Design flow per pump", 25, "L/s", "Assumed duty point (1 working + 1 alternate pump)", True)
add("H", "Total dynamic head", 15, "m", "Assumed: static lift + friction losses", True)
add("eta_p", "Pump hydraulic efficiency", 0.60, "-", "Assumed for a non-clog sewage pump; verify with pump curve", True)
add("rho", "Liquid density", 1000, "kg/m3", "Raw sewage ~ water", True)
add("g", "Gravity", 9.81, "m/s2", "", True)
add("P_hyd", "Hydraulic power", f("={rho}*{g}*({Q}/1000)*{H}/1000"), "kW", "P = rho x g x Q x H", fmt="0.00")
add("P_shaft", "Pump shaft power", f("={P_hyd}/{eta_p}"), "kW", "Hydraulic power / pump efficiency", fmt="0.00")
add("sf", "Motor margin factor", 1.15, "-", "Common selection margin over shaft power", True)
add("P_req", "Required motor rating", f("={P_shaft}*{sf}"), "kW", "", fmt="0.00")
add("P_mot", "Selected standard motor rating", f("=_xlfn.MINIFS(Ref_Tables!$A$5:$A$19,Ref_Tables!$A$5:$A$19,\">=\"&{P_req})"),
    "kW", "Next standard rating at or above the requirement", fmt="0.0")

sec("B. ELECTRICAL FEEDER DESIGN (EACH PUMP - DOL STARTER)")
add("V", "Supply voltage (line-line)", 415, "V", "3 phase, 4 wire, 50 Hz", True)
add("eta_m", "Motor efficiency at full load", 0.88, "-", "Assumed; use motor datasheet value", True)
add("pf", "Motor power factor at full load", 0.85, "-", "Assumed; use motor datasheet value", True)
add("FLC", "Motor full-load current", f("={P_mot}*1000/(SQRT(3)*{V}*{eta_m}*{pf})"), "A",
    "I = P / (sqrt3 x V x eff x pf)", fmt="0.00")
add("ks", "Starting current multiple (DOL)", 6, "x FLC", "Typical DOL value; verify with datasheet", True)
add("Ist", "Starting current", f("={FLC}*{ks}"), "A", "", fmt="0.0")
add("I_mpcb", "MPCB range (max setting) selected", f("=_xlfn.MINIFS(Ref_Tables!$B$5:$B$19,Ref_Tables!$B$5:$B$19,\">=\"&{FLC})"),
    "A", "Smallest standard range whose upper limit covers FLC; thermal release set at FLC", fmt="0.0")
add("mag", "MPCB magnetic trip (13 x range, typical)", f("=13*{I_mpcb}"), "A", "Typical catalogue value - confirm for selected make", fmt="0")
add("chk_mag", "Check: magnetic trip above 1.2 x starting current", f("=IF({mag}>1.2*{Ist},\"OK\",\"CHECK\")"), "-", "Avoids nuisance trip on DOL start")
add("Isc", "Prospective fault level at panel (assumed)", 10, "kA", "Assumed - obtain from DISCOM / transformer data on a real job", True)
add("Icu", "MPCB breaking capacity at 415 V (typical)", 50, "kA", "Typical catalogue figure - confirm for selected make", True)
add("chk_icu", "Check: breaking capacity above fault level", f("=IF({Icu}>={Isc},\"OK\",\"CHECK\")"), "-", "")
add("I_kct", "Contactor AC-3 rating selected", f("=_xlfn.MINIFS(Ref_Tables!$C$5:$C$19,Ref_Tables!$C$5:$C$19,\">=\"&{FLC})"),
    "A", "Smallest standard AC-3 rating at or above FLC (415 V, AC-3 duty)", fmt="0")

sec("C. MAIN INCOMER AND CONTROL SUPPLY")
add("npump", "Number of pumps that can run together", 2, "nos", "Lead + lag", True)
add("Ictl", "Control load on 230 V (SMPS, panel light, socket)", 2, "A", "Assumed", True)
add("Itot", "Maximum demand", f("={npump}*{FLC}+0.25*{FLC}+{Ictl}"), "A", "Sum of FLCs + 25 % of largest motor + control load", fmt="0.0")
add("I_mccb", "Main incomer MCCB selected (4P)", f("=_xlfn.MINIFS(Ref_Tables!$D$5:$D$19,Ref_Tables!$D$5:$D$19,\">=\"&{Itot})"), "A",
    "Next standard frame at or above maximum demand", fmt="0")
add("I_plc", "PLC + I/O supply current", 0.8, "A at 24 V", "Assumed", True)
add("I_di", "16 DI inputs x 7 mA", "=16*0.007", "A at 24 V", "")
add("I_ai", "2 analog loops x 20 mA", "=2*0.02", "A at 24 V", "")
add("I_lamp", "6 lamps x 30 mA", "=6*0.03", "A at 24 V", "")
add("I_hb", "Hooter + beacon", 0.2, "A at 24 V", "Assumed", True)
add("spare", "Spare capacity factor", 2.0, "x", "Allows for future I/O and ageing", True)
add("I_dc", "24 V DC demand incl. spare", f("=({I_plc}+{I_di}+{I_ai}+{I_lamp}+{I_hb})*{spare}"), "A", "", fmt="0.00")
add("I_smps", "SMPS rating selected", f("=_xlfn.MINIFS(Ref_Tables!$E$5:$E$19,Ref_Tables!$E$5:$E$19,\">=\"&{I_dc})"), "A", "24 V DC output", fmt="0.0")

sec("D. CABLE SIZING - PUMP FEEDER (WORST-CASE ROUTE)")
add("L", "Longest pump cable route", 45, "m", "Assumed panel-to-pump length", True)
add("der", "Derating factor", 0.80, "-", "Assumed combined ambient / grouping derating", True)
add("vdmax", "Allowed running voltage drop", 3, "%", "Common design limit for motor feeders", True)
add("vdst", "Allowed starting voltage drop", 10, "%", "Common design limit at motor terminals during start", True)
add("pfst", "Power factor during start", 0.30, "-", "Typical", True)
add("Idesign", "Cable design current (1.25 x FLC)", f("=1.25*{FLC}"), "A", "Conservative motor-circuit practice", fmt="0.0")

r0 = row[0]
for c, t in enumerate(["Cable mm2", "Iz derated (A)", "Run Vd (%)", "Start Vd (%)", "Passes?"], 2):
    cell = ws.cell(row=r0, column=c, value=t)
    cell.font = Font(bold=True, color="FFFFFF"); cell.fill = HDR; cell.border = BOX
    cell.alignment = Alignment(horizontal="center", wrap_text=True)
for i in range(len(cab)):
    r = r0 + 1 + i
    rr = 5 + i
    ws.cell(row=r, column=2, value=f"=Ref_Tables!G{rr}")
    ws.cell(row=r, column=3, value=f(f"=Ref_Tables!H{rr}*{{der}}")).number_format = "0.0"
    ws.cell(row=r, column=4, value=f(f"=SQRT(3)*{{FLC}}*{{L}}/1000*(Ref_Tables!I{rr}*{{pf}}+Ref_Tables!J{rr}*SQRT(1-{{pf}}^2))/{{V}}*100")).number_format = "0.00"
    ws.cell(row=r, column=5, value=f(f"=SQRT(3)*{{Ist}}*{{L}}/1000*(Ref_Tables!I{rr}*{{pfst}}+Ref_Tables!J{rr}*SQRT(1-{{pfst}}^2))/{{V}}*100")).number_format = "0.00"
    ws.cell(row=r, column=6, value=f(f"=IF(AND(C{r}>={{Idesign}},D{r}<={{vdmax}},E{r}<={{vdst}}),1,0)"))
    for c in range(2, 7):
        ws.cell(row=r, column=c).border = BOX
rN = r0 + len(cab)
row[0] = rN + 1
add("S_min", "Minimum practical power cable size", 4, "mm2", "Mechanical / practice minimum for a motor power cable (assumed)", True)
add("S_calc", "Smallest size passing the electrical checks",
    f"=_xlfn.MINIFS(B{r0+1}:B{rN},F{r0+1}:F{rN},1)", "mm2", "Smallest size that passes current, running Vd and starting Vd", fmt="0.0")
add("S_pump", "Selected pump cable size (4C Cu XLPE armoured)", f("=MAX({S_min},{S_calc})"), "mm2", "Larger of the calculated and the minimum practical size", fmt="0.0")
add("Linc", "Incomer cable route length", 25, "m", "Assumed", True)
add("S_inc", "Selected incomer cable size",
    f(f"=_xlfn.MINIFS(B{r0+1}:B{rN},C{r0+1}:C{rN},\">=\"&{{I_mccb}})"), "mm2",
    "Smallest size whose derated capacity covers the MCCB rating (voltage drop to be checked once real route is known)", fmt="0.0")

sec("E. WET WELL AND LEVEL SETPOINTS (above wet well floor)")
add("Tmin", "Minimum pump cycle time", 10, "min", "Equals 6 starts/hour per pump; confirm with pump datasheet", True)
add("Vop", "Required operating volume between start and stop", f("={Q}/1000*{Tmin}*60/4"), "m3",
    "V = Q x Tmin / 4 (worst case when inflow = Q/2)", fmt="0.00")
add("A", "Wet well plan area (2.0 m x 2.0 m)", 4.0, "m2", "Assumed", True)
add("band", "Level band between stop and lead start", f("={Vop}/{A}"), "m", "", fmt="0.000")
add("L_LL", "Low-low (dry-run) level", 0.30, "m", "Assumed minimum pump submergence", True)
add("L_stop", "Pump stop level", 0.60, "m", "Assumed; above dry-run level", True)
add("L_lead", "Lead pump start level", f("=ROUND({L_stop}+{band},2)"), "m", "Stop level + operating band", fmt="0.00")
add("L_lag", "Lag pump start level", f("=ROUND({L_lead}+0.3,2)"), "m", "0.30 m above lead start", fmt="0.00")
add("L_lagstop", "Lag pump stop level", f("=ROUND({L_stop}+0.5,2)"), "m", "Lag drops out when lead alone can cope", fmt="0.00")
add("L_HH", "High-high alarm level", f("=ROUND({L_lag}+0.3,2)"), "m", "0.30 m above lag start", fmt="0.00")
add("L_inv", "Inlet pipe invert level (overflow risk)", 2.80, "m", "Assumed", True)
add("chk_hh", "Check: HH alarm at least 0.3 m below invert", f("=IF({L_inv}-{L_HH}>=0.3,\"OK\",\"CHECK\")"), "-", "")
add("Rng", "Level transmitter range", 5.0, "m", "0-5 m, 4-20 mA", True)
for key, lab in [("L_LL", "Low-low"), ("L_stop", "Stop"), ("L_lead", "Lead start"), ("L_lag", "Lag start"), ("L_HH", "High-high")]:
    add("mA_" + key, f"{lab} level as transmitter current", f("=4+16*{" + key + "}/{Rng}"), "mA", "4 + 16 x level / range", fmt="0.00")

ws.freeze_panes = "A3"

# ------------------------------------------------------------------ I/O list
io = wb.create_sheet("IO_List")
hdr(io, 1, ["Sl", "Tag", "PLC variable", "IEC address", "Type", "Description", "Field device / signal", "Normal state", "Terminal", "Cable / DWG"],
    [5, 9, 15, 11, 7, 38, 44, 20, 10, 11])
rows = []
for sl, tag, var, addr, desc, dev, st, term, cab_ in DI:
    rows.append([sl, tag, var, addr, "DI 24V", desc, dev, st, term, cab_])
for sl, tag, var, addr, desc, dev, st, term, cab_ in DO:
    rows.append([16 + sl, tag, var, addr, "DO", desc, dev, st, term, cab_])
for sl, tag, var, addr, desc, dev, st, term, cab_ in AI:
    rows.append([26 + sl, tag, var, addr, "AI 4-20mA", desc, dev, st, term, cab_])
body(io, 2, rows)
io.freeze_panes = "A2"
n = len(rows) + 3
io.cell(row=n, column=2, value="Totals").font = Font(bold=True)
io.cell(row=n, column=6, value=f"{len(DI)} DI, {len(DO)} DO (relay), {len(AI)} AI. Add ~20 % spare when selecting the PLC hardware.")

# ------------------------------------------------------------------ Cable schedule
cs = wb.create_sheet("Cable_Schedule")
hdr(cs, 1, ["Cable", "From", "To", "Cable type", "Size", "Route length (m)", "Length + 10 % (m)", "Purpose", "Note"],
    [8, 22, 22, 36, 14, 12, 12, 34, 38])
cabs = [
    ("C01", "LT supply point", "Panel Q0 (MCCB)", "Cu XLPE armoured 4C", f"=\"4C x \"&TEXT(Calculations!{K['S_inc']},\"0.#\")&\" mm2\"", f"=Calculations!{K['Linc']}", "Incomer", "Size from MCCB rating (Calculations D)"),
    ("C02", "Panel X1 (Q11/KM1)", "Pump-1 motor", "Cu XLPE armoured 4C", f"=\"4C x \"&TEXT(Calculations!{K['S_pump']},\"0.#\")&\" mm2\"", f"=Calculations!{K['L']}", "Pump-1 power", "Worst-case length used for sizing"),
    ("C03", "Panel X1 (Q12/KM2)", "Pump-2 motor", "Cu XLPE armoured 4C", f"=\"4C x \"&TEXT(Calculations!{K['S_pump']},\"0.#\")&\" mm2\"", f"=Calculations!{K['L']}", "Pump-2 power", "Same size as pump-1 for interchangeability"),
    ("C04", "Pump-1 motor", "Panel X2:10", "Cu PVC screened 2C", "2C x 1.5 mm2", 45, "Pump-1 thermal / seal-leak", "Usually part of the pump's own cable"),
    ("C05", "Pump-2 motor", "Panel X2:11", "Cu PVC screened 2C", "2C x 1.5 mm2", 45, "Pump-2 thermal / seal-leak", "Usually part of the pump's own cable"),
    ("C06", "LT01 in wet well", "Panel X4:1/2", "Cu PVC instrument cable, screened pair", "1P x 1.5 mm2", 30, "Level 4-20 mA", "Screen earthed at panel end only"),
    ("C07", "LSLL float", "Panel X2:12", "Cu PVC 2C", "2C x 1.5 mm2", 30, "Low-low float", "Via junction box JB-1"),
    ("C08", "LSHH float", "Panel X2:13", "Cu PVC 2C", "2C x 1.5 mm2", 30, "High-high float", "Via junction box JB-1"),
    ("C09", "PT01 on discharge header", "Panel X4:3/4", "Cu PVC instrument cable, screened pair", "1P x 1.5 mm2", 15, "Pressure 4-20 mA", "Screen earthed at panel end only"),
    ("C10", "Panel X3:9/10", "Hooter + beacon", "Cu PVC 4C", "4C x 1.5 mm2", 15, "Alarm devices", "Outdoor mounted"),
]
r = 2
for c in cabs:
    cs.cell(row=r, column=1, value=c[0]); cs.cell(row=r, column=2, value=c[1]); cs.cell(row=r, column=3, value=c[2])
    cs.cell(row=r, column=4, value=c[3]); cs.cell(row=r, column=5, value=c[4]); cs.cell(row=r, column=6, value=c[5])
    cs.cell(row=r, column=7, value=f"=ROUNDUP(F{r}*1.1,0)")
    cs.cell(row=r, column=8, value=c[6]); cs.cell(row=r, column=9, value=c[7])
    for col in range(1, 10):
        cs.cell(row=r, column=col).border = BOX
        cs.cell(row=r, column=col).alignment = Alignment(vertical="top", wrap_text=True)
    r += 1
cs.cell(row=r + 1, column=1, value="Route lengths are assumed; replace with site-survey values. Cable sizes in C01-C03 come from the Calculations sheet.")

# ------------------------------------------------------------------ BOM
bm = wb.create_sheet("BOM")
hdr(bm, 1, ["Item", "Tag", "Description", "Qty", "Remark"], [6, 12, 80, 6, 40])
C = lambda k: f"Calculations!{K[k]}"
bom = [
    ("Q0", f"=\"MCCB, 4P, \"&{C('I_mccb')}&\" A, \"&{C('Isc')}&\" kA min. breaking capacity at 415 V\"", 1, "Incomer"),
    ("Q11, Q12", f"=\"Motor protection circuit breaker (MPCB), 3P, range up to \"&{C('I_mpcb')}&\" A, set to \"&TEXT({C('FLC')},\"0.0\")&\" A, with auxiliary contact\"", 2, "Thermal + magnetic"),
    ("KM1, KM2", f"=\"Contactor, 3P, AC-3 \"&{C('I_kct')}&\" A, 230 V AC coil, 1NO aux. contact\"", 2, "DOL starters"),
    ("F1", "MCB, 2P, 6 A, C-curve", 1, "230 V control supply"),
    ("F2", "MCB, 1P, 4 A, C-curve", 1, "Maintenance socket + panel light"),
    ("T1", f"=\"SMPS, 230 V AC / 24 V DC, \"&{C('I_smps')}&\" A\"", 1, "PLC and field supply"),
    ("F3-F5", "DC MCB / fuse, 2 A, 24 V DC", 3, "DI loop, analog loops, outputs"),
    ("F6", "MCB, 3P, 2 A, C-curve", 1, "Supply to phase failure relay K0"),
    ("S5", "Door limit switch, NO (panel light)", 1, ""),
    ("E1, XS1", "Panel LED light 230 V AC; 5/15 A maintenance socket", 2, ""),
    ("K0", "Phase failure / phase sequence relay, 3P+N", 1, "Contact to DI %IX1.5"),
    ("PLC", f"Compact PLC, {len(DI)} DI (24 V DC), {len(DO)}+ relay DO, 2 AI (4-20 mA), IEC 61131-3 programmable", 1, "Add ~20 % spare I/O"),
    ("S0", "Emergency stop push button, 40 mm, twist release, NC", 1, "Hard-wired in coil circuits"),
    ("S1, S2", "Selector switch HAND-OFF-AUTO, 3-position, 22 mm", 2, ""),
    ("S3, S4", "Push button, 22 mm, NO (acknowledge, reset)", 2, ""),
    ("H1, H3", "LED pilot lamp 24 V DC, green, 22 mm", 2, "Pump run"),
    ("H2, H4", "LED pilot lamp 24 V DC, red, 22 mm", 2, "Pump fault"),
    ("H5, H6", "LED pilot lamp 24 V DC, amber, 22 mm", 2, "High-high, dry-run"),
    ("H7", "Hooter 24 V DC", 1, ""),
    ("H8", "Beacon 24 V DC, red, outdoor", 1, ""),
    ("LT01", "Submersible level transmitter, 0-5 m, 4-20 mA, 2-wire", 1, ""),
    ("PT01", "Pressure transmitter, 0-6 bar, 4-20 mA, 2-wire", 1, ""),
    ("LSLL, LSHH", "Float switch with cable, for sewage duty", 2, "Hard-wired back-up to LT01"),
    ("X1-X4", "DIN-rail terminal blocks (power, control, outputs, analog) incl. earth terminals", 1, "Quantity per terminal list"),
    ("ENCL", "Sheet-steel enclosure 600 W x 800 H x 250 D mm, IP55, with mounting plate and gland plate", 1, "See DWG-05"),
]
for i, (tag, desc, q, rem) in enumerate(bom, 1):
    for c, v in enumerate([i, tag, desc, q, rem], 1):
        cell = bm.cell(row=i + 1, column=c, value=v)
        cell.border = BOX; cell.alignment = Alignment(vertical="top", wrap_text=True)
bm.cell(row=len(bom) + 3, column=1, value="Make / model left open on purpose: select from an approved vendor list on a real project.")

# ------------------------------------------------------------------ Cause & effect
ce = wb.create_sheet("Cause_Effect")
effects = ["Lead pump start", "Lag pump start", "Stop pump(s)", "Block pump start", "Hooter", "Beacon", "Lamp"]
hdr(ce, 1, ["Cause (input / condition)"] + effects + ["Reset"], [46, 11, 11, 11, 11, 10, 10, 22, 22])
cm = [
    ("Level >= lead start (LT01), 3 s", "X", "", "", "", "", "", "", "-"),
    ("Level >= lag start (LT01), 3 s", "", "X (+5 s)", "", "", "", "", "", "-"),
    ("Level <= stop level", "", "", "X (lead)", "", "", "", "", "-"),
    ("Level <= lag stop level", "", "", "X (lag)", "", "", "", "", "-"),
    ("Level >= HH or LSHH float, 2 s", "", "(Lag as normal)", "", "", "X", "X", "H5 flash/steady", "Auto when level falls"),
    ("Level < LL or LSLL float open (dry-run)", "", "", "X (both)", "X (latched)", "X", "", "H6", "S4 reset after level recovers"),
    ("Emergency stop S0 pressed", "", "", "X (hard-wired)", "X", "X", "", "-", "Release S0"),
    ("Mains phase failure (K0)", "", "", "X", "X", "X", "", "-", "Auto when mains healthy"),
    ("Pump MPCB tripped / off", "", "", "X (that pump)", "X (that pump)", "X", "", "H2 / H4", "Reset MPCB"),
    ("Pump thermal / seal-leak, 2 s", "", "", "X (that pump)", "X (latched)", "X", "", "H2 / H4", "S4 reset"),
    ("Contactor feedback missing 3 s after start", "", "", "X (that pump)", "X (latched)", "X", "", "H2 / H4", "S4 reset"),
    ("Contactor feedback stuck on 3 s after stop", "", "", "", "X (latched)", "X", "", "H2 / H4", "S4 reset"),
    ("LT01 out of range (< 3.6 mA or > 21 mA)", "Float fallback", "Float fallback", "", "", "X", "", "-", "Auto when signal returns"),
    ("Low discharge pressure with pump running, 20 s", "", "", "", "", "X", "", "-", "Auto"),
]
body(ce, 2, cm)
ce.cell(row=len(cm) + 3, column=1, value="X = action occurs. Pump alternation, 5 s lag stagger, 30 s minimum off-time and 15 s minimum run-time are described in the Functional Description.")

# ------------------------------------------------------------------ Drawing index
di = wb.create_sheet("Drawing_Index")
hdr(di, 1, ["Drawing no.", "Title", "File", "Rev", "Status"], [12, 54, 36, 6, 22])
idx = [("PS-E-00", "Drawing index and general notes", "PS-E-00_Index.dxf"),
       ("PS-E-01", "Power circuit - incomer and pump starters", "PS-E-01_Power.dxf"),
       ("PS-E-02", "Control circuit - 230 V AC and 24 V DC distribution", "PS-E-02_Control.dxf"),
       ("PS-E-03", "PLC digital input wiring", "PS-E-03_PLC_DI.dxf"),
       ("PS-E-04", "PLC digital output and analog input wiring", "PS-E-04_PLC_DO_AI.dxf"),
       ("PS-E-05", "Panel general arrangement", "PS-E-05_Panel_GA.dxf")]
body(di, 2, [[a, b, c, "A", "Issued for portfolio review"] for a, b, c in idx])

wb.move_sheet("Ref_Tables", offset=len(wb.sheetnames))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print("saved", OUT)
import json
json.dump(K, open(os.path.join(os.path.dirname(__file__), "_cellmap.json"), "w"))

# replace the file with a LibreOffice-recalculated copy so cached values exist for any viewer
import subprocess, shutil, tempfile
tmp = tempfile.mkdtemp()
subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp, OUT], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
shutil.copy(os.path.join(tmp, os.path.basename(OUT)), OUT)
print("recalculated copy stored")
