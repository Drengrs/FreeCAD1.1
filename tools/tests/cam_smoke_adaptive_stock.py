#!/usr/bin/env python3
"""CAMX smoke test for Adaptive stock handling.

Run with:
  FreeCADCmd -c tools/tests/cam_smoke_adaptive_stock.py

This script:
- Creates a simple box as workpiece.
- Creates a Job and Adaptive operation using default settings.
- Forces a recompute and verifies that a toolpath is generated and reaches the
  expected final depth.

NOTE: This is a basic sanity check. It does not yet numerically verify that
link moves avoid holes in the stock; that can be added later with geometry
checks on obj.Path commands.
"""

import sys
import math

import FreeCAD
import Path
import Path.Main.Job as PathJob
import Path.Tool.Controller as PathToolController
import Path.Op.Adaptive as OpAdaptive


def expect(cond, msg):
    if not cond:
        print(f"[FAIL] {msg}")
        sys.exit(2)
    print(f"[OK] {msg}")


def make_box(doc, name, l=50, w=50, h=10):
    box = doc.addObject("Part::Box", name)
    box.Length = l
    box.Width = w
    box.Height = h
    box.Placement.Base.z = 0
    return box


def create_job(doc, bases):
    job = PathJob.Create("Job", bases)
    # Ensure a tool controller exists
    tc = PathToolController.Create()
    job.Proxy.addToolController(tc)
    doc.recompute()
    return job


def add_adaptive(job, step_down="3 mm"):
    op = OpAdaptive.Create("Adaptive", parentJob=job)
    op.OperationType = "Clearing"
    op.Side = "Inside"
    op.Tolerance = 0.1
    op.StepOver = 20
    op.LiftDistance = "1 mm"
    op.HelixAngle = 5
    op.HelixConeAngle = 0
    op.HelixDiameterLimit = 0.0
    op.UseOutline = False
    op.ModelAwareExperiment = False
    # Depths: top=10, bottom=0 for the default box
    op.StartDepth = "10 mm"
    op.FinalDepth = "0 mm"
    op.StepDown = step_down
    op.ClearanceHeight = "15 mm"
    op.SafeHeight = "12 mm"
    print(
        f"[INFO] Adaptive depths set: StartDepth={op.StartDepth}, FinalDepth={op.FinalDepth}, StepDown={op.StepDown}, Clearance={op.ClearanceHeight}, Safe={op.SafeHeight}"
    )
    return op


def z_values_from_path(path):
    z = []
    if path is None:
        return z
    for cmd in path.Commands:
        if "Z" in cmd.Parameters:
            z.append(float(cmd.Parameters["Z"]))
    return z


def main():
    print("[INFO] CAMX Adaptive stock smoke test starting")

    print(f"[DEBUG] Using Adaptive module from: {OpAdaptive.__file__}")
    doc = FreeCAD.newDocument("CAMX_AdaptiveSmoke")
    box = make_box(doc, "Workpiece", 50, 50, 10)
    print("[INFO] Created workpiece box 50x50x10mm at Z=0")
    doc.recompute()

    job = create_job(doc, [box])
    print(f"[INFO] Created Job '{job.Name}' with default ToolController")

    op = add_adaptive(job)
    print(f"[INFO] Created Adaptive op '{op.Name}' (StartDepth={op.StartDepth}, FinalDepth={op.FinalDepth}, StepDown={op.StepDown})")
    doc.recompute()

    expect(hasattr(op, "Path"), "Adaptive op has Path attribute")
    z = z_values_from_path(op.Path)
    print(f"[INFO] Adaptive path has {len(z)} Z moves; minZ={min(z) if z else 'n/a'}, maxZ={max(z) if z else 'n/a'}")
    expect(len(z) > 0, "Adaptive path contains Z motions")
    expect(abs(min(z) - 0.0) < 1e-3, "Adaptive path reaches final depth (0.0 mm)")

    print("[PASS] CAMX adaptive stock smoke test")
    FreeCAD.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
