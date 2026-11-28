"""Cross-check: every I/O address/variable in io_data.py appears in PumpStation.st and vice versa."""
import re, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from io_data import DI, DO, AI
st = open(os.path.join(os.path.dirname(__file__), "..", "02_plc_program", "PumpStation.st")).read()
decl = dict((m.group(2), m.group(1)) for m in re.finditer(r"^\s*(\w+)\s+AT\s+(%[A-Z]+[0-9.]+)\s*:", st, re.M))
ok = True
for tbl in (DI, DO, AI):
    for row in tbl:
        var, addr = row[2], row[3]
        if decl.get(addr) != var:
            print("MISMATCH", addr, var, decl.get(addr)); ok = False
io_addrs = {r[3] for t in (DI, DO, AI) for r in t}
for a in decl:
    if a not in io_addrs:
        print("ST address not in IO list:", a); ok = False
print("I/O list and ST declarations match:" , ok, f"({len(io_addrs)} points)")

# ---- setpoints in the ST file must equal the workbook values
import json
from openpyxl import load_workbook
K = json.load(open(os.path.join(os.path.dirname(__file__), "_cellmap.json")))
ws = load_workbook(os.path.join(os.path.dirname(__file__), "..", "01_design_calcs", "Pump_Station_Design_Calcs.xlsx"), data_only=True)["Calculations"]
val = lambda k: ws[K[k].replace("$", "")].value
pairs = {"SP_LL": "L_LL", "SP_STOP": "L_stop", "SP_LEAD": "L_lead", "SP_LAG": "L_lag", "SP_LAG_STOP": "L_lagstop", "SP_HH": "L_HH", "LT_RANGE": "Rng"}
ok2 = True
for sp, key in pairs.items():
    m = re.search(rf"{sp}\s*:\s*REAL\s*:=\s*([0-9.]+)", st)
    a, b = float(m.group(1)), float(val(key))
    flag = abs(a - b) < 1e-9
    ok2 &= flag
    print(f"{sp:12s} ST={a:<5} workbook={b:<5} {'OK' if flag else 'MISMATCH'}")
print("Setpoints match workbook:", ok2)
