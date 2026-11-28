(*****************************************************************************
  Water / Sewage Pumping Station - PLC program (IEC 61131-3 Structured Text)
  Duty / alternate pump control, 2 pumps, DOL starters

  Written to be vendor neutral (OpenPLC, CODESYS and similar runtimes).
  Addresses follow the I/O list in 01_design_calcs/Pump_Station_Design_Calcs.xlsx.
  Setpoints (SP_*) come from the Calculations sheet, section E.

  NOT commissioned on real hardware. Test in a simulator first.
*****************************************************************************)

(* ------------------------------------------------------------------------
   FB_PumpControl : one instance per pump (same logic for pump 1 and pump 2)
   ------------------------------------------------------------------------ *)
FUNCTION_BLOCK FB_PumpControl
  VAR_INPUT
    sel_auto     : BOOL;   (* selector in AUTO *)
    sel_hand     : BOOL;   (* selector in HAND *)
    demand       : BOOL;   (* run request from the sequencer (AUTO only) *)
    mpcb_ok      : BOOL;   (* MPCB closed / not tripped *)
    therm_ok     : BOOL;   (* motor thermal + seal-leak healthy *)
    interlock_ok : BOOL;   (* e-stop, phase relay, dry-run lock-out all healthy *)
    contactor_fb : BOOL;   (* contactor auxiliary feedback *)
    fault_reset  : BOOL;   (* reset push button *)
  END_VAR
  VAR_OUTPUT
    cmd      : BOOL;       (* contactor coil command *)
    running  : BOOL;       (* command and feedback agree *)
    avail    : BOOL;       (* available for AUTO duty *)
    fault    : BOOL;       (* any fault (latched or tripped) *)
  END_VAR
  VAR
    t_therm  : TON;
    t_sfail  : TON;
    t_stuck  : TON;
    t_minoff : TON;
    t_minrun : TON;
    rst_edge : R_TRIG;
    fl_therm : BOOL;
    fl_start : BOOL;
    fl_stuck : BOOL;
    latched  : BOOL;
    selected : BOOL;
    ok_base  : BOOL;
    want     : BOOL;
  END_VAR

  rst_edge(CLK := fault_reset);

  (* ---- fault detection ---- *)
  t_therm(IN := NOT therm_ok, PT := T#2s);
  t_sfail(IN := cmd AND (NOT contactor_fb), PT := T#3s);   (* did not pull in *)
  t_stuck(IN := contactor_fb AND (NOT cmd), PT := T#3s);   (* did not drop out *)
  IF t_therm.Q THEN fl_therm := TRUE; END_IF;
  IF t_sfail.Q THEN fl_start := TRUE; END_IF;
  IF t_stuck.Q THEN fl_stuck := TRUE; END_IF;

  IF rst_edge.Q THEN
    IF therm_ok THEN
      fl_therm := FALSE;
    END_IF;
    fl_start := FALSE;
    fl_stuck := FALSE;
  END_IF;

  latched  := fl_therm OR fl_start OR fl_stuck;
  selected := sel_auto OR sel_hand;
  ok_base  := selected AND mpcb_ok AND (NOT latched) AND interlock_ok;
  avail    := ok_base AND sel_auto AND (NOT sel_hand);
  fault    := latched OR (selected AND (NOT mpcb_ok));

  (* ---- run command with minimum off / run times ---- *)
  want := (sel_auto AND (NOT sel_hand) AND demand) OR (sel_hand AND (NOT sel_auto));
  t_minoff(IN := NOT cmd, PT := T#30s);   (* restart inhibit, also staggers power-up *)
  t_minrun(IN := cmd,     PT := T#15s);   (* avoid very short runs *)

  IF NOT ok_base THEN
    cmd := FALSE;
  ELSIF want THEN
    IF cmd OR t_minoff.Q OR sel_hand THEN
      cmd := TRUE;
    END_IF;
  ELSE
    IF t_minrun.Q OR (NOT sel_auto) THEN
      cmd := FALSE;
    END_IF;
  END_IF;

  running := cmd AND contactor_fb;
END_FUNCTION_BLOCK


(* ------------------------------------------------------------------------
   Main program
   ------------------------------------------------------------------------ *)
PROGRAM PumpStation
  VAR
    (* ---- digital inputs (24 V DC) ---- *)
    i_estop_ok  AT %IX0.0 : BOOL;
    i_p1_mpcb   AT %IX0.1 : BOOL;
    i_p1_fb     AT %IX0.2 : BOOL;
    i_p1_hand   AT %IX0.3 : BOOL;
    i_p1_auto   AT %IX0.4 : BOOL;
    i_p2_mpcb   AT %IX0.5 : BOOL;
    i_p2_fb     AT %IX0.6 : BOOL;
    i_p2_hand   AT %IX0.7 : BOOL;
    i_p2_auto   AT %IX1.0 : BOOL;
    i_p1_therm  AT %IX1.1 : BOOL;
    i_p2_therm  AT %IX1.2 : BOOL;
    i_lsll      AT %IX1.3 : BOOL;
    i_lshh      AT %IX1.4 : BOOL;
    i_phase_ok  AT %IX1.5 : BOOL;
    i_ack       AT %IX1.6 : BOOL;
    i_reset     AT %IX1.7 : BOOL;
    (* ---- analog inputs (4-20 mA, raw counts) ---- *)
    i_lt_raw    AT %IW0 : INT;
    i_pt_raw    AT %IW1 : INT;
    (* ---- outputs ---- *)
    q_km1          AT %QX0.0 : BOOL;
    q_km2          AT %QX0.1 : BOOL;
    q_h1_p1_run    AT %QX0.2 : BOOL;
    q_h2_p1_fault  AT %QX0.3 : BOOL;
    q_h3_p2_run    AT %QX0.4 : BOOL;
    q_h4_p2_fault  AT %QX0.5 : BOOL;
    q_h5_hh        AT %QX0.6 : BOOL;
    q_h6_dry       AT %QX0.7 : BOOL;
    q_h7_hooter    AT %QX1.0 : BOOL;
    q_h8_beacon    AT %QX1.1 : BOOL;
  END_VAR

  VAR CONSTANT
    (* level setpoints in metres above wet well floor (Calculations sheet, section E) *)
    SP_LL        : REAL := 0.30;   (* low-low / dry-run *)
    SP_STOP      : REAL := 0.60;   (* normal stop *)
    SP_LEAD      : REAL := 1.54;   (* lead pump start *)
    SP_LAG       : REAL := 1.84;   (* lag pump start *)
    SP_LAG_STOP  : REAL := 1.10;   (* lag pump stop *)
    SP_HH        : REAL := 2.14;   (* high-high alarm *)
    SP_PRESS_MIN : REAL := 0.5;    (* bar, low discharge pressure warning *)
    LT_RANGE     : REAL := 5.0;    (* m, 0-5 m transmitter *)
    PT_RANGE     : REAL := 6.0;    (* bar, 0-6 bar transmitter *)
    (* analog scaling: 4 mA / 20 mA raw counts - adjust to the chosen PLC module *)
    RAW_4MA      : REAL := 5530.0;
    RAW_20MA     : REAL := 27648.0;
    RAW_FAIL_LO  : INT  := 4977;   (* below about 3.6 mA = wire break *)
    RAW_FAIL_HI  : INT  := 29030;  (* above about 21 mA = over-range *)
    SCANS_PER_S  : INT  := 50;     (* task interval 20 ms *)
  END_VAR

  VAR
    p1 : FB_PumpControl;
    p2 : FB_PumpControl;

    level_m     : REAL := 0.0;
    press_bar   : REAL := 0.0;
    lt_ok       : BOOL;

    t_lead_on   : TON;
    t_lag_on    : TON;
    t_lag_dly   : TON;
    t_hh_on     : TON;
    t_fb_run    : TON;
    t_lowp      : TON;
    rt_lshh     : R_TRIG;
    rt_reset    : R_TRIG;
    ft_lead     : F_TRIG;

    lead_call   : BOOL;
    lag_call    : BOOL;
    fb_run      : BOOL;
    lead_p1     : BOOL := TRUE;
    dem_p1      : BOOL;
    dem_p2      : BOOL;

    dry_run     : BOOL;
    dry_lock    : BOOL;
    interlock_ok: BOOL;
    low_press_alm : BOOL;

    alm         : ARRAY[1..8] OF BOOL;
    ack_d       : ARRAY[1..8] OF BOOL;
    unack       : BOOL;
    k           : INT;

    t_blk_on    : TON;
    t_blk_off   : TON;
    blink       : BOOL;

    scan_cnt    : INT;
    p1_started  : R_TRIG;
    p2_started  : R_TRIG;
  END_VAR

  VAR RETAIN
    p1_run_s    : DINT;
    p2_run_s    : DINT;
    p1_starts   : DINT;
    p2_starts   : DINT;
  END_VAR

  (* ===== 1. analog scaling ===== *)
  lt_ok := (i_lt_raw >= RAW_FAIL_LO) AND (i_lt_raw <= RAW_FAIL_HI);
  IF lt_ok THEN
    level_m := (INT_TO_REAL(i_lt_raw) - RAW_4MA) / (RAW_20MA - RAW_4MA) * LT_RANGE;
    IF level_m < 0.0 THEN
      level_m := 0.0;
    END_IF;
  END_IF;
  press_bar := (INT_TO_REAL(i_pt_raw) - RAW_4MA) / (RAW_20MA - RAW_4MA) * PT_RANGE;
  IF press_bar < 0.0 THEN
    press_bar := 0.0;
  END_IF;

  (* ===== 2. interlocks ===== *)
  rt_reset(CLK := i_reset);
  (* float LSLL open also counts as dry-run: a cut wire fails safe *)
  dry_run := (NOT i_lsll) OR (lt_ok AND (level_m < SP_LL));
  IF dry_run THEN
    dry_lock := TRUE;
  END_IF;
  IF rt_reset.Q AND (NOT dry_run) THEN
    dry_lock := FALSE;
  END_IF;
  interlock_ok := i_estop_ok AND i_phase_ok AND (NOT dry_lock);

  (* ===== 3. level demand with hysteresis ===== *)
  t_lead_on(IN := lt_ok AND (level_m >= SP_LEAD), PT := T#3s);
  t_lag_on(IN := lt_ok AND (level_m >= SP_LAG), PT := T#3s);
  t_hh_on(IN := (lt_ok AND (level_m >= SP_HH)) OR i_lshh, PT := T#2s);
  rt_lshh(CLK := i_lshh);
  t_fb_run(IN := fb_run, PT := T#4m);

  IF lt_ok THEN
    fb_run := FALSE;
    IF t_lead_on.Q THEN lead_call := TRUE; END_IF;
    IF level_m <= SP_STOP THEN lead_call := FALSE; END_IF;
    IF t_lag_on.Q THEN lag_call := TRUE; END_IF;
    IF level_m <= SP_LAG_STOP THEN lag_call := FALSE; END_IF;
  ELSE
    (* transmitter failed: timed pump-down triggered by the high-high float *)
    IF rt_lshh.Q THEN fb_run := TRUE; END_IF;
    IF t_fb_run.Q THEN fb_run := FALSE; END_IF;
    lead_call := fb_run;
    lag_call  := fb_run AND i_lshh;
  END_IF;

  (* ===== 4. duty / alternate selection ===== *)
  IF lead_p1 AND (NOT p1.avail) AND p2.avail THEN
    lead_p1 := FALSE;
  ELSIF (NOT lead_p1) AND (NOT p2.avail) AND p1.avail THEN
    lead_p1 := TRUE;
  END_IF;

  ft_lead(CLK := lead_call);          (* end of a pumping cycle *)
  IF ft_lead.Q THEN
    lead_p1 := NOT lead_p1;           (* alternate; corrected above if unavailable *)
  END_IF;

  t_lag_dly(IN := lag_call AND lead_call, PT := T#5s);   (* stagger lag start *)
  dem_p1 := (lead_p1 AND lead_call) OR ((NOT lead_p1) AND t_lag_dly.Q);
  dem_p2 := ((NOT lead_p1) AND lead_call) OR (lead_p1 AND t_lag_dly.Q);

  (* ===== 5. pump control ===== *)
  p1(sel_auto := i_p1_auto, sel_hand := i_p1_hand, demand := dem_p1,
     mpcb_ok := i_p1_mpcb, therm_ok := i_p1_therm, interlock_ok := interlock_ok,
     contactor_fb := i_p1_fb, fault_reset := i_reset);
  p2(sel_auto := i_p2_auto, sel_hand := i_p2_hand, demand := dem_p2,
     mpcb_ok := i_p2_mpcb, therm_ok := i_p2_therm, interlock_ok := interlock_ok,
     contactor_fb := i_p2_fb, fault_reset := i_reset);

  (* ===== 6. alarms, acknowledge, hooter ===== *)
  t_lowp(IN := (p1.running OR p2.running) AND (press_bar < SP_PRESS_MIN), PT := T#20s);
  low_press_alm := t_lowp.Q;

  alm[1] := t_hh_on.Q;          (* high-high level *)
  alm[2] := dry_lock;           (* dry-run lock-out *)
  alm[3] := p1.fault;
  alm[4] := p2.fault;
  alm[5] := NOT lt_ok;          (* level transmitter fault *)
  alm[6] := NOT i_phase_ok;
  alm[7] := NOT i_estop_ok;
  alm[8] := low_press_alm;

  unack := FALSE;
  FOR k := 1 TO 8 DO
    IF NOT alm[k] THEN
      ack_d[k] := FALSE;
    ELSIF i_ack THEN
      ack_d[k] := TRUE;
    END_IF;
    IF alm[k] AND (NOT ack_d[k]) THEN
      unack := TRUE;
    END_IF;
  END_FOR;

  (* 1 Hz flasher for unacknowledged alarm lamps *)
  t_blk_on(IN := NOT blink, PT := T#500ms);
  t_blk_off(IN := blink, PT := T#500ms);
  IF t_blk_on.Q THEN
    blink := TRUE;
  ELSIF t_blk_off.Q THEN
    blink := FALSE;
  END_IF;

  (* ===== 7. outputs ===== *)
  q_km1         := p1.cmd;
  q_km2         := p2.cmd;
  q_h1_p1_run   := p1.running;
  q_h2_p1_fault := alm[3] AND (ack_d[3] OR blink);
  q_h3_p2_run   := p2.running;
  q_h4_p2_fault := alm[4] AND (ack_d[4] OR blink);
  q_h5_hh       := alm[1] AND (ack_d[1] OR blink);
  q_h6_dry      := alm[2] AND (ack_d[2] OR blink);
  q_h7_hooter   := unack;
  q_h8_beacon   := alm[1];

  (* ===== 8. run-hour and start counters (for later analysis) ===== *)
  p1_started(CLK := p1.running);
  p2_started(CLK := p2.running);
  IF p1_started.Q THEN p1_starts := p1_starts + 1; END_IF;
  IF p2_started.Q THEN p2_starts := p2_starts + 1; END_IF;

  scan_cnt := scan_cnt + 1;
  IF scan_cnt >= SCANS_PER_S THEN
    scan_cnt := 0;
    IF p1.running THEN p1_run_s := p1_run_s + 1; END_IF;
    IF p2.running THEN p2_run_s := p2_run_s + 1; END_IF;
  END_IF;
END_PROGRAM


CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK task0(INTERVAL := T#20ms, PRIORITY := 0);
    PROGRAM instance0 WITH task0 : PumpStation;
  END_RESOURCE
END_CONFIGURATION
