"""Single source of truth for the PLC I/O list.

Used by build_excel.py (I/O list sheet), build_drawings.py (wiring drawings)
and check_st_vs_io.py (cross-check against the PLC program), so the
documents, drawings and code cannot drift apart.
"""

# (sl, tag, plc_var, iec_addr, description, field_device, normal_state, terminal, cable)
DI = [
    (1,  "S0",     "i_estop_ok", "%IX0.0", "Emergency stop - healthy",                  "E-stop PB, NC contact (door mounted)",      "1 = healthy", "X2:1",  "Panel"),
    (2,  "Q11",    "i_p1_mpcb",  "%IX0.1", "Pump-1 MPCB ON / not tripped",              "MPCB-1 aux. contact (closed when ON)",       "1 = ON",      "X2:2",  "Panel"),
    (3,  "KM1",    "i_p1_fb",    "%IX0.2", "Pump-1 contactor feedback",                 "KM1 aux. NO contact",                        "1 = closed",  "X2:3",  "Panel"),
    (4,  "S1",     "i_p1_hand",  "%IX0.3", "Pump-1 selector in HAND",                   "HAND-OFF-AUTO selector, HAND contact",       "1 = HAND",    "X2:4",  "Panel"),
    (5,  "S1",     "i_p1_auto",  "%IX0.4", "Pump-1 selector in AUTO",                   "HAND-OFF-AUTO selector, AUTO contact",       "1 = AUTO",    "X2:5",  "Panel"),
    (6,  "Q12",    "i_p2_mpcb",  "%IX0.5", "Pump-2 MPCB ON / not tripped",              "MPCB-2 aux. contact (closed when ON)",       "1 = ON",      "X2:6",  "Panel"),
    (7,  "KM2",    "i_p2_fb",    "%IX0.6", "Pump-2 contactor feedback",                 "KM2 aux. NO contact",                        "1 = closed",  "X2:7",  "Panel"),
    (8,  "S2",     "i_p2_hand",  "%IX0.7", "Pump-2 selector in HAND",                   "HAND-OFF-AUTO selector, HAND contact",       "1 = HAND",    "X2:8",  "Panel"),
    (9,  "S2",     "i_p2_auto",  "%IX1.0", "Pump-2 selector in AUTO",                   "HAND-OFF-AUTO selector, AUTO contact",       "1 = AUTO",    "X2:9",  "Panel"),
    (10, "P1-TS",  "i_p1_therm", "%IX1.1", "Pump-1 motor thermal + seal-leak healthy",  "Pump built-in thermal switch / seal probe (NC)", "1 = healthy", "X2:10", "C04"),
    (11, "P2-TS",  "i_p2_therm", "%IX1.2", "Pump-2 motor thermal + seal-leak healthy",  "Pump built-in thermal switch / seal probe (NC)", "1 = healthy", "X2:11", "C05"),
    (12, "LSLL",   "i_lsll",     "%IX1.3", "Wet well level low-low (dry-run) float",    "Float switch, closes when liquid above LL",  "1 = liquid above LL", "X2:12", "C07"),
    (13, "LSHH",   "i_lshh",     "%IX1.4", "Wet well level high-high float",            "Float switch, closes when liquid above HH",  "0 = normal",  "X2:13", "C08"),
    (14, "K0",     "i_phase_ok", "%IX1.5", "Mains phase failure / sequence relay healthy", "Phase monitoring relay, contact 15-18",     "1 = healthy", "X2:14", "Panel"),
    (15, "S3",     "i_ack",      "%IX1.6", "Alarm acknowledge / hooter silence",        "Push button, NO (door mounted)",             "0 = released","X2:15", "Panel"),
    (16, "S4",     "i_reset",    "%IX1.7", "Fault reset / dry-run lock-out reset",      "Push button, NO (door mounted)",             "0 = released","X2:16", "Panel"),
]

DO = [
    (1,  "KM1",  "q_km1",          "%QX0.0", "Pump-1 contactor coil",          "Contactor KM1 coil, 230 V AC (via E-stop S0)", "Relay, 230 V AC group", "X3:1", "Panel"),
    (2,  "KM2",  "q_km2",          "%QX0.1", "Pump-2 contactor coil",          "Contactor KM2 coil, 230 V AC (via E-stop S0)", "Relay, 230 V AC group", "X3:2", "Panel"),
    (3,  "H1",   "q_h1_p1_run",    "%QX0.2", "Pump-1 RUN lamp (green)",        "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:3", "Panel"),
    (4,  "H2",   "q_h2_p1_fault",  "%QX0.3", "Pump-1 FAULT lamp (red)",        "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:4", "Panel"),
    (5,  "H3",   "q_h3_p2_run",    "%QX0.4", "Pump-2 RUN lamp (green)",        "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:5", "Panel"),
    (6,  "H4",   "q_h4_p2_fault",  "%QX0.5", "Pump-2 FAULT lamp (red)",        "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:6", "Panel"),
    (7,  "H5",   "q_h5_hh",        "%QX0.6", "HIGH-HIGH level lamp (amber)",   "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:7", "Panel"),
    (8,  "H6",   "q_h6_dry",       "%QX0.7", "DRY-RUN lock-out lamp (amber)",  "LED pilot lamp 24 V DC",                       "Relay, 24 V DC group", "X3:8", "Panel"),
    (9,  "H7",   "q_h7_hooter",    "%QX1.0", "Alarm hooter",                   "Hooter 24 V DC",                               "Relay, 24 V DC group", "X3:9", "C10"),
    (10, "H8",   "q_h8_beacon",    "%QX1.1", "High-high beacon (outdoor)",     "Beacon 24 V DC",                               "Relay, 24 V DC group", "X3:10","C10"),
]

AI = [
    (1, "LT01", "i_lt_raw", "%IW0", "Wet well level (0-5 m)",         "Submersible level transmitter, 2-wire 4-20 mA", "4-20 mA", "X4:1/2", "C06"),
    (2, "PT01", "i_pt_raw", "%IW1", "Pump discharge pressure (0-6 bar)", "Pressure transmitter, 2-wire 4-20 mA",        "4-20 mA", "X4:3/4", "C09"),
]
