# CAMX Changelog

This document tracks changes made to CAM operations as part of the CAMX improvement effort.

## Format
Each entry should include:
- **Date**: When the change was made
- **Branch**: The git branch name
- **Summary**: Brief description of the change
- **Tests**: What tests were run (automated + manual)
- **Commit**: Commit hash or PR reference (when available)

---

## 2025-01-26 - `camx/adaptive-stock`
**Summary**: Adaptive operation now supports stock-only clearing without Base geometry selection.

**Changes**:
- Modified `Adaptive.py` to check `op.model` (Job Model) when `obj.Base` is empty
- Added polygon-with-holes support for legacy area engine
- Implemented projection + fallback logic for stock clearing
- Override `opUpdateDepths` to set FinalDepth to Model/Stock Bottom (ZMin) for stock operations

**Key Insights**:
- Legacy operations require proper geometry grouping into closed Wires
- Individual Edge iteration creates disjoint loops that fail in clearing algorithms
- Visual/Geometry fallback requires explicit model checking

**Tests**:
- ✅ Smoke test: Created Job, added Adaptive op, verified stock clearing with no Base geometry
- ✅ Manual test: Visual verification of toolpath generation
- ✅ Verified no regressions with existing Base-geometry workflows

---

## 2025-01-26 - `camx/helix-epsilon`
**Summary**: Added epsilon tolerance guards and fallback logic for helix/plunge operations.

**Changes**:
- Added floating-point tolerance checks (epsilon = 1e-5) for geometric comparisons
- Implemented fallback to plunge when exact-fit conditions fail
- Added null checks in `CircularHoleBase.findAllHoles()` for programmatic operation creation

**Key Insights**:
- Hard geometric equality checks cause failures due to floating-point precision
- Operations created via `Create()` may have `self.model = None` before `setFromTemplate()` runs
- Always provide epsilon-tolerant fallback behaviors instead of hard failures

**Tests**:
- ✅ Smoke test: Helix operation with various hole/tool diameter ratios
- ✅ Verified fallback to plunge when helix conditions not met
- ✅ Test suite operations create successfully without Job context

---

## 2025-01-26 - `camx/base-preflight`
**Summary**: Implemented shared Safe/Clearance height validation with warnings.

**Changes**:
- Added preflight validation for Safe/Clearance height relationships
- Standardized warning messages across operations
- Included validation in Base operation initialization

**Key Insights**:
- Consistent preflight checks improve user experience
- Early validation prevents runtime errors and unsafe toolpaths

**Tests**:
- ✅ Smoke test: Operations with invalid height configurations
- ✅ Verified warnings appear in console
- ✅ Confirmed no breaking changes to existing operations

**Commit**: 3fbc889d2b

---

## 2025-01-26 - `camx/post-safety`
**Summary**: Standardized post-processor headers/footers and safe transitions.

**Changes**:
- Removed duplicate `output_safetyblock()` call at program end in `UtilsExport.py`
- Added `check_safety_settings()` validation function
- Implemented warnings for:
  - TOOLRETURN missing M5 (spindle stop)
  - SAFETYBLOCK overriding PREAMBLE motion mode (G90/G91)
  - SAFETYBLOCK overriding PREAMBLE units (G20/G21)

**Key Insights**:
- Duplicate safety blocks can cause controller confusion
- Configuration conflicts between blocks need explicit warnings
- Safety validation should happen before post-processing

**Tests**:
- ✅ Created `tools/tests/cam_smoke_post_safety.py`
- ✅ All safety validation warnings fire correctly
- ✅ Verified single SAFETYBLOCK output at program start only

---

## Testing Context Notes

**Critical Testing Workflow**:
1. Changes to `src/` must be copied to `build/debug/` before testing:
   ```sh
   cp src/Mod/CAM/Path/Op/YourFile.py build/debug/Mod/CAM/Path/Op/YourFile.py
   ```

2. Correct FreeCADCmd execution pattern:
   ```sh
   echo 'exec(open("/absolute/path/to/script.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail -30
   ```

3. Property expression handling in tests:
   ```python
   # Always clear expressions BEFORE setting values
   op.setExpression('SafeHeight', None)
   op.SafeHeight = 10.0  # Now this value sticks
   ```

4. Warning capture in headless mode:
   ```python
   # Mock Console.PrintWarning directly (Observer pattern fails in FreeCADCmd)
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
   ```

---

## 2025-01-26 - Test Infrastructure Created

### `cam_test_suite.py` - CAM Test Framework
**Summary**: Created reusable test infrastructure for CAM operations.

**Components**:
- `CAMTestBase`: Base class for standardized operation testing
- `OperationTestSuite`: Collection runner for managing multiple tests
- `GeometryHelpers`: Utility functions for creating test fixtures
- `TestResult`: Standardized test result format
- Example `PocketBasicTest` demonstrating usage patterns

**Key Features**:
- Headless FreeCADCmd compatibility
- Job and tool controller creation utilities
- Toolpath validation helpers
- Geometry creation for common test scenarios

**Tests**: Framework validated through pocket-islands test implementation

---

## 2025-01-26 - `camx/pocket-islands` Test Analysis

### `cam_smoke_pocket_islands.py` - Pocket Islands Validation
**Summary**: Created comprehensive test validating Pocket operation behavior with island (raised feature) handling.

**Test Scenario**:
- Geometry: 100x100x20mm box with 80x80x10mm pocket containing 30x30mm centered island
- Tool: 10mm endmill
- Pattern: ZigZag clearing, Climb mode

**Test Results** (✅ PASSED):
- ✓ **Island Detection**: Face with 2 wires correctly identified (outer boundary + island hole)
- ✓ **Toolpath Generation**: 78 commands generated (8 rapid, 69 cutting moves)
- ✓ **Z-Axis Lifts**: 7 lifts observed for potential island avoidance
- ✓ **Removal Shape**: 12 wires in removal shape (multiple boundaries preserved)
- ✓ **Toolpath Bounds**: X: 15-85mm, Y: 15-85mm (within expected pocket area)

**Findings**:
- ⚠️ **Island Collision Warning**: 27 potential collisions detected near island boundary
  - Points clustered at Y=30.00 (northern edge of island)
  - Suggests toolpath may approach island too closely
  - Could indicate need for improved island clearance logic or tool radius compensation

**Current Status**: 
- Pocket operation successfully generates toolpaths with islands present
- Multi-wire faces are processed correctly
- Link lifts occur over islands
- **Improvement Opportunity**: Enhanced island clearance margin to prevent potential collisions

**Headless Testing Achievements**:
- ✓ Job creation without GUI (`Path::FeaturePython` + `ObjectJob`)
- ✓ Tool controller via `PathToolController.Create()`
- ✓ Geometry via `Part` features (no Sketcher dependency)
- ✓ ViewObject null-checking for headless compatibility
- ✓ FreeCAD Quantity handling (`.Value` extraction)

---

## Future Work

### Next Steps for `camx/pocket-islands`
Based on test findings:
- Investigate island collision points to determine if tool radius compensation is sufficient
- Consider adding explicit island clearance margin parameter
- Validate with smaller tools where clearance is more critical
- Test with circular islands and complex island geometries

### Planned: `camx/tests-suite` Expansion
- Add tests for remaining operations (Helix, Adaptive, etc.)
- Create automated regression test runner
- Integrate with CI/CD if available
- Expand geometry helpers for more complex scenarios

---

**Document Maintenance**: Update this changelog whenever completing a branch or making significant changes.
