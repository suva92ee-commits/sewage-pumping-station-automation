"""Generates the DXF drawing set (AutoCAD-readable) + PDF/PNG previews.

Ratings and cable sizes are read from the recalculated Excel workbook, and the
terminal / address data from io_data.py, so drawings, calcs and PLC code agree.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from openpyxl import load_workbook
from dxflib import *
from io_data import DI, DO, AI

ROOT = os.path.join(HERE, "..")
OUTD = os.path.join(ROOT, "03_drawings")
os.makedirs(OUTD, exist_ok=True)

# ---------------------------------------------------------------- design values
K = json.load(open(os.path.join(HERE, "_cellmap.json")))
wsv = load_workbook(os.path.join(ROOT, "01_design_calcs", "Pump_Station_Design_Calcs.xlsx"), data_only=True)["Calculations"]
V = {k: wsv[a.replace("$", "")].value for k, a in K.items()}
fmt = lambda x: f"{x:g}"
P_MOT, FLC = fmt(V["P_mot"]), f"{V['FLC']:.1f}"
I_MPCB, I_KCT, I_MCCB = fmt(V["I_mpcb"]), fmt(V["I_kct"]), fmt(V["I_mccb"])
S_PUMP, S_INC, I_SMPS = fmt(V["S_pump"]), fmt(V["S_inc"]), fmt(V["I_smps"])
L_PUMP, L_INC = fmt(V["L"]), fmt(V["Linc"])

TOTAL = 6
FILES = {}


def save(doc, name):
    path = os.path.join(OUTD, name)
    doc.saveas(path)
    FILES[name] = path


# ================================================================ PS-E-00 index
def dwg00():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-00", "DRAWING INDEX AND GENERAL NOTES", 1, TOTAL)
    T(m, "DRAWING INDEX", 20, 270, 4)
    rows = [("PS-E-00", "Drawing index and general notes"), ("PS-E-01", "Power circuit - incomer and pump starters"),
            ("PS-E-02", "Control circuit - 230 V AC and 24 V DC distribution"), ("PS-E-03", "PLC digital input wiring"),
            ("PS-E-04", "PLC digital output and analog input wiring"), ("PS-E-05", "Panel general arrangement")]
    y = 262
    R(m, 20, y - 8 * len(rows) - 8, 200, 8 * len(rows) + 8, "BORDER")
    T(m, "DWG NO.", 23, y - 5.5, 2.6); T(m, "TITLE", 55, y - 5.5, 2.6); T(m, "REV", 205, y - 5.5, 2.6)
    L(m, (20, y - 8), (220, y - 8), "BORDER")
    for i, (a, b) in enumerate(rows):
        yy = y - 8 - 8 * (i + 1)
        L(m, (20, yy), (220, yy), "BORDER")
        T(m, a, 23, yy + 2.5, 2.8); T(m, b, 55, yy + 2.5, 2.8); T(m, "A", 206, yy + 2.5, 2.8)
    T(m, "GENERAL NOTES", 20, 196, 4)
    notes = [
        "1. Supply 415 V, 3 phase + neutral, 50 Hz. Control 230 V AC (single phase) and 24 V DC.",
        "2. Both pumps are started direct-on-line (DOL). Motor rating and cable sizes from the design calculation workbook.",
        "3. Emergency stop S0 is hard-wired in series with both contactor coil circuits (independent of the PLC).",
        "4. Wire colours: phases R-Y-B red-yellow-blue, neutral black, 230 V control red, 24 V DC +ve blue, 0 V dark blue/black,",
        "   earth green/yellow. Wire numbers are shown on the circuit drawings.",
        "5. Instrument cables are screened twisted pair. Screens are earthed at the panel end only.",
        "6. All ratings, lengths and levels are ASSUMED design data for a portfolio exercise. Verify with manufacturer data and",
        "   site survey before any real use.",
        "7. Drawn as DXF in model space, 1 unit = 1 mm. Layers: POWER, CONTROL, WIRE, SYMBOL, DEVICE, TEXT, NOTE, EARTH.",
    ]
    for i, n in enumerate(notes):
        T(m, n, 20, 186 - 6 * i, 2.5)
    # legend
    T(m, "SYMBOL LEGEND", 240, 270, 4)
    ly = 258
    pole_device(m, 250, ly, 1, 8, "brk", "", "", "POWER"); T(m, "Circuit breaker / MCCB", 262, ly - 14, 2.5)
    pole_device(m, 250, ly - 40, 1, 8, "mpcb", "", "", "POWER"); T(m, "Motor protection circuit breaker (MPCB)", 262, ly - 54, 2.5)
    pole_device(m, 250, ly - 80, 1, 8, "kct", "", "", "POWER"); T(m, "Contactor main contact", 262, ly - 94, 2.5)
    contact(m, 253, 150, False, ""); T(m, "Contact, normally open (NO)", 266, 149, 2.5)
    contact(m, 253, 138, True, ""); T(m, "Contact, normally closed (NC)", 266, 137, 2.5)
    coil(m, 253, 126, ""); T(m, "Relay / contactor coil", 266, 125, 2.5)
    lamp(m, 253, 114, ""); T(m, "Indicator lamp", 266, 113, 2.5)
    earth(m, 253, 106); T(m, "Protective earth (PE)", 266, 99, 2.5)
    terminal(m, 253, 88, ""); T(m, "Terminal block terminal", 266, 87, 2.5)
    save(doc, "PS-E-00_Index.dxf")
    return doc


# ================================================================ PS-E-01 power
def dwg01():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-01", "POWER CIRCUIT - INCOMER AND PUMP STARTERS", 2, TOTAL)
    # incoming
    xr = 60  # R,Y,B,N at 60,68,76,84
    for j, nm in enumerate(["R", "Y", "B", "N"]):
        x = xr + 8 * j
        L(m, (x, 272), (x, 262), "POWER")
        T(m, nm, x, 274, 2.6, "TEXT", "BC")
    T(m, "415 V, 3 PH + N, 50 Hz", xr - 2, 280, 2.6, "TEXT", "BL")
    T(m, f"C01: 4C x {S_INC} mm2 Cu XLPE ARM, {L_INC} m", xr + 38, 270, 2.2, "NOTE")
    pole_device(m, xr, 262, 4, 8, "brk", "Q0", f"MCCB 4P {I_MCCB} A", "POWER")
    yb = {0: 224, 1: 219, 2: 214, 3: 209}   # R, Y, B, N bus heights
    for j in range(4):
        x = xr + 8 * j
        L(m, (x, 232), (x, yb[j]), "POWER")
        L(m, (x, yb[j]), (362, yb[j]), "POWER")
        dot(m, x, yb[j], "POWER")
    for nm, y in zip(["R", "Y", "B", "N"], [224, 219, 214, 209]):
        T(m, nm, 366, y - 1, 2.4, "TEXT")
    T(m, "BUSBAR", 100, 227, 2.2, "NOTE")

    def feeder(x1, kct_tag, mpcb_tag, pump, ptag, wires, xt):
        y = 209
        for j in range(3):
            x = x1 + 8 * j
            L(m, (x, yb[j]), (x, 200), "POWER"); dot(m, x, yb[j], "POWER")
        yq = pole_device(m, x1, 200, 3, 8, "mpcb", mpcb_tag, f"MPCB 3P {I_MPCB} A", "POWER")
        T(m, f"set {FLC} A", x1 - 5, 200 - 20.5, 2.0, "NOTE", "BR")
        for j in range(3):
            L(m, (x1 + 8 * j, yq), (x1 + 8 * j, 166), "POWER")
        yk = pole_device(m, x1, 166, 3, 8, "kct", kct_tag, f"AC-3 {I_KCT} A, coil 230 V", "POWER")
        # terminal strip X1
        ys = 118
        for j in range(3):
            x = x1 + 8 * j
            L(m, (x, yk), (x, ys + 1), "POWER")
            terminal(m, x, ys, "", "R")
            T(m, f"{wires[j]}", x, ys + 3, 2.0, "NOTE", "BC")
        terminal(m, x1 + 20, ys, "")
        R(m, x1 - 5, ys - 4, 34, 8, "DEVICE")
        T(m, "X1", x1 - 7, ys - 1, 2.4, "TEXT", "BR")
        for j, lab in enumerate(xt):
            T(m, lab, [x1, x1 + 8, x1 + 16, x1 + 20][j], ys - 7, 1.8, "NOTE", "BC")
        # cable to motor
        cy = 80
        import math
        for j in range(3):
            x = x1 + 8 * j
            dxm = x - (x1 + 8)
            yend = cy + math.sqrt(100 - dxm * dxm)
            L(m, (x, ys - 1), (x, yend), "POWER")
        L(m, (x1 + 20, ys - 1), (x1 + 20, cy), "EARTH"); L(m, (x1 + 20, cy), (x1 + 18, cy), "EARTH")
        T(m, f"CABLE {wires[3]}: 4C x {S_PUMP} mm2 Cu XLPE ARM, {L_PUMP} m", x1 - 5, ys - 12, 2.0, "NOTE", "BL")
        motor(m, x1 + 8, cy, pump, f"{P_MOT} kW, 415 V, {FLC} A", "DOL, 50 Hz, submersible")
        earth(m, x1 + 20, cy - 10)
        T(m, "PE", x1 + 22, cy - 14, 1.8, "NOTE")
        T(m, ptag, x1 + 8, cy - 18, 2.6, "TEXT", "BC")

    feeder(140, "KM1", "Q11", "P1", "PUMP-1", ["U1", "V1", "W1", "C02"], ["1", "2", "3", "PE"])
    feeder(250, "KM2", "Q12", "P2", "PUMP-2", ["U2", "V2", "W2", "C03"], ["4", "5", "6", "PE"])

    # control tap F1 from R and N
    xc = 336
    L(m, (xc, yb[0]), (xc, 200), "POWER"); dot(m, xc, yb[0], "POWER")
    L(m, (xc + 8, yb[3]), (xc + 8, 200), "POWER"); dot(m, xc + 8, yb[3], "POWER")
    pole_device(m, xc, 200, 2, 8, "brk", "F1", "MCB 2P 6 A", "POWER")
    L(m, (xc, 170), (xc, 150), "POWER"); L(m, (xc + 8, 170), (xc + 8, 150), "POWER")
    T(m, "TO PS-E-02", xc + 4, 142, 2.4, "TEXT", "BC"); T(m, "230 V AC CONTROL", xc + 4, 138, 2.0, "NOTE", "BC")
    T(m, "L", xc, 152, 2.2, "TEXT", "BC"); T(m, "N", xc + 8, 152, 2.2, "TEXT", "BC")

    # phase relay K0 tap (taps from R, Y, B at x=290..306)
    xk = 292
    for j in range(3):
        x = xk + 8 * j
        L(m, (x, yb[j]), (x, 200), "POWER"); dot(m, x, yb[j], "POWER")
    pole_device(m, xk, 200, 3, 8, "brk", "F6", "MCB 3P 2 A", "POWER")
    for j in range(3):
        L(m, (xk + 8 * j, 170), (xk + 8 * j, 160), "POWER")
    R(m, xk - 6, 142, 28, 18, "DEVICE")
    T(m, "K0", xk + 8, 152, 3, "TEXT", "BC"); T(m, "PHASE RELAY", xk + 8, 146, 1.9, "NOTE", "BC")
    T(m, "CONTACT -> DI %IX1.5", xk - 6, 136, 1.9, "NOTE", "BL")
    # notes
    T(m, "NOTES:", 20, 60, 2.6)
    T(m, "1. Ratings from design calculation workbook (sheet Calculations).", 20, 55, 2.2, "NOTE")
    T(m, "2. MPCB thermal release set to motor full-load current.", 20, 51, 2.2, "NOTE")
    T(m, "3. Control wiring: see PS-E-02, PS-E-03, PS-E-04.", 20, 47, 2.2, "NOTE")
    save(doc, "PS-E-01_Power.dxf")
    return doc


# ================================================================ PS-E-02 control
def dwg02():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-02", "CONTROL CIRCUIT - 230 V AC AND 24 V DC DISTRIBUTION", 3, TOTAL)
    xl, xn = 30, 390
    L(m, (xl, 275), (xl, 150), "CONTROL"); L(m, (xn, 275), (xn, 150), "CONTROL")
    T(m, "L  230 V AC (via F1, from PS-E-01)", xl, 279, 2.6, "TEXT", "BL"); T(m, "N", xn, 279, 2.6, "TEXT", "BC")

    def rung(y, label):
        L(m, (xl, y), (xn, y), "CONTROL")
        dot(m, xl, y, "CONTROL"); dot(m, xn, y, "CONTROL")
        T(m, label, xl + 2, y + 2, 2.0, "NOTE")

    # R1 SMPS
    y = 262
    L(m, (xl, y), (150, y), "CONTROL")
    box_on_rung(m, 170, y, 40, 14, "T1", f"SMPS 230 V AC / 24 V DC {I_SMPS} A")
    L(m, (194, y), (xn, y), "CONTROL")
    for xo, lab in ((160, "+24 V"), (182, "0 V")):
        L(m, (xo, y - 7), (xo, y - 12), "CONTROL"); terminal(m, xo, y - 12, "")
        T(m, lab, xo + 2.5, y - 13.2, 2.2, "TEXT", "BL")
    T(m, "OUTPUT TO 24 V DC DISTRIBUTION (BELOW)", 205, y - 12, 2.0, "NOTE")
    T(m, "RUNG 1  PLC AND FIELD SUPPLY", xl + 2, y + 6, 2.2, "NOTE")
    dot(m, xl, y, "CONTROL"); dot(m, xn, y, "CONTROL")
    # R2 panel light
    y = 240
    rung(y, "RUNG 2  PANEL LIGHT")
    contact(m, 100, y, False, "S5"); T(m, "DOOR SW", 100, y - 7, 1.8, "NOTE", "BC")
    lamp(m, 200, y, "E1"); T(m, "PANEL LIGHT", 200, y - 8, 1.8, "NOTE", "BC")
    # R3 socket
    y = 218
    rung(y, "RUNG 3  MAINTENANCE SOCKET")
    box_on_rung(m, 100, y, 14, 6, "F2", "4 A")
    C(m, 200, y, 3.2, "CONTROL"); L(m, (198.5, y - 1.5), (198.5, y + 1.5), "CONTROL"); L(m, (201.5, y - 1.5), (201.5, y + 1.5), "CONTROL")
    T(m, "XS1", 200, y + 5.5, 2.4, "TEXT", "BC"); T(m, "5/15 A SOCKET", 200, y - 8, 1.8, "NOTE", "BC")
    # R4/R5 contactor coils
    for y, kt, q, w in [(190, "KM1", "Q0.0", "101"), (166, "KM2", "Q0.1", "102")]:
        rung(y, f"RUNG {4 if kt == 'KM1' else 5}  {'PUMP-1' if kt == 'KM1' else 'PUMP-2'} CONTACTOR")
        contact(m, 90, y, True, "S0"); T(m, "E-STOP NC", 90, y - 7, 1.8, "NOTE", "BC")
        contact(m, 170, y, False, q); T(m, "PLC RELAY OUT", 170, y - 7, 1.8, "NOTE", "BC")
        coil(m, 260, y, kt)
        T(m, f"wire {w}", 125, y + 1, 1.8, "NOTE")
    T(m, "S0 is shared: one hard-wired emergency stop removes both coil supplies.", 100, 152, 2.2, "NOTE")

    # 24 V DC distribution
    T(m, "24 V DC DISTRIBUTION (from T1)", 30, 138, 3, "TEXT")
    y24, y0v = 122, 88
    L(m, (40, y24), (330, y24), "CONTROL"); L(m, (40, y0v), (330, y0v), "CONTROL")
    T(m, "+24 V", 34, y24 + 2, 2.6, "TEXT", "BR"); T(m, "0 V", 34, y0v + 2, 2.6, "TEXT", "BR")
    T(m, "FROM T1 +", 42, y24 + 3, 2.0, "NOTE"); T(m, "FROM T1 0V", 42, y0v - 5, 2.0, "NOTE")
    br = [(80, "F3", "DI LOOP", "DWG PS-E-03"), (150, "F4", "AI LOOPS", "DWG PS-E-04"),
          (220, "F5", "DO 24 V GROUP", "DWG PS-E-04"), (290, "-", "PLC CPU", "DWG PS-E-03/04")]
    for x, f, nm, d in br:
        L(m, (x, y24), (x, y24 - 6), "CONTROL"); dot(m, x, y24, "CONTROL")
        if f != "-":
            R(m, x - 5, y24 - 14, 10, 8, "CONTROL"); T(m, f, x, y24 - 11.5, 2.2, "TEXT", "C")
            L(m, (x, y24 - 14), (x, y24 - 20), "CONTROL")
        else:
            L(m, (x, y24 - 6), (x, y24 - 20), "CONTROL")
        T(m, nm, x, y24 - 24, 2.2, "TEXT", "BC"); T(m, d, x, y24 - 28, 1.8, "NOTE", "BC")
    T(m, "F3, F4, F5: 2 A DC MCB / fuse", 30, 74, 2.2, "NOTE")
    T(m, "T1 output terminals: +24 V, 0 V. 0 V of PLC, DI common (1M) and transmitter returns all connect to the 0 V rail.", 30, 70, 2.0, "NOTE")
    T(m, "K0 contact (phase relay) and all field contacts are wired on PS-E-03.", 30, 66, 2.0, "NOTE")
    save(doc, "PS-E-02_Control.dxf")
    return doc


# ================================================================ PS-E-03 DI
def dwg03():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-03", "PLC DIGITAL INPUT WIRING (16 x 24 V DC)", 4, TOTAL)
    xrail = 24
    y0, dy = 268, 11.5
    L(m, (xrail, y0 + 6), (xrail, y0 - 15 * dy - 4), "CONTROL")
    T(m, "+24 V (F3)", xrail, y0 + 9, 2.6, "TEXT", "BC")
    xm, wm = 262, 62
    ytop = y0 + 6
    ybot = y0 - 15 * dy - 4
    module(m, xm, ybot - 6, wm, ytop - ybot + 12, "PLC DIGITAL INPUT MODULE", "16 DI, 24 V DC, sinking", "DEVICE")
    T(m, "FIELD DEVICE", 38, y0 + 9, 2.2, "NOTE"); T(m, "WIRE / TERMINAL", 100, y0 + 9, 2.2, "NOTE")
    T(m, "SIGNAL", 143, y0 + 9, 2.2, "NOTE"); T(m, "PLC ADDR", xm - 4, y0 + 9, 2.2, "NOTE", "BR")
    nc_tags = {"S0", "P1-TS", "P2-TS"}
    for i, (sl, tag, var, addr, desc, dev, st, term, cab) in enumerate(DI):
        y = y0 - i * dy
        L(m, (xrail, y), (50, y), "CONTROL"); dot(m, xrail, y, "CONTROL")
        contact(m, 56, y, tag in nc_tags, "")
        T(m, tag, 40, y + 2.4, 2.4, "TEXT", "BC")
        L(m, (62, y), (136, y), "CONTROL")
        terminal(m, 138, y, "", "R"); T(m, term, 138, y + 2.4, 1.9, "NOTE", "BC")
        L(m, (139.1, y), (xm, y), "CONTROL")
        T(m, desc, 143, y + 0.8, 2.0, "NOTE", "BL")
        T(m, addr, xm - 3, y + 0.8, 2.2, "TEXT", "BR")
        terminal(m, xm, y, "")
        T(m, f"I{i // 8}.{i % 8}", xm + 4, y - 1, 2.0, "NOTE", "BL")
        T(m, f"{201 + i}", 100, y + 0.8, 1.8, "NOTE", "BC")
    T(m, "1M", xm + wm - 6, ybot - 4, 2.2, "NOTE", "BL")
    L(m, (xm + wm, ybot - 3), (xm + wm + 12, ybot - 3), "CONTROL")
    T(m, "0 V", xm + wm + 13, ybot - 4, 2.2, "TEXT")
    T(m, "NC = healthy when closed. NO contacts close when the condition is true. See IO_List for descriptions.", 24, 22, 2.0, "NOTE")
    T(m, "Wire numbers 201-216. Terminals X2:1 to X2:16.", 24, 18, 2.0, "NOTE")
    save(doc, "PS-E-03_PLC_DI.dxf")
    return doc


# ================================================================ PS-E-04 DO + AI
def dwg04():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-04", "PLC DIGITAL OUTPUT AND ANALOG INPUT WIRING", 5, TOTAL)
    xm, wm = 24, 56
    y0, dy = 268, 14
    ybot = y0 - 9 * dy - 6
    module(m, xm, ybot, wm, y0 - ybot + 8, "PLC RELAY OUTPUT MODULE", "10 DO", "DEVICE")
    # commons
    T(m, "ADDR", xm + wm - 2, y0 + 9, 2.0, "NOTE", "BR")
    for i, (sl, tag, var, addr, desc, dev, st, term, cab) in enumerate(DO):
        y = y0 - i * dy
        terminal(m, xm + wm, y, "")
        T(m, addr, xm + wm - 3, y - 1, 2.0, "TEXT", "BR")
        T(m, f"Q{i // 8}.{i % 8}", xm + 4, y - 1, 2.0, "NOTE")
        ac = i < 2
        L(m, (xm + wm + 1.1, y), (135, y), "CONTROL")
        terminal(m, 138, y, "", "R"); T(m, term, 138, y + 2.4, 1.9, "NOTE", "BC")
        L(m, (139.1, y), (170, y), "CONTROL")
        if ac:
            coil(m, 182, y, ""); T(m, tag, 160, y + 1.5, 2.4, "TEXT", "BC")
            L(m, (190, y), (225, y), "CONTROL"); T(m, "N", 227, y - 1, 2.2, "TEXT")
        else:
            lamp(m, 180, y, ""); T(m, tag, 160, y + 1.5, 2.4, "TEXT", "BC")
            L(m, (183.2, y), (225, y), "CONTROL"); T(m, "0 V", 227, y - 1, 2.2, "TEXT")
        L(m, (170, y), (176.8 if not ac else 174, y), "CONTROL")
        T(m, desc, 240, y - 1, 2.2, "NOTE")
    # separators
    L(m, (xm + wm + 8, y0 - 0.5 * dy - 0.5), (235, y0 - 0.5 * dy - 0.5), "NOTE", dashed=True)
    T(m, "230 V AC GROUP (common 1L, via F1 and S0)", 330, y0 + 3, 2.0, "NOTE", "BR"); T(m, "24 V DC GROUP (common 2L = +24 V via F5)", 330, y0 - 0.5 * dy - 4, 2.0, "NOTE", "BR")

    # analog inputs
    ya = 110
    T(m, "ANALOG INPUTS (2-WIRE, LOOP POWERED 4-20 mA)", 24, ya + 18, 3, "TEXT")
    module(m, 300, ya - 38, 60, 46, "PLC ANALOG INPUT", "2 x 4-20 mA", "DEVICE")
    for k, (sl, tag, var, addr, desc, dev, st, term, cab) in enumerate(AI):
        y = ya - k * 24
        L(m, (24, y + 6), (50, y + 6), "CONTROL"); T(m, "+24 V (F4)", 24, y + 8, 2.0, "NOTE")
        C(m, 62, y + 6, 6, "CONTROL"); T(m, tag[:2], 62, y + 6, 2.8, "TEXT", "C")
        T(m, tag, 62, y + 13, 2.4, "TEXT", "BC")
        L(m, (50, y + 6), (56, y + 6), "CONTROL")
        L(m, (68, y + 6), (136, y + 6), "CONTROL")
        terminal(m, 138, y + 6, "", "R"); T(m, term, 138, y + 9, 1.9, "NOTE", "BC")
        L(m, (139.1, y + 6), (300, y + 6), "CONTROL")
        T(m, desc, 150, y + 8, 2.0, "NOTE")
        T(m, f"{addr}  (AI{k})  +", 296, y + 4.8, 2.0, "TEXT", "BR")
        # return
        T(m, f"CABLE {cab}: 1P x 1.5 mm2 SCREENED", 150, y + 1, 1.9, "NOTE")
        L(m, (62, y - 2), (136, y - 2), "WIRE", dashed=True)
        T(m, "screen / drain: earth at panel end only", 150, y - 5, 1.8, "NOTE")
        L(m, (300, y - 8), (270, y - 8), "CONTROL"); T(m, "AI- to 0 V", 268, y - 9, 2.0, "NOTE", "BR")
    T(m, "Loop return (-) of each transmitter goes to the AI module input; module common to 0 V.", 24, ya - 46, 2.0, "NOTE")
    T(m, "Level 4-20 mA = 0-5 m. Pressure 4-20 mA = 0-6 bar. Wire break (below 3.6 mA) is alarmed in the PLC.", 24, ya - 50, 2.0, "NOTE")
    save(doc, "PS-E-04_PLC_DO_AI.dxf")
    return doc


# ================================================================ PS-E-05 GA
def dwg05():
    doc, m = new_doc()
    sheet(doc, m, "PS-E-05", "PANEL GENERAL ARRANGEMENT", 6, TOTAL, "1:4")
    s = 0.25
    W, H, D = 600, 800, 250
    fx, fy = 30, 58          # front view origin on paper
    bx = 235                 # backplate origin
    T(m, "FRONT VIEW (DOOR)", fx + W * s / 2, fy + H * s + 4, 3, "TEXT", "BC")
    R(m, fx, fy, W * s, H * s, "DEVICE")
    T(m, "BACK PLATE (DOOR OPEN)", bx + W * s / 2, fy + H * s + 4, 3, "TEXT", "BC")
    R(m, bx, fy, W * s, H * s, "DEVICE")
    # dimensions
    def dim(x1, y1, x2, y2, txt, off=6, vertical=False):
        if vertical:
            L(m, (x1 - off, y1), (x1 - off, y2), "DIM"); L(m, (x1 - off - 2, y1), (x1, y1), "DIM"); L(m, (x1 - off - 2, y2), (x1, y2), "DIM")
            T(m, txt, x1 - off - 2.5, (y1 + y2) / 2, 2.4, "DIM", "BC", 90)
        else:
            L(m, (x1, y1 - off), (x2, y1 - off), "DIM"); L(m, (x1, y1 - off - 2), (x1, y1), "DIM"); L(m, (x2, y1 - off - 2), (x2, y1), "DIM")
            T(m, txt, (x1 + x2) / 2, y1 - off + 1.5, 2.4, "DIM", "BC")
    dim(fx, fy, fx + W * s, fy, f"{W}", 6)
    dim(fx, fy, fx, fy + H * s, f"{H}", 6, True)
    # door devices (real mm from door bottom-left)
    devs = [("H1", 120, 700, "g", "P1 RUN"), ("H2", 200, 700, "r", "P1 FAULT"), ("H3", 400, 700, "g", "P2 RUN"),
            ("H4", 480, 700, "r", "P2 FAULT"), ("S1", 160, 610, "s", "P1 H-O-A"), ("S2", 440, 610, "s", "P2 H-O-A"),
            ("H5", 120, 520, "a", "HIGH-HIGH"), ("H6", 200, 520, "a", "DRY-RUN"), ("S3", 400, 520, "p", "ACK"),
            ("S4", 480, 520, "p", "RESET"), ("S0", 300, 420, "e", "E-STOP")]
    for tag, x, y, k, lab in devs:
        cx, cy = fx + x * s, fy + y * s
        r = 3.3 if k != "e" else 5.5
        C(m, cx, cy, r, "SYMBOL")
        if k == "s":
            L(m, (cx - 2, cy), (cx + 2.2, cy + 1.5), "SYMBOL")
        if k == "e":
            C(m, cx, cy, 3.4, "SYMBOL")
        T(m, tag, cx, cy + r + 1.3, 2.6, "TEXT", "BC"); T(m, lab, cx, cy - r - 3.2, 1.8, "NOTE", "BC")
    T(m, "SEWAGE PUMPING STATION CONTROL PANEL", fx + W * s / 2, fy + 340 * s, 2.6, "TEXT", "BC")
    T(m, "22 mm cut-outs, E-stop 30 mm. Engraved label plate below each device.", fx, fy - 12, 2.0, "NOTE")
    # backplate components (real mm from plate bottom-left)
    def comp(tag, x, y, w, h, sub=""):
        R(m, bx + x * s, fy + y * s, w * s, h * s, "SYMBOL")
        T(m, tag, bx + (x + w / 2) * s, fy + (y + h / 2) * s + 0.5, 2.4, "TEXT", "BC")
        if sub:
            T(m, sub, bx + (x + w / 2) * s, fy + (y + h / 2) * s - 3, 1.5, "NOTE", "BC")
    comp("Q0", 40, 610, 100, 130, "MCCB 4P")
    comp("K0", 160, 640, 22, 90, "")
    comp("F6", 190, 660, 54, 70, "")
    comp("F1", 255, 660, 36, 70, ""); comp("F2", 296, 660, 18, 70, "")
    comp("T1", 330, 630, 100, 110, "SMPS 24 V")
    comp("Q11", 40, 470, 45, 100, "MPCB"); comp("Q12", 110, 470, 45, 100, "MPCB")
    comp("KM1", 40, 350, 45, 90, "CONT"); comp("KM2", 110, 350, 45, 90, "CONT")
    comp("PLC", 200, 350, 330, 170, "PLC CPU + I/O")
    comp("F3", 450, 640, 18, 70, ""); comp("F4", 472, 640, 18, 70, ""); comp("F5", 494, 640, 18, 70, "")
    # wire ducts
    for (x, y, w, h) in [(30, 585, 500, 18), (30, 330, 500, 14)]:
        R(m, bx + x * s, fy + y * s, w * s, h * s, "NOTE", True)
    T(m, "DUCT 40x60", bx + 480 * s, fy + 590 * s, 1.6, "NOTE")
    # terminal rails
    for (x, y, w, tag) in [(40, 220, 440, "X1  POWER (PUMP 1 / PUMP 2 / PE)"), (40, 160, 440, "X2  DI    X3  DO    X4  AI")]:
        R(m, bx + x * s, fy + y * s, w * s, 22 * s, "DEVICE")
        T(m, tag, bx + (x + 4) * s, fy + (y + 8) * s, 1.8, "TEXT")
    comp("PE", 500, 220, 40, 22, "")
    # gland plate
    R(m, bx, fy - 0.1, W * s, 40 * s, "NOTE", True)
    T(m, "GLAND PLATE (bottom entry)", bx + W * s / 2, fy + 3, 1.8, "NOTE", "BC")
    dim(bx, fy, bx + W * s, fy, "600", 6)
    dim(bx, fy, bx, fy + H * s, "800", 6, True)
    # notes
    T(m, "ENCLOSURE: sheet steel, IP55, 600 W x 800 H x 250 D mm, powder coated RAL 7035", 30, 36, 2.2, "NOTE")
    T(m, "Mounting plate galvanised. Door earth strap. Natural ventilation louvres not fitted (IP55).", 30, 32, 2.2, "NOTE")
    T(m, "Cable entry: bottom gland plate. Power glands left, control right. Spare space on plate about 25 %.", 30, 28, 2.2, "NOTE")
    T(m, "Component sizes are generic and approximate. Re-draw to the selected make before manufacture.", 30, 24, 2.2, "NOTE")
    save(doc, "PS-E-05_Panel_GA.dxf")
    return doc


# ================================================================ previews
def render(docs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE)
    os.makedirs(os.path.join(OUTD, "png"), exist_ok=True)
    with PdfPages(os.path.join(OUTD, "PS-E_Drawing_Set.pdf")) as pdf:
        for name, doc in docs:
            fig = plt.figure(figsize=(16.54, 11.69))
            ax = fig.add_axes([0, 0, 1, 1])
            ctx = RenderContext(doc)
            Frontend(ctx, MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
            ax.set_xlim(0, 420); ax.set_ylim(0, 297); ax.set_aspect("equal"); ax.axis("off")
            fig.savefig(os.path.join(OUTD, "png", name.replace(".dxf", ".png")), dpi=110, facecolor="white")
            pdf.savefig(fig, facecolor="white")
            plt.close(fig)


if __name__ == "__main__":
    docs = [("PS-E-00_Index.dxf", dwg00()), ("PS-E-01_Power.dxf", dwg01()), ("PS-E-02_Control.dxf", dwg02()),
            ("PS-E-03_PLC_DI.dxf", dwg03()), ("PS-E-04_PLC_DO_AI.dxf", dwg04()), ("PS-E-05_Panel_GA.dxf", dwg05())]
    render(docs)
    print("drawings:", ", ".join(FILES))
