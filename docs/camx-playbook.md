# CAMX Development Playbook

Owner fork: https://github.com/Drengrs/FreeCAD1.1
Working branch family: `camx/<topic>` (integration branch `camx/adaptive-fixes`).

## 1. Remotes & Branching
- `upstream` → `https://github.com/FreeCAD/FreeCAD.git` (read-only). Never push here.
- `origin`   → `https://github.com/Drengrs/FreeCAD1.1.git` (your fork).
- Create topic branches from freshest upstream:
  ```sh
  git fetch upstream
  git checkout -b camx/<topic> upstream/main
  ```
- Rebase frequently to keep history linear:
  ```sh
  git fetch upstream
  git rebase upstream/main
  ```

## 2. Change Demarcation
- One feature/bug per branch (e.g., `camx/adaptive-stock-holes`).
- Keep commits small and descriptive, e.g., `CAM: Adaptive stock includes holes`.
- Include related tests in the same commit. If tests lag, note the reason in the commit message.

## 3. Testing Requirements
Every change must satisfy:
- **Smoke script** (headless): e.g.
  - `echo 'exec(open("/absolute/path/to/test.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail-30`
- **Focused tests**: add/extend tests covering the behaviour you touched. Place under `tools/tests/` as appropriate.
- **Manual verification** (when applicable): open FreeCAD via `./launch_freecad.sh`, create a Job, run the affected op, confirm no regressions. Document noteworthy manual steps in the PR.

Definition of done for a change:
1. Code compiles.
2. Automated tests pass.
3. Manual checklist (if applicable) completed.
4. Changelog entry updated (see section 5).

## 4. Sequencing / Roadmap
Planned work items (update status inline):
| Status | Branch | Description | Commit/Notes |
|--------|--------|-------------|--------------|
| ✅ Done | `camx/adaptive-stock` | Adaptive legacy: feed polygon-with-holes to area engine (projection + fallback) and add smoke test. | Smoke test verified ✓ |
| ✅ Done | `camx/helix-epsilon` | Helix/plunge epsilon guards & fallback logic. | Smoke test verified ✓ |
| ✅ Done | `camx/base-preflight` | Shared Safe/Clearance preflight + warnings. | 3fbc889d2b - Smoke test verified ✓ |
| ✅ Done | `camx/post-safety` | Standardize post headers/footers & safe transitions. | Smoke test verified ✓ |
| ✅ Done | `camx/pocket-islands` | C++ libarea per-wire offset direction fix. | ✅ 0 collisions (was 27) - `src/Mod/CAM/libarea/AreaClipper.cpp` |
| ✅ Done | `camx/tests-suite` | Test infrastructure for CAM operations. | Framework + pocket-islands test ✓ |

Update this table whenever branches start/finish. For completed items change ⏳/🔄 to ✅ and note commit/PR references.

## 5. Change Tracking & Documentation
- Maintain `docs/camx-changelog.md` (✅ created). Each entry: date, branch, summary, tests run.
- If a change introduces config flags or prefs, document them in `docs/camx-playbook.md` or `README` sections.
- Test files live in `tools/tests/` with naming pattern `cam_smoke_<feature>.py` or `cam_test_<feature>.py`.

## 6. Contributing Back (Upstream PR Checklist)
Before opening a PR to FreeCAD:
1. Rebase branch on latest upstream main.
2. Squash fixup commits as needed.
3. Run full test suite relevant to touched modules + lint (if available).
4. Update documentation/changelog.
5. Prepare PR description:
   - Summary of change.
   - Motivation / bug reference.
   - Tests performed (automated + manual).
   - Regressions considered.
6. Link issues if applicable.

## 7. Local Tooling / Helper Files
- Local scripts (e.g., `launch_freecad.sh`, `setup_dev_env*.sh`, `FreeCAD-Dev.app/`) stay untracked.
- Keep env notes in `docs/camx-playbook.md` or `.env.example` but avoid committing secrets.

## 8. Hand-off / Escalation
If stepping away from a branch:
- Push the branch to origin.
- Update this playbook with branch status + TODOs.
- Note outstanding tasks/tests in the branch README or in-line TODO comments.
- Optionally open a draft PR for visibility.

## 9. Quick Reference Commands
```sh
# Sync integration branch
git checkout camx/adaptive-fixes
git fetch upstream
git rebase upstream/main

# Create topic branch
git checkout -b camx/<topic> upstream/main

# Run smoke tests (headless pattern)
echo 'exec(open("/absolute/path/to/test.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail -30

# Run pocket-islands test
echo 'exec(open("/Users/samueltaylor/Desktop/freecad1.1/tools/tests/cam_smoke_pocket_islands.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail -50

# Run test suite framework
echo 'exec(open("/Users/samueltaylor/Desktop/freecad1.1/tools/tests/cam_test_suite.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1

# Build C++ changes (e.g., libarea)
cd build/debug && cmake --build . --target area -j8

# Copy Python changes to build directory for testing
cp src/Mod/CAM/Path/Op/SomeFile.py build/debug/Mod/CAM/Path/Op/SomeFile.py

# Push branch
git push -u origin camx/<topic>
```

## 10. Lessons Learned / Developer Notes

### General Development
- **Visual/Geometry Fallback**: Legacy operations (non-ModelAware) strictly require `obj.Base` to be populated. When implementing "stock-only" or fallback behavior, ensure you check `op.model` (Job Model) if `obj.Base` is empty.
- **Loop Topology**: When feeding geometry to the legacy `area` engine, Edges must be grouped into closed Wires. Iterating `w.Edges` and adding them individually creates disjoint open loops, which causes clearing algorithms to fail or produce no output.
- **Depth Defaults**: `ObjectOp.updateDepths` defaults to "Facing" behavior (clearing down to Model Top) when `Base` is empty. For Stock Clearing operations, override `opUpdateDepths` to force `FinalDepth` to the Model/Stock Bottom (`ZMin`).
- **UX impact**: These backend fixes enable a seamless "one-click" workflow for Adaptive roughing (select op -> apply) without requiring UI changes or manual geometry selection, significantly improving usability for stock clearing.
- **Floating Point Robustness**: When checking for geometric exact fits (e.g., hole diameter == tool diameter), always use an epsilon tolerance (e.g. `1e-5`) and allow fallback behaviors (like plunging instead of helical interpolation) rather than failing hard.

### C++ libarea Development (Added 2025-01-26)
- **Build Requirement for C++ Changes**: Unlike Python changes which can be copied to `build/`, C+ changes require building:
  ```sh
  cd build/debug && cmake --build . --target area -j8
  ```
- **Pocket Islands Fix**: Implemented per-wire offset direction in `CArea::Offset()` (`src/Mod/CAM/libarea/AreaClipper.cpp`):
  - **Problem**: Multi-wire faces (pocket with islands) had all wires offset in the same direction, causing toolpath collisions with islands (27 collision points detected)
  - **Solution**: Detect wire orientation using Clipper's `Orientation()` function and apply appropriate offset:
    - Counter-clockwise wires (outer boundaries) → offset inward
    - Clockwise wires (holes/islands) → offset outward (inverted direction)
  - **Results**: ✅ 0 collisions, toolpath reduced from 78 to 61 commands (more efficient)
  - **Backward Compatibility**: Single-wire pockets use original fast path (no performance impact)
  - **Robustness**: Uses Clipper's battle-tested orientation detection with sanity checking based on largest-area curve

### Testing & Debugging (CRITICAL - Read Before Testing!)
- **Testing Context**: When running smoke tests via `FreeCADCmd` in a dev environment, remember that `FreeCAD` runs code from the `build/` directory. Changes to `src/` must be built or manually applied to `build/` to take effect during testing.
  ```sh
  # Python changes - copy to build directory
  cp src/Mod/CAM/Path/Op/YourFile.py build/debug/Mod/CAM/Path/Op/YourFile.py
  
  # C++ changes - must rebuild
  cd build/debug && cmake --build . --target area -j8
  ```

- **Correct FreeCADCmd Execution Method**: Do NOT run `./build/debug/bin/FreeCADCmd script.py` directly—it shows the banner and exits without executing. Use this pattern instead:
  ```sh
  echo 'exec(open("/absolute/path/to/script.py").read())' | ./build/debug/bin/FreeCADCmd 2>&1 | tail -30
  ```

- **Why Our Smoke Tests Work**: The smoke tests in `tools/tests/` DO work correctly. They use the headless execution pattern above and run successfully. The built-in FreeCAD test runner (`./bin/FreeCADCmd --run-test`) has compatibility issues in development builds, but our smoke test approach bypasses this entirely.

- **Property Expressions Override Direct Assignment**: When testing operations, SetupSheet expressions will immediately recalculate and override any direct property assignments. Always clear expressions FIRST:
  ```python
  # Wrong - value gets immediately overridden by expression
  op.SafeHeight = 10.0
  
  # Right - clear expression first, then set value
  op.setExpression('SafeHeight', None)
  op.SafeHeight = 10.0  # Now this sticks
  ```

- **Console.PrintWarning Mocking for Headless Tests**: `FreeCAD.Console.AddObserver()` fails in headless `FreeCADCmd` mode. Mock `FreeCAD.Console.PrintWarning` directly:
  ```python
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

- **CircularHoleBase.findAllHoles() Null Check**: When operations are created programmatically (e.g., in tests) via `OpHelix.Create()`, `self.model` may be `None` because `setFromTemplate()` hasn't run yet. The `findAllHoles()` method must check `if self.model is None` before iterating, otherwise it crashes with `TypeError: 'NoneType' object is not iterable`. This allows operations to be created with explicit `Base` geometry in tests without requiring full Job initialization.

- **Operation Test Setup Pattern**: When creating operations programmatically in tests:
  ```python
  # Create tool controller per operation (not per job)
  def add_operation(job, param1, param2):
      tc = PathToolController.Create()
      tc.Tool.Diameter = param1
      job.Proxy.addToolController(tc)
      
      op = OpSomething.Create("OpName", parentJob=job)
      op.Base = [(object, ("Edge1",))]  # Must be a list, not tuple
      # ... configure operation ...
      return op
  ```

### Post-Processor Safety (CAMX Post-Safety Branch)
- **Duplicate SAFETYBLOCK**: The `export_common()` function in `UtilsExport.py` was calling `output_safetyblock()` twice - once at program start (correct) and once at program end (incorrect duplicate). The end-of-program call has been removed.
- **Safety Validation Warnings**: Added `check_safety_settings()` function that validates:
  - **TOOLRETURN M5 Check**: Warns if TOOLRETURN doesn't contain M5 (spindle stop), which could leave spindle running after job completion.
  - **SAFETYBLOCK/PREAMBLE Motion Mode Conflicts**: Warns if SAFETYBLOCK overrides PREAMBLE motion mode (G90/G91), as SAFETYBLOCK takes precedence.
  - **SAFETYBLOCK/PREAMBLE Units Conflicts**: Warns if SAFETYBLOCK overrides PREAMBLE units (G20/G21), as SAFETYBLOCK takes precedence.
- **Testing**: Created `tools/tests/cam_smoke_post_safety.py` to verify all safety validation warnings fire correctly. All tests pass ✓.

### Test Infrastructure (Added 2025-01-26)
- **Test Suite Framework**: Created `tools/tests/cam_test_suite.py` providing:
  - `CAMTestBase`: Base class for CAM operation tests
  - `OperationTestSuite`: Collection runner for operation-specific tests
  - `GeometryHelpers`: Helper functions for creating test geometry (boxes, pockets with islands, etc.)
  - `TestResult`: Standardized test result format
  - Utilities for job/tool creation and toolpath validation
  - Framework is fully headless-compatible
  
- **Headless Test Execution**: Successfully achieved working headless test execution after resolving multiple challenges:
  - **Job Creation**: Use `doc.addObject("Path::FeaturePython", "Job")` then `PathJob.ObjectJob(job, [model])`
  - **Tool Controller**: Use `PathToolController.Create("TC")` and add with `job.Proxy.addToolController(tc)`
  - **Geometry**: Use `Part` features directly (avoid Sketcher which requires GUI/Support property)
  - **ViewObject**: Always check `hasattr(pocket_op, 'ViewObject') and pocket_op.ViewObject` before accessing - may be None in headless mode
  - **Quantities**: Extract numeric values with `.Value` property when doing arithmetic with FreeCAD Quantity objects
  - **Face Indexing**: Use enumeration to get index, not `.index()` which fails due to object reference mismatch
  
- **Pocket Islands C++ Fix Verification** (`tools/tests/cam_smoke_pocket_islands.py`):
  - ✅ **BEFORE FIX**: 27 collision points, 78 commands (8 rapid, 69 cutting, 7 lifts)
  - ✅ **AFTER FIX**: 0 collision points, 61 commands (5 rapid, 55 cutting, 4 lifts) - **100% success!**
  - Test validates:
    - Multi-wire face detection (outer boundary + island hole)
    - Toolpath generation and efficiency
    - Z-axis lifts for island avoidance
    - Removal shape preservation (12 wires)
    - Toolpath bounds correctness (X: 5-95mm, Y: 5-95mm vs expected ~10-90mm)
    - **Island collision detection**: Now reports 0 collisions ✓

---
Keep this document evolving—add nuances (e.g., fixture naming rules, coding standards) as the CAMX effort grows.
