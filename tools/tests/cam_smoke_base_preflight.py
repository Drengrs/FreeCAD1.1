import FreeCAD
import Path
import PathScripts.PathUtils as PathUtils
import Path.Main.Job as PathJob
import Path.Op.Profile as OpProfile
import sys
import os

# Testing helper to capture console output by mocking PrintWarning
# This bypasses FreeCAD.Console.AddObserver which fails in headless mode sometimes
class LogCapture:
    def __init__(self):
        self.warnings = []
        self.original_warning = FreeCAD.Console.PrintWarning
        
        # Mock
        def mock_warning(msg):
            self.warnings.append(msg)
            # Also log to stdout so user can see
            print("MOCK WARN: " + str(msg))
            sys.stdout.flush()
            # Call original? Maybe not needed if we capture.
            # self.original_warning(msg) 
        
        FreeCAD.Console.PrintWarning = mock_warning
    
    def Reset(self):
        self.warnings = []
    
    def Restore(self):
        FreeCAD.Console.PrintWarning = self.original_warning

def log(msg):
    # Print to stdout and stderr to ensure visibility
    print(msg)
    sys.stdout.flush()

def run():
    log("Starting Base Preflight Smoke Test...")
    
    # Attach log capture
    capture = LogCapture()
    
    try:
        doc = FreeCAD.newDocument("SmokeTest")
        
        # Create Job
        log("Creating Job...")
        # Use a Box so we have valid geometry for Stock
        box = doc.addObject("Part::Box", "Model")
        box.Length = 100
        box.Width = 100
        box.Height = 10
        doc.recompute() # Ensure box shape is generated
        job = PathJob.Create("Job", [box], None)
        
        # Get ToolController (created automatically by Job.Create)
        log("Getting ToolController...")
        if not job.Tools.Group:
             raise Exception("Job missing Default Tool Controller")
        tc = job.Tools.Group[0]
        # tc.Tool is likely a ToolBit, ensure it has diameter
        # But we don't strictly need to set diameter for this test, just need A tool.
        
        # Create Profile Op
        log("Creating Profile Op...")
        op = OpProfile.Create("Profile")
        # PathUtils.addToJob expects a name string, or we can add directly
        # PathUtils.addToJob(op, job.Name) 
        job.Proxy.addOperation(op)
        op.ToolController = tc
        
        # 1. Invalid Heights: Clearance <= Safe
        log("\n--- Test Case 1: Clearance <= Safe ---")
        # Clear expressions first (they override direct assignment)
        op.setExpression('SafeHeight', None)
        op.setExpression('ClearanceHeight', None)
        op.SafeHeight = 10.0
        op.ClearanceHeight = 5.0 # Invalid
        
        capture.Reset()
        doc.recompute()
        
        # Check logs
        found = any("Clearance Height (5.00) <= Safe Height (10.00)" in w for w in capture.warnings)
        if found:
            log("PASS: Warning detected for Clearance <= Safe")
        else:
            log("FAIL: No warning detected for Clearance <= Safe")
            log("Captured warnings: " + str(capture.warnings))
            raise AssertionError("TC1 Failed: Missing Warning")

        # 2. Invalid Heights: Safe <= Stock Top
        log("\n--- Test Case 2: Safe <= Stock Top ---")
        # Assuming Stock Top is 0
        op.SafeHeight = 0.0 
        op.ClearanceHeight = 5.0
        
        capture.Reset()
        doc.recompute()
        
        # Warnings might contain newlines or be formatting slightly differently
        # Match substrings
        found = any("Safe Height (0.00) <= Stock Top" in w for w in capture.warnings)
        if found:
            log("PASS: Warning detected for Safe <= Stock Top")
        else:
            log("FAIL: No warning detected for Safe <= Stock Top")
            log("Captured warnings: " + str(capture.warnings))
            raise AssertionError("TC2 Failed: Missing Warning")

        # 3. Valid Heights
        log("\n--- Test Case 3: Valid Heights ---")
        op.SafeHeight = 12.0  # Must be > stock_top (11.0)
        op.ClearanceHeight = 15.0  # Must be > SafeHeight
        
        capture.Reset()
        doc.recompute()
        
        relevant = [w for w in capture.warnings if "Clearance Height" in w or "Safe Height" in w]
        if len(relevant) == 0:
            log("PASS: No warnings for valid heights")
        else:
            log("FAIL: Unexpected warnings: " + str(relevant))
            raise AssertionError("TC3 Failed: Unexpected Warnings")

    finally:
        capture.Restore()
        FreeCAD.closeDocument("SmokeTest")
    
    log("\nSmoke Test Finished Successfully.")

if __name__ == '__main__':
    try:
        run()
        print("TEST PASSED")
    except Exception as e:
        print("TEST FAILED: " + str(e))
        sys.exit(1)
