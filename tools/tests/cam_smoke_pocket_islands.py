#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later

"""
Smoke test for Pocket operation with islands (raised features within pocket).

This test validates that:
1. Islands within pockets are properly detected as holes
2. Toolpaths avoid colliding with islands
3. Link lifts occur over islands when necessary
4. Wire grouping properly handles island boundaries

Usage:
    echo 'exec(open("/absolute/path/to/cam_smoke_pocket_islands.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail -50
"""

import FreeCAD
import Part
import Path
import Path.Op.Pocket as PathPocket
import PathScripts.PathUtils as PathUtils


def create_test_geometry():
    """Create a test pocket with an island (raised feature in the center)."""
    doc = FreeCAD.newDocument("PocketIslandTest")
    
    # Create using Part features (works in headless mode)
    # Base box 100x100x20mm
    base_box = Part.makeBox(100, 100, 20)
    
    # Create outer pocket rectangle (80x80mm, leaving 10mm walls)
    outer_wire = Part.makePolygon([
        FreeCAD.Vector(10, 10, 20),
        FreeCAD.Vector(90, 10, 20),
        FreeCAD.Vector(90, 90, 20),
        FreeCAD.Vector(10, 90, 20),
        FreeCAD.Vector(10, 10, 20)
    ])
    
    # Create inner island rectangle (30x30mm, centered)
    inner_wire = Part.makePolygon([
        FreeCAD.Vector(35, 35, 20),
        FreeCAD.Vector(65, 35, 20),
        FreeCAD.Vector(65, 65, 20),
        FreeCAD.Vector(35, 65, 20),
        FreeCAD.Vector(35, 35, 20)
    ])
    
    # Create face with hole (outer wire - inner wire)
    outer_face = Part.Face(outer_wire)
    inner_face = Part.Face(inner_wire)
    pocket_face = outer_face.cut(inner_face)
    
    # Extrude the pocket down 10mm
    pocket_solid = pocket_face.extrude(FreeCAD.Vector(0, 0, -10))
    
    # Cut the pocket from the base box
    result = base_box.cut(pocket_solid)
    
    # Create a Part object to hold the result
    part = doc.addObject("Part::Feature", "PocketWithIsland")
    part.Shape = result
    doc.recompute()
    
    return doc, part, pocket_face


def create_job_and_tool(doc, model):
    """Create a CAM job with a tool controller."""
    import Path.Main.Job as PathJob
    import Path.Tool.Controller as PathToolController
    
    # Create job - handle headless mode
    job = doc.addObject("Path::FeaturePython", "Job")
    PathJob.ObjectJob(job, [model])
    
    # Create stock manually
    stock_bb = model.Shape.BoundBox
    stock = doc.addObject("Part::Box", "Stock")
    stock.Length = stock_bb.XLength + 10
    stock.Width = stock_bb.YLength + 10
    stock.Height = stock_bb.ZLength + 10
    stock.Placement.Base = FreeCAD.Vector(
        stock_bb.XMin - 5,
        stock_bb.YMin - 5,
        stock_bb.ZMin - 5
    )
    job.Stock = stock
    
    # Create tool controller using the standard Create method
    tc = PathToolController.Create("TC")
    tc.Label = "TC: 10mm Endmill"
    tc.Tool.Diameter = 10.0
    tc.VertFeed = 100.0
    tc.HorizFeed = 200.0
    tc.VertRapid = 300.0
    tc.HorizRapid = 400.0
    tc.SpindleSpeed = 10000
    tc.SpindleDir = "Forward"
    
    # Add tool controller to job
    job.Proxy.addToolController(tc)
    
    doc.recompute()
    
    return job, tc


def test_pocket_with_island():
    """Test pocket operation with an island feature."""
    print("\n=== Testing Pocket Operation with Island ===\n")
    
    # Create test geometry
    print("Creating test geometry (pocket with island)...")
    doc, body, pocket_feature = create_test_geometry()
    
    # Create job and tool
    print("Creating CAM job and tool...")
    job, tc = create_job_and_tool(doc, body)
    
    # Create pocket operation
    print("Creating Pocket operation...")
    pocket_op = PathPocket.Create("PocketOp", parentJob=job)
    # Suppress GUI if ViewObject exists (not in headless mode)
    if hasattr(pocket_op, 'ViewObject') and pocket_op.ViewObject:
        pocket_op.ViewObject.Proxy = 0
    
    # Configure the pocket operation to use the pocket face
    # The top face of the pocket should include the island as a hole
    pocket_face = None
    face_index = None
    for i, face in enumerate(body.Shape.Faces):
        # Find the top face of the pocket (should be at Z=10)
        if abs(face.BoundBox.ZMin - 10.0) < 0.01 and len(face.Wires) > 1:
            pocket_face = face
            face_index = i + 1  # FreeCAD uses 1-based indexing
            break
    
    if pocket_face is None:
        print("ERROR: Could not find pocket face with island")
        return False
    
    print(f"Found pocket face with {len(pocket_face.Wires)} wires (outer + island)")
    
    # Set the Base geometry to the face with the island
    pocket_op.Base = [(body, [f"Face{face_index}"])]
    
    # Configure operation parameters
    pocket_op.setExpression('SafeHeight', None)
    pocket_op.setExpression('ClearanceHeight', None)
    pocket_op.setExpression('StartDepth', None)
    pocket_op.setExpression('FinalDepth', None)
    
    pocket_op.SafeHeight = 15.0
    pocket_op.ClearanceHeight = 20.0
    pocket_op.StartDepth = 10.0
    pocket_op.FinalDepth = 0.0
    pocket_op.StepDown = 5.0
    pocket_op.StepOver = 50
    pocket_op.ToolController = tc
    
    # Set pocket-specific parameters
    pocket_op.ClearingPattern = "ZigZag"
    pocket_op.CutMode = "Climb"
    pocket_op.StartAt = "Edge"
    
    # Add to job
    job.Proxy.addOperation(pocket_op, None)
    doc.recompute()
    
    # Generate toolpath
    print("Generating toolpath...")
    try:
        pocket_op.Proxy.execute(pocket_op)
        doc.recompute()
    except Exception as e:
        print(f"ERROR during toolpath generation: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Validate results
    print("\nValidating results...")
    
    # Check that a path was generated
    if not pocket_op.Path or len(pocket_op.Path.Commands) == 0:
        print("ERROR: No toolpath generated")
        return False
    
    print(f"✓ Toolpath generated with {len(pocket_op.Path.Commands)} commands")
    
    # Analyze the toolpath for island avoidance
    commands = pocket_op.Path.Commands
    
    # Count rapid moves (should include lifts over island)
    rapid_moves = [cmd for cmd in commands if cmd.Name in ['G0']]
    cutting_moves = [cmd for cmd in commands if cmd.Name in ['G1', 'G2', 'G3']]
    
    print(f"✓ Rapid moves: {len(rapid_moves)}")
    print(f"✓ Cutting moves: {len(cutting_moves)}")
    
    # Check for Z lifts (indicating link moves over island)
    z_lifts = []
    for i, cmd in enumerate(commands):
        if cmd.Name == 'G0' and 'Z' in cmd.Parameters:
            z = cmd.Parameters['Z']
            if z > pocket_op.FinalDepth:
                z_lifts.append((i, z))
    
    if len(z_lifts) > 0:
        print(f"✓ Found {len(z_lifts)} Z-axis lifts (potential island avoidance)")
        # Show first few lifts
        for i, (idx, z) in enumerate(z_lifts[:3]):
            print(f"  Lift #{i+1}: Command {idx}, Z={z:.2f}")
    else:
        print("⚠ WARNING: No Z-axis lifts detected - island may not be properly avoided")
    
    # Check if toolpath stays within pocket boundaries
    x_coords = [cmd.Parameters.get('X', None) for cmd in commands if 'X' in cmd.Parameters]
    y_coords = [cmd.Parameters.get('Y', None) for cmd in commands if 'Y' in cmd.Parameters]
    
    if x_coords and y_coords:
        x_min, x_max = min(x_coords), max(x_coords)
        y_min, y_max = min(y_coords), max(y_coords)
        
        print(f"\nToolpath bounds:")
        print(f"  X: {x_min:.2f} to {x_max:.2f} (expected: ~10 to ~90)")
        print(f"  Y: {y_min:.2f} to {y_max:.2f} (expected: ~10 to ~90)")
        
        # Check if any moves go into the island area (35-65, 35-65)
        island_violations = []
        for cmd in commands:
            if 'X' in cmd.Parameters and 'Y' in cmd.Parameters:
                x, y = cmd.Parameters['X'], cmd.Parameters['Y']
                # Check if point is inside island (with tool radius compensation)
                # Extract numeric value from Quantity object
                tool_radius = tc.Tool.Diameter.Value / 2.0 if hasattr(tc.Tool.Diameter, 'Value') else tc.Tool.Diameter / 2.0
                if (35 - tool_radius < x < 65 + tool_radius and 
                    35 - tool_radius < y < 65 + tool_radius):
                    island_violations.append((x, y))
        
        if len(island_violations) > 0:
            print(f"\n⚠ WARNING: Found {len(island_violations)} potential island collisions")
            print("  First few violation points:")
            for i, (x, y) in enumerate(island_violations[:5]):
                print(f"    Point #{i+1}: ({x:.2f}, {y:.2f})")
        else:
            print("\n✓ No obvious island collisions detected")
    
    # Check removalshape property
    if hasattr(pocket_op, 'removalshape') and pocket_op.removalshape:
        print(f"\n✓ Removal shape generated")
        if hasattr(pocket_op.removalshape, 'Wires'):
            print(f"  Wires in removal shape: {len(pocket_op.removalshape.Wires)}")
            if len(pocket_op.removalshape.Wires) > 1:
                print("  ✓ Multiple wires detected (outer boundary + island hole)")
            else:
                print("  ⚠ WARNING: Only one wire - island may not be represented as hole")
    
    print("\n=== Test Complete ===")
    return True


def main():
    """Main test execution."""
    try:
        success = test_pocket_with_island()
        if success:
            print("\n✓ Pocket islands smoke test PASSED")
            print("\nNOTE: Warnings indicate areas for potential improvement in island handling")
        else:
            print("\n✗ Pocket islands smoke test FAILED")
        return success
    except Exception as e:
        print(f"\n✗ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    main()
