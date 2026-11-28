"""Python behavioural model of PumpStation.st + simple wet-well plant model.

Purpose
  1. Exercise the control sequence with scripted test scenarios (results go to
     04_documents/Test_Results.md).
  2. Generate a 7-day SIMULATED data set (04_documents/simulated_week.csv) that
     can be analysed later with Python / SQL / Power BI.

This is a re-implementation of the ST logic in Python, so it tests the control
IDEA and the numbers (setpoints, timings, alternation). It does NOT prove the
.st file runs correctly on a PLC runtime - that needs OpenPLC / CODESYS.
"""
import csv, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ---------------------------------------------------------------- IEC blocks
class TON:
    def __init__(s): s.et = 0.0; s.q = False
    def __call__(s, IN, PT, dt):
        if IN:
            s.et = min(s.et + dt, PT); s.q = s.et >= PT
        else:
            s.et = 0.0; s.q = False
        return s.q

class RTRIG:
    def __init__(s): s.prev = False; s.q = False
    def __call__(s, clk): s.q = clk and not s.prev; s.prev = clk; return s.q

class FTRIG:
    def __init__(s): s.prev = False; s.q = False
    def __call__(s, clk): s.q = (not clk) and s.prev; s.prev = clk; return s.q

# ---------------------------------------------------------------- FB_PumpControl
class Pump:
    def __init__(s):
        s.t_therm, s.t_sfail, s.t_stuck, s.t_minoff, s.t_minrun = TON(), TON(), TON(), TON(), TON()
        s.rst = RTRIG()
        s.fl_therm = s.fl_start = s.fl_stuck = False
        s.cmd = s.running = s.avail = s.fault = False

    def scan(s, sel_auto, sel_hand, demand, mpcb_ok, therm_ok, interlock_ok, fb, reset, dt):
        s.rst(reset)
        s.t_therm(not therm_ok, 2, dt)
        s.t_sfail(s.cmd and not fb, 3, dt)
        s.t_stuck(fb and not s.cmd, 3, dt)
        if s.t_therm.q: s.fl_therm = True
        if s.t_sfail.q: s.fl_start = True
        if s.t_stuck.q: s.fl_stuck = True
        if s.rst.q:
            if therm_ok: s.fl_therm = False
            s.fl_start = False; s.fl_stuck = False
        latched = s.fl_therm or s.fl_start or s.fl_stuck
        selected = sel_auto or sel_hand
        ok_base = selected and mpcb_ok and not latched and interlock_ok
        s.avail = ok_base and sel_auto and not sel_hand
        s.fault = latched or (selected and not mpcb_ok)
        want = (sel_auto and not sel_hand and demand) or (sel_hand and not sel_auto)
        s.t_minoff(not s.cmd, 30, dt)
        s.t_minrun(s.cmd, 15, dt)
        if not ok_base:
            s.cmd = False
        elif want:
            if s.cmd or s.t_minoff.q or sel_hand: s.cmd = True
        else:
            if s.t_minrun.q or not sel_auto: s.cmd = False
        s.running = s.cmd and fb

# ---------------------------------------------------------------- main program
SP = dict(LL=0.30, STOP=0.60, LEAD=1.54, LAG=1.84, LAG_STOP=1.10, HH=2.14, PMIN=0.5)
RAW4, RAW20, FAIL_LO, FAIL_HI = 5530.0, 27648.0, 4977, 29030

class Plc:
    def __init__(s):
        s.p1, s.p2 = Pump(), Pump()
        s.t_lead_on, s.t_lag_on, s.t_lag_dly, s.t_hh_on, s.t_fb_run, s.t_lowp = (TON() for _ in range(6))
        s.rt_lshh, s.rt_reset, s.ft_lead = RTRIG(), RTRIG(), FTRIG()
        s.lead_call = s.lag_call = s.fb_run = False
        s.lead_p1 = True
        s.dry_lock = False
        s.level = 0.0
        s.alm = [False] * 9; s.ack = [False] * 9; s.unack = False
        s.o = dict(km1=False, km2=False, hooter=False, beacon=False, dry_lock=False, p1_fault=False,
                   p2_fault=False, hh=False, lt_fault=False, lead_p1=True)

    def scan(s, i, dt):
        lt_ok = FAIL_LO <= i["lt_raw"] <= FAIL_HI
        if lt_ok:
            s.level = max(0.0, (i["lt_raw"] - RAW4) / (RAW20 - RAW4) * 5.0)
        press = max(0.0, (i["pt_raw"] - RAW4) / (RAW20 - RAW4) * 6.0)
        s.rt_reset(i["reset"])
        dry_run = (not i["lsll"]) or (lt_ok and s.level < SP["LL"])
        if dry_run: s.dry_lock = True
        if s.rt_reset.q and not dry_run: s.dry_lock = False
        interlock = i["estop_ok"] and i["phase_ok"] and not s.dry_lock

        s.t_lead_on(lt_ok and s.level >= SP["LEAD"], 3, dt)
        s.t_lag_on(lt_ok and s.level >= SP["LAG"], 3, dt)
        s.t_hh_on((lt_ok and s.level >= SP["HH"]) or i["lshh"], 2, dt)
        s.rt_lshh(i["lshh"])
        s.t_fb_run(s.fb_run, 240, dt)
        if lt_ok:
            s.fb_run = False
            if s.t_lead_on.q: s.lead_call = True
            if s.level <= SP["STOP"]: s.lead_call = False
            if s.t_lag_on.q: s.lag_call = True
            if s.level <= SP["LAG_STOP"]: s.lag_call = False
        else:
            if s.rt_lshh.q: s.fb_run = True
            if s.t_fb_run.q: s.fb_run = False
            s.lead_call = s.fb_run
            s.lag_call = s.fb_run and i["lshh"]

        if s.lead_p1 and not s.p1.avail and s.p2.avail: s.lead_p1 = False
        elif (not s.lead_p1) and not s.p2.avail and s.p1.avail: s.lead_p1 = True
        s.ft_lead(s.lead_call)
        if s.ft_lead.q: s.lead_p1 = not s.lead_p1
        s.t_lag_dly(s.lag_call and s.lead_call, 5, dt)
        d1 = (s.lead_p1 and s.lead_call) or ((not s.lead_p1) and s.t_lag_dly.q)
        d2 = ((not s.lead_p1) and s.lead_call) or (s.lead_p1 and s.t_lag_dly.q)

        s.p1.scan(i["p1_auto"], i["p1_hand"], d1, i["p1_mpcb"], i["p1_therm"], interlock, i["p1_fb"], i["reset"], dt)
        s.p2.scan(i["p2_auto"], i["p2_hand"], d2, i["p2_mpcb"], i["p2_therm"], interlock, i["p2_fb"], i["reset"], dt)

        s.t_lowp((s.p1.running or s.p2.running) and press < SP["PMIN"], 20, dt)
        a = s.alm
        a[1] = s.t_hh_on.q; a[2] = s.dry_lock; a[3] = s.p1.fault; a[4] = s.p2.fault
        a[5] = not lt_ok; a[6] = not i["phase_ok"]; a[7] = not i["estop_ok"]; a[8] = s.t_lowp.q
        s.unack = False
        for k in range(1, 9):
            if not a[k]: s.ack[k] = False
            elif i["ack"]: s.ack[k] = True
            if a[k] and not s.ack[k]: s.unack = True
        s.o = dict(km1=s.p1.cmd, km2=s.p2.cmd, hooter=s.unack, beacon=a[1], dry_lock=s.dry_lock,
                   p1_fault=s.p1.fault, p2_fault=s.p2.fault, hh=a[1], lt_fault=a[5], lead_p1=s.lead_p1)

# ---------------------------------------------------------------- plant
Q_PUMP = 25.0          # L/s per pump (both together taken as 2 x 25 here, conservative)
AREA = 4.0             # m2
P_ELEC = 6.97          # kW electrical input per running pump at duty (6.13 kW shaft / 0.88)

class Station:
    def __init__(s, level=0.6):
        s.plc = Plc(); s.level = level; s.dt = 0.5
        s.t = 0.0
        s.fb1 = s.fb2 = False
        s.inflow = 10.0
        s.inp = dict(estop_ok=True, phase_ok=True, p1_auto=True, p1_hand=False, p2_auto=True, p2_hand=False,
                     p1_mpcb=True, p2_mpcb=True, p1_therm=True, p2_therm=True, ack=False, reset=False,
                     lt_wire_break=False, lsll_dead=False)
        s.log = []

    def step(self):
        i = self.inp; dt = self.dt
        raw = int(RAW4 + (self.level / 5.0) * (RAW20 - RAW4)) if not i["lt_wire_break"] else 0
        run1 = self.plc.p1.cmd and self.fb1
        run2 = self.plc.p2.cmd and self.fb2
        plc_in = dict(
            estop_ok=i["estop_ok"], phase_ok=i["phase_ok"], p1_auto=i["p1_auto"], p1_hand=i["p1_hand"],
            p2_auto=i["p2_auto"], p2_hand=i["p2_hand"], p1_mpcb=i["p1_mpcb"], p2_mpcb=i["p2_mpcb"],
            p1_therm=i["p1_therm"], p2_therm=i["p2_therm"], ack=i["ack"], reset=i["reset"],
            p1_fb=self.fb1, p2_fb=self.fb2,
            lsll=(self.level >= 0.30) and not i["lsll_dead"], lshh=self.level >= 2.25,
            lt_raw=raw, pt_raw=int(RAW4 + (3.0 / 6.0) * (RAW20 - RAW4)) if (run1 or run2) else int(RAW4))
        self.plc.scan(plc_in, dt)
        # contactor follows the command (power only flows if MPCB is closed)
        self.fb1 = self.plc.p1.cmd
        self.fb2 = self.plc.p2.cmd
        qout = (Q_PUMP if (self.fb1 and i["p1_mpcb"]) else 0) + (Q_PUMP if (self.fb2 and i["p2_mpcb"]) else 0)
        self.level = max(0.0, self.level + (self.inflow - qout) / 1000.0 / AREA * dt)
        self.t += dt
        return run1, run2

    def run(self, seconds, **kw):
        n = int(seconds / self.dt)
        for _ in range(n):
            r1, r2 = self.step()
            self.log.append((self.t, self.level, r1, r2, self.plc.o.copy()))


def pulse(st, key, secs=1.0):
    st.inp[key] = True; st.run(secs); st.inp[key] = False


# ---------------------------------------------------------------- scenarios
results = []

def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))

def starts(log, which):
    out, prev = [], False
    for t, lv, r1, r2, o in log:
        cur = o["km1"] if which == 1 else o["km2"]
        if cur and not prev: out.append(t)
        prev = cur
    return out

def scen_normal():
    s = Station(level=0.7); s.inflow = 12.5
    s.run(3 * 3600)
    s1, s2 = starts(s.log, 1), starts(s.log, 2)
    allst = sorted([(t, 1) for t in s1] + [(t, 2) for t in s2])
    seq = [p for _, p in allst]
    alt = all(seq[k] != seq[k + 1] for k in range(len(seq) - 1)) and len(seq) >= 4
    cyc = [allst[k + 1][0] - allst[k][0] for k in range(len(allst) - 1)]
    check("T1 Lead pump alternates every cycle (P1,P2,P1,...)", alt, f"start sequence {seq}")
    check("T1 Cycle time about 10 min at inflow = Q/2 (design basis)", cyc and all(540 <= c <= 680 for c in cyc[1:]),
          f"cycle times (s): {[round(c) for c in cyc]}")
    lv = [x[1] for x in s.log]
    check("T1 Level stays between stop and lead-start band", min(lv) >= 0.55 and max(lv) <= 1.65,
          f"min {min(lv):.2f} m, max {max(lv):.2f} m")

def scen_storm():
    s = Station(level=1.0); s.inflow = 45.0      # above one pump (25 L/s), below both pumps (50 L/s)
    s.run(1500)
    both = any(o["km1"] and o["km2"] for _, _, _, _, o in s.log)
    hh = any(o["hh"] for *_, o in s.log)
    t_lead = next(t for t, *_ , o in s.log if o["km1"] or o["km2"])
    t_both = next(t for t, *_ , o in s.log if o["km1"] and o["km2"])
    check("T2 Storm inflow 45 L/s: lag pump joins the lead pump", both, f"lead at {t_lead:.0f} s, lag at {t_both:.0f} s")
    check("T2 Lag pump starts after lead (filter + 5 s stagger)", t_both - t_lead >= 5, f"gap {t_both - t_lead:.0f} s")
    check("T2 Two pumps hold the level below high-high", not hh, f"max level {max(x[1] for x in s.log):.2f} m")
    n0 = len(s.log)
    s.inflow = 10.0; s.run(1800)
    after = s.log[n0:]
    check("T2 After the storm both pumps pump the level down to the stop level and stop",
          min(x[1] for x in after) <= 0.65 and any(not (o["km1"] or o["km2"]) for *_, o in after),
          f"lowest level {min(x[1] for x in after):.2f} m")

def scen_degraded():
    s = Station(level=1.0); s.inflow = 30.0
    s.inp["p2_auto"] = False                     # pump-2 out of service: only one pump available
    s.run(700)
    hooter = any(o["hooter"] for *_, o in s.log)
    check("T2b One pump out of service, 30 L/s inflow: high-high alarm, hooter and beacon", s.plc.o["hh"] and hooter and s.plc.o["beacon"],
          f"level {s.level:.2f} m")
    s.inp["ack"] = True; s.run(1); s.inp["ack"] = False; s.run(1)
    check("T2b Acknowledge silences hooter, beacon stays while HH is active", (not s.plc.o["hooter"]) and s.plc.o["beacon"])
    s.inflow = 10.0; s.run(2400)
    check("T2b Alarm clears after level recovers", not s.plc.o["hh"] and not s.plc.o["beacon"], f"level {s.level:.2f} m")

def scen_pump_fault():
    s = Station(level=1.4); s.inflow = 12.5
    while not s.plc.o["km1"] and s.t < 2000: s.run(1)
    s.run(60)
    s.inp["p1_therm"] = False; s.run(10)
    check("T3 Pump-1 thermal trip stops pump-1", not s.plc.o["km1"] and s.plc.o["p1_fault"])
    s.run(5)
    check("T3 Pump-2 takes over as lead automatically", s.plc.o["km2"], f"lead_p1={s.plc.o['lead_p1']}")
    s.inp["p1_therm"] = True; s.run(2); pulse(s, "reset"); s.run(2)
    check("T3 Fault cleared by reset after cause removed", not s.plc.o["p1_fault"])

def scen_dryrun():
    s = Station(level=1.0); s.inflow = 5.0
    s.inp["lsll_dead"] = True; s.run(5)
    check("T4 Low-low float open: dry-run lock-out set", s.plc.o["dry_lock"])
    s.level = 1.7; s.run(60)
    check("T4 Pumps stay blocked while locked out even at high level", not s.plc.o["km1"] and not s.plc.o["km2"])
    s.inp["lsll_dead"] = False; s.run(3)
    check("T4 Lock-out stays latched until reset is pressed", s.plc.o["dry_lock"])
    pulse(s, "reset"); s.run(40)
    check("T4 Reset clears lock-out and pumping resumes", (not s.plc.o["dry_lock"]) and (s.plc.o["km1"] or s.plc.o["km2"]))

def scen_lt_fail():
    s = Station(level=1.0); s.inflow = 12.0
    s.inp["lt_wire_break"] = True; s.run(5)
    check("T5 Level transmitter wire break raises alarm", s.plc.o["lt_fault"])
    s.run(4000)
    st1, st2 = starts(s.log, 1), starts(s.log, 2)
    check("T5 Float fallback pumps down on high-high float", len(st1) + len(st2) >= 1 and s.level < 2.4,
          f"{len(st1) + len(st2)} start(s), final level {s.level:.2f} m")

def scen_estop():
    s = Station(level=1.8); s.inflow = 10.0
    s.run(60)
    s.inp["estop_ok"] = False; s.run(2)
    check("T6 Emergency stop drops both pump commands", not s.plc.o["km1"] and not s.plc.o["km2"])

for f_ in (scen_normal, scen_storm, scen_degraded, scen_pump_fault, scen_dryrun, scen_lt_fail, scen_estop):
    f_()

# ---------------------------------------------------------------- 7-day data set
random.seed(2026)
def inflow_at(t_s):
    h = (t_s / 3600.0) % 24
    base = 8.0 * (1.0 + 0.55 * math.sin((h - 9) / 24 * 2 * math.pi) + 0.25 * math.sin((h - 19) / 12 * 2 * math.pi))
    return max(1.0, base + random.gauss(0, 0.8))

week = Station(level=0.7); week.dt = 1.0
rows = []
kwh1 = kwh2 = 0.0
storm = (3 * 86400 + 14 * 3600, 3 * 86400 + 16 * 3600)   # one 2 h storm on day 4
fault_win = (5 * 86400 + 2 * 3600, 5 * 86400 + 2 * 3600 + 900)   # pump-2 thermal event on day 6
for sec in range(7 * 86400):
    base_in = inflow_at(sec) if sec % 60 == 0 else week.inflow
    if storm[0] <= sec < storm[1]: base_in = max(base_in, 50.0 + random.gauss(0, 3)) if sec % 60 == 0 else week.inflow
    week.inflow = base_in
    week.inp["p2_therm"] = not (fault_win[0] <= sec < fault_win[1])
    if sec == fault_win[1] + 60: week.inp["reset"] = True
    elif sec == fault_win[1] + 62: week.inp["reset"] = False
    r1, r2 = week.step()
    if r1: kwh1 += P_ELEC / 3600.0
    if r2: kwh2 += P_ELEC / 3600.0
    if sec % 60 == 0:
        o = week.plc.o
        rows.append([sec // 60, f"{week.level:.3f}", f"{week.inflow:.1f}", int(r1), int(r2),
                     f"{kwh1:.3f}", f"{kwh2:.3f}", int(o["hh"]), int(o["p1_fault"]), int(o["p2_fault"])])

csv_path = os.path.join(HERE, "..", "04_documents", "simulated_week.csv")
with open(csv_path, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["minute", "level_m", "inflow_lps", "pump1_running", "pump2_running", "pump1_kwh_cum", "pump2_kwh_cum",
                "hh_alarm", "pump1_fault", "pump2_fault"])
    w.writerows(rows)

run1 = sum(r[3] for r in rows) / 60.0
run2 = sum(r[4] for r in rows) / 60.0
st1 = sum(1 for k in range(1, len(rows)) if rows[k][3] and not rows[k - 1][3])
st2 = sum(1 for k in range(1, len(rows)) if rows[k][4] and not rows[k - 1][4])
check("T7 7-day run: no overflow (level below inlet invert 2.80 m)", max(float(r[1]) for r in rows) < 2.8,
      f"max level {max(float(r[1]) for r in rows):.2f} m")
check("T7 7-day run: runtime shared between pumps within 30 %", abs(run1 - run2) / max(run1, run2) < 0.30,
      f"P1 {run1:.1f} h, P2 {run2:.1f} h")
summary = dict(run1=run1, run2=run2, st1=st1, st2=st2, kwh1=kwh1, kwh2=kwh2)

# ---------------------------------------------------------------- report
lines = ["# Test Results - logic model of PumpStation.st", "",
         "Generated by `scripts/simulate.py`. The model is a Python re-implementation of the control logic plus a simple",
         "wet-well model (4 m2 plan area, 25 L/s per pump). It checks the control sequence and setpoints. It does **not**",
         "replace testing the `.st` file on OpenPLC / CODESYS, and it is not a site FAT.", "",
         "| Test | Result | Detail |", "|---|---|---|"]
for n, ok, d in results:
    lines.append(f"| {n} | {'PASS' if ok else 'FAIL'} | {d} |")
lines += ["", "## 7-day simulated data set (`simulated_week.csv`)", "",
          "All values are SIMULATED (synthetic inflow pattern, one storm on day 4, one pump-2 thermal trip on day 6).",
          "", "| Item | Pump 1 | Pump 2 |", "|---|---|---|",
          f"| Run hours | {run1:.1f} | {run2:.1f} |", f"| Starts | {st1} | {st2} |",
          f"| Energy (kWh) | {kwh1:.1f} | {kwh2:.1f} |"]
open(os.path.join(HERE, "..", "04_documents", "Test_Results.md"), "w").write("\n".join(lines) + "\n")
import json
json.dump(summary, open(os.path.join(HERE, "_week_summary.json"), "w"))
for n, ok, d in results:
    print("PASS" if ok else "FAIL", "-", n, "|", d)
print(summary)
