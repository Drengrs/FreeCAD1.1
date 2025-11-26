#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-or-later

"""
CAM Test Suite Framework

Provides utilities and base classes for CAM operation testing.
Can be expanded with additional operation-specific tests.

Usage:
    echo 'exec(open("/absolute/path/to/cam_test_suite.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1
"""

import FreeCAD
import Part
import Path
import sys
import traceback
from typing import List, Tuple, Optional


class TestResult:
    """Represents the result of a test execution."""
    
    def __init__(self, name: str, passed: bool, message: str = "", warnings: List[str] = None):
        self.name = name
        self.passed = passed
        self.message = message
        self.warnings = warnings or []
    
    def __str__(self):
        status = "✓ PASS" if self.passed else "✗ FAIL"
        result = f"{status}: {self.name}"
        if self.message:
            result += f"\n  {self.message}"
        if self.warnings:
            result += f"\n  Warnings:"
            for w in self.warnings:
                result += f"\n    - {w}"
        return result


class CAMTestBase:
    """Base class for CAM operation tests."""
    
    def __init__(self, name: str):
        self.name = name
        self.doc = None
        self.job = None
        self.warnings = []
    
    def setUp(self):
        """Set up test environment. Override in subclasses."""
        self.doc = FreeCAD.newDocument(f"Test_{self.name}")
    
    def tearDown(self):
        """Clean up test environment. Override in subclasses."""
        if self.doc:
            FreeCAD.closeDocument(self.doc.Name)
            self.doc = None
    
    def run(self) -> TestResult:
        """Execute the test and return result."""
        try:
            self.setUp()
            success, message = self.execute()
            result = TestResult(self.name, success, message, self.warnings)
            self.tearDown()
            return result
        except Exception as e:
            error_msg = f"Exception: {str(e)}\n{traceback.format_exc()}"
            self.tearDown()
            return TestResult(self.name, False, error_msg)
    
    def execute(self) -> Tuple[bool, str]:
        """Execute test logic. Must be implemented by subclasses.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        raise NotImplementedError("Subclasses must implement execute()")
    
    def create_tool_controller(self, diameter: float = 10.0):
        """Create a standard tool controller for testing."""
        import Path.Tool.Controller as PathToolController
        
        tc = PathToolController.Create(f"TC_{diameter}mm")
        tc.ViewObject.Proxy = 0  # Suppress GUI
        tc.Tool.Diameter = diameter
        tc.VertFeed = 100.0
        tc.HorizFeed = 200.0
        tc.VertRapid = 300.0
        tc.HorizRapid = 400.0
        
        if self.job:
            self.job.Proxy.addToolController(tc)
        
        return tc
    
    def create_job(self, model, stock_offset: float = 5.0):
        """Create a standard CAM job for testing."""
        import Path.Main.Job as PathJob
        import Path.Main.Stock as PathStock
        
        self.job = PathJob.Create("Job", [model], None)
        self.job.ViewObject.Proxy = 0  # Suppress GUI
        
        stock = PathStock.CreateFromBase(self.job, neg=stock_offset)
        self.job.Stock = stock
        
        self.doc.recompute()
        return self.job
    
    def validate_toolpath(self, operation, expected_min_commands: int = 10) -> Tuple[bool, str]:
        """Validate that a toolpath was generated properly.
        
        Args:
            operation: The CAM operation to validate
            expected_min_commands: Minimum expected number of commands
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        if not operation.Path:
            return False, "No Path generated"
        
        if len(operation.Path.Commands) == 0:
            return False, "Path has no commands"
        
        if len(operation.Path.Commands) < expected_min_commands:
            return False, f"Only {len(operation.Path.Commands)} commands (expected ≥ {expected_min_commands})"
        
        return True, f"Generated {len(operation.Path.Commands)} commands"


class OperationTestSuite:
    """Collection of tests for a specific operation type."""
    
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
        self.tests: List[CAMTestBase] = []
    
    def add_test(self, test: CAMTestBase):
        """Add a test to the suite."""
        self.tests.append(test)
    
    def run_all(self) -> List[TestResult]:
        """Run all tests in the suite."""
        print(f"\n{'='*60}")
        print(f"Running {self.operation_name} Test Suite")
        print(f"{'='*60}\n")
        
        results = []
        for test in self.tests:
            print(f"Running: {test.name}...", end=" ")
            result = test.run()
            results.append(result)
            print("PASS" if result.passed else "FAIL")
        
        return results


class GeometryHelpers:
    """Helper functions for creating test geometry."""
    
    @staticmethod
    def create_simple_box(doc, length: float = 100.0, width: float = 100.0, 
                         height: float = 20.0, name: str = "Box") -> object:
        """Create a simple box for testing."""
        body = doc.addObject("PartDesign::Body", name)
        box = doc.addObject("PartDesign::AdditiveBox", f"{name}_Box")
        box.Length = length
        box.Width = width
        box.Height = height
        body.addObject(box)
        doc.recompute()
        return body
    
    @staticmethod
    def create_pocket_with_island(doc, outer_size: Tuple[float, float] = (100.0, 100.0),
                                  island_size: Tuple[float, float] = (30.0, 30.0),
                                  depth: float = 10.0, name: str = "PocketIsland") -> object:
        """Create a pocket with an island (hole) for testing.
        
        Args:
            doc: FreeCAD document
            outer_size: (width, height) of outer pocket
            island_size: (width, height) of island
            depth: Depth of pocket
            name: Name for the body
            
        Returns:
            PartDesign::Body object with pocket and island
        """
        body = doc.addObject("PartDesign::Body", name)
        
        # Base box
        base_box = doc.addObject("PartDesign::AdditiveBox", f"{name}_Base")
        base_box.Length = outer_size[0]
        base_box.Width = outer_size[1]
        base_box.Height = 20.0  # Fixed height for base
        body.addObject(base_box)
        doc.recompute()
        
        # Create sketch for pocket with island
        sketch = doc.addObject("Sketcher::SketchObject", f"{name}_Sketch")
        sketch.Support = (base_box, ["Face3"])  # Top face
        sketch.MapMode = "FlatFace"
        
        # Outer pocket rectangle (leaving 10mm walls)
        margin = 10.0
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(margin, margin, 0),
            FreeCAD.Vector(outer_size[0] - margin, margin, 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(outer_size[0] - margin, margin, 0),
            FreeCAD.Vector(outer_size[0] - margin, outer_size[1] - margin, 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(outer_size[0] - margin, outer_size[1] - margin, 0),
            FreeCAD.Vector(margin, outer_size[1] - margin, 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(margin, outer_size[1] - margin, 0),
            FreeCAD.Vector(margin, margin, 0)
        ), False)
        
        # Island rectangle (centered)
        island_x = (outer_size[0] - island_size[0]) / 2.0
        island_y = (outer_size[1] - island_size[1]) / 2.0
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(island_x, island_y, 0),
            FreeCAD.Vector(island_x + island_size[0], island_y, 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(island_x + island_size[0], island_y, 0),
            FreeCAD.Vector(island_x + island_size[0], island_y + island_size[1], 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(island_x + island_size[0], island_y + island_size[1], 0),
            FreeCAD.Vector(island_x, island_y + island_size[1], 0)
        ), False)
        sketch.addGeometry(Part.LineSegment(
            FreeCAD.Vector(island_x, island_y + island_size[1], 0),
            FreeCAD.Vector(island_x, island_y, 0)
        ), False)
        
        doc.recompute()
        
        # Create pocket
        pocket = doc.addObject("PartDesign::Pocket", f"{name}_Pocket")
        pocket.Profile = sketch
        pocket.Length = depth
        body.addObject(pocket)
        doc.recompute()
        
        return body
    
    @staticmethod
    def find_face_with_holes(shape, min_wires: int = 2) -> Optional[object]:
        """Find a face with at least min_wires wires (outer + holes).
        
        Args:
            shape: Shape to search
            min_wires: Minimum number of wires required
            
        Returns:
            Face object or None if not found
        """
        for face in shape.Faces:
            if len(face.Wires) >= min_wires:
                return face
        return None


def print_test_summary(results: List[TestResult]):
    """Print a summary of test results."""
    print(f"\n{'='*60}")
    print("Test Summary")
    print(f"{'='*60}\n")
    
    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)
    total = len(results)
    
    for result in results:
        print(result)
        print()
    
    print(f"{'='*60}")
    print(f"Total: {total} | Passed: {passed} | Failed: {failed}")
    print(f"{'='*60}\n")
    
    return failed == 0


# Example test implementations
class PocketBasicTest(CAMTestBase):
    """Test basic pocket operation without islands."""
    
    def __init__(self):
        super().__init__("Pocket_Basic")
    
    def execute(self) -> Tuple[bool, str]:
        import Path.Op.Pocket as PathPocket
        
        # Create simple geometry
        body = GeometryHelpers.create_simple_box(self.doc)
        
        # Create job
        job = self.create_job(body)
        tc = self.create_tool_controller(10.0)
        
        # Create pocket operation
        pocket = PathPocket.Create("Pocket", parentJob=job)
        pocket.ViewObject.Proxy = 0
        
        # Find top face
        top_face = max(body.Shape.Faces, key=lambda f: f.BoundBox.ZMax)
        face_idx = body.Shape.Faces.index(top_face) + 1
        
        pocket.Base = [(body, [f"Face{face_idx}"])]
        pocket.ToolController = tc
        
        # Configure and generate
        pocket.setExpression('SafeHeight', None)
        pocket.SafeHeight = 15.0
        
        job.Proxy.addOperation(pocket, None)
        self.doc.recompute()
        
        pocket.Proxy.execute(pocket)
        self.doc.recompute()
        
        return self.validate_toolpath(pocket)


def main():
    """Run the test suite."""
    try:
        suite = OperationTestSuite("Pocket")
        suite.add_test(PocketBasicTest())
        
        results = suite.run_all()
        success = print_test_summary(results)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n✗ Test suite failed with exception: {e}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
