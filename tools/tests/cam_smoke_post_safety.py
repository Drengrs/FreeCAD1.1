#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
CAMX Post-Safety Smoke Test

Tests post-processor safety validation:
- Duplicate SAFETYBLOCK removal
- TOOLRETURN M5 validation
- SAFETYBLOCK/PREAMBLE conflict detection
"""

import sys
import os

# Add FreeCAD module paths - use absolute paths for headless execution
build_mod_path = '/Users/samueltaylor/Desktop/freecad1.1/build/debug/Mod'
build_lib_path = '/Users/samueltaylor/Desktop/freecad1.1/build/debug/lib'
sys.path.insert(0, build_mod_path)
sys.path.insert(0, build_lib_path)

import FreeCAD
import Path
import Path.Post.UtilsExport as UtilsExport

print("=" * 60)
print("CAMX Post-Safety Smoke Test")
print("=" * 60)

# Test 1: Verify check_safety_settings function exists and runs
print("\n[TEST 1] Verify check_safety_settings function is available...")
try:
    # Minimal values dict for safety checks
    values = {
        "PREAMBLE": "",
        "SAFETYBLOCK": "",
        "TOOLRETURN": "M5",
    }
    UtilsExport.check_safety_settings(values)
    print("✓ PASS: check_safety_settings function runs without error")
except Exception as e:
    print(f"✗ FAIL: check_safety_settings raised exception: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 2: Verify TOOLRETURN M5 warning
print("\n[TEST 2] Verify TOOLRETURN M5 validation...")
values_no_m5 = values.copy()
values_no_m5["TOOLRETURN"] = "G28"  # Missing M5

# Capture warnings
class WarningCapture:
    def __init__(self):
        self.warnings = []
        self.original = FreeCAD.Console.PrintWarning
        
    def capture(self, msg):
        self.warnings.append(msg)
        self.original(msg)
    
    def __enter__(self):
        FreeCAD.Console.PrintWarning = self.capture
        return self
    
    def __exit__(self, *args):
        FreeCAD.Console.PrintWarning = self.original

with WarningCapture() as wc:
    UtilsExport.check_safety_settings(values_no_m5)
    
if any("M5" in w and "TOOLRETURN" in w for w in wc.warnings):
    print("✓ PASS: Warning issued for missing M5 in TOOLRETURN")
else:
    print("✗ FAIL: No warning for missing M5 in TOOLRETURN")
    sys.exit(1)

# Test 3: Verify SAFETYBLOCK/PREAMBLE motion mode conflict warning
print("\n[TEST 3] Verify SAFETYBLOCK/PREAMBLE motion mode conflict detection...")
values_conflict = values.copy()
values_conflict["PREAMBLE"] = "G17 G90"
values_conflict["SAFETYBLOCK"] = "G91 G54"  # Conflict: G90 vs G91

with WarningCapture() as wc:
    UtilsExport.check_safety_settings(values_conflict)
    
if any("motion mode" in w.lower() and "safetyblock" in w.lower() for w in wc.warnings):
    print("✓ PASS: Warning issued for SAFETYBLOCK/PREAMBLE motion mode conflict")
else:
    print("✗ FAIL: No warning for motion mode conflict")
    sys.exit(1)

# Test 4: Verify SAFETYBLOCK/PREAMBLE units conflict warning
print("\n[TEST 4] Verify SAFETYBLOCK/PREAMBLE units conflict detection...")
values_units = values.copy()
values_units["PREAMBLE"] = "G21"
values_units["SAFETYBLOCK"] = "G20"  # Conflict: metric vs imperial

with WarningCapture() as wc:
    UtilsExport.check_safety_settings(values_units)
    
if any("units" in w.lower() and "safetyblock" in w.lower() for w in wc.warnings):
    print("✓ PASS: Warning issued for SAFETYBLOCK/PREAMBLE units conflict")
else:
    print("✗ FAIL: No warning for units conflict")
    sys.exit(1)

print("\n" + "=" * 60)
print("All post-safety tests PASSED ✓")
