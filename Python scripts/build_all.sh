#!/usr/bin/env bash
# Rebuilds every generated file in the project. Needs: python3, openpyxl, ezdxf, matplotlib, LibreOffice (for formula recalculation).
set -e
cd "$(dirname "$0")"
python3 build_excel.py        # 01_design_calcs/Pump_Station_Design_Calcs.xlsx
python3 simulate.py           # 04_documents/Test_Results.md + simulated_week.csv
python3 build_drawings.py     # 03_drawings/*.dxf, PDF and PNG previews
python3 check_st_vs_io.py     # I/O list and setpoints vs PLC program
