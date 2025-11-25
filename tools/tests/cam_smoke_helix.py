#!/usr/bin/env python3
"""CAMX smoke test for Helix operation (epsilon guards).

Run with:
  FreeCADCmd -c tools/tests/cam_smoke_helix.py

This script:
- Creates a job.
- Creates a Helix operation.
- Configures it to target a circle where diameter matches tool diameter.
- Verifies that the generated path falls back to a center plunge (G1) instead of G2/G3.
"""

import sys
import FreeCAD
import Part
import Path
import Path.Main.Job as PathJob
import Path.Tool.Controller as PathToolController
import Path.Op.Helix as OpHelix

def expect(cond, msg):
    if not cond:
        print(f"[FAIL] {msg}")
        sys.exit(2)
    print(f"[OK] {msg}")

def create_job(doc):
    # Create a dummy base object just so Job is happy, though we might add Helix op directly to edges
    box = doc.addObject("Part::Box", "Workpiece")
    box.Length = 50
    box.Width = 50
    box.Height = 10
    doc.recompute()
    
    job = PathJob.Create("Job", [box])
    tc = PathToolController.Create()
    # Set tool diameter to 5.0
    tc.Tool.Diameter = 5.0
    job.Proxy.addToolController(tc)
    doc.recompute()
    return job

def add_helix(job, hole_diameter, tool_diameter):
    # Create a circle edge for the hole
    # Center at 10,10, Z=10 (top of box)
    circle_name = "HoleCircle"
    circle = FreeCAD.ActiveDocument.addObject("Part::Feature", circle_name)
    circle.Shape = Part.makeCircle(hole_diameter / 2.0, FreeCAD.Vector(10, 10, 10), FreeCAD.Vector(0,0,1), 0, 360)
    
    op = OpHelix.Create("Helix", parentJob=job)
    
    # Add the circle edge to the operation Base
    # Format: (object, (subelement_name,))
    # Note: Part::Feature typically has 'Edge1' as subelement
    op.Base = (circle, ("Edge1",))
    
    op.StartDepth = "10 mm"
    op.FinalDepth = "0 mm"
    op.StepDown = "2 mm"
    op.StartRadius = "0 mm" # Inner radius offset
    op.OffsetExtra = "0 mm"
    
    # Ensure tool controller matches request
    job.ToolController.Tool.Diameter = tool_diameter
    op.ToolController = job.ToolController
    
    return op

def check_path_for_arcs(path):
    has_g2_g3 = False
    for cmd in path.Commands:
        if cmd.Name in ["G2", "G3"]:
            has_g2_g3 = True
            break
    return has_g2_g3

def main():
    print("[INFO] CAMX Helix smoke test starting")
    doc = FreeCAD.newDocument("CAMX_HelixSmoke")
    job = create_job(doc)
    
    print("[INFO] Test Case 1: Hole diameter exactly equals tool diameter (5.0mm)")
    # Tool D = 5.0. Hole D = 5.0. Expect PLUNGE (No G2/G3)
    op1 = add_helix(job, 5.0, 5.0)
    doc.recompute()
    
    if not op1.Path:
        print("[FAIL] Op1 Path not generated")
        sys.exit(2)
        
    has_arcs = check_path_for_arcs(op1.Path)
    if has_arcs:
        print(f"[FAIL] Op1 generated Arcs (G2/G3) but expected Plunge fallback for exact fit.")
        # Dump commands
        # for c in op1.Path.Commands: print(c.toGCode())
        sys.exit(2)
    else:
        print("[OK] Op1 correctly fell back to Plunge (no G2/G3).")

    print("[INFO] Test Case 2: Hole diameter marginally larger (6.0mm) -> Should Helix")
    op2 = add_helix(job, 6.0, 5.0)
    op2.Label = "HelixNormal"
    doc.recompute()
    
    has_arcs_2 = check_path_for_arcs(op2.Path)
    expect(has_arcs_2, "Op2 (HelixNormal) should have G2/G3 arcs")

    print("[PASS] CAMX Helix smoke test")
    FreeCAD.closeDocument(doc.Name)

if __name__ == "__main__":
    main()
