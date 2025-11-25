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
  - `./build/debug/bin/FreeCADCmd -c tools/tests/cam_smoke_adaptive_stock.py`
  - (future scripts) `./build/debug/bin/FreeCADCmd -c tools/tests/cam_smoke.py`
- **Focused tests**: add/extend tests covering the behaviour you touched (e.g., new fixture for Adaptive stock holes). Place under `tools/tests/` or `tests/src/` as appropriate.
- **Manual verification** (when applicable): open FreeCAD via `./launch_freecad.sh`, create a Job, run the affected op, confirm no regressions. Document noteworthy manual steps in the PR.

Definition of done for a change:
1. Code compiles.
2. Automated tests pass.
3. Manual checklist (if applicable) completed.
4. Changelog entry updated (see section 5).

## 4. Sequencing / Roadmap
Planned work items (update status inline):
| Status | Branch | Description |
|--------|--------|-------------|
| ✅ Done | `camx/adaptive-stock` | Adaptive legacy: feed polygon-with-holes to area engine (projection + fallback) and add smoke test. |
| ✅ Done | `camx/helix-epsilon` | Helix/plunge epsilon guards & fallback logic. |
| ✅ Done | `camx/base-preflight` | Shared Safe/Clearance preflight + warnings. |
| ⏳ Planned | `camx/post-safety` | Standardize post headers/footers & safe transitions. |
| ⏳ Planned | `camx/pocket-islands` | Ensure islands become holes + link lifts. |
| ⏳ Planned | `camx/tests-suite` | Expand smoke fixtures + automation. |

Update this table whenever branches start/finish. For completed items change ⏳ to ✅ and note commit/PR references.

## 5. Change Tracking & Documentation
- Maintain `docs/camx-changelog.md` (create when first change lands). Each entry: date, branch, summary, tests run.
- If a change introduces config flags or prefs, document them in `docs/camx-playbook.md` or `README` sections.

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
git checkout -b camx/<topic> camx/adaptive-fixes

# Run smoke tests
./build/debug/bin/FreeCADCmd -c tools/tests/cam_smoke_adaptive_stock.py

# Push branch
git push -u origin camx/<topic>
```

## 10. Lessons Learned / Developer Notes
- **Visual/Geometry Fallback**: Legacy operations (non-ModelAware) strictly require `obj.Base` to be populated. When implementing "stock-only" or fallback behavior, ensure you check `op.model` (Job Model) if `obj.Base` is empty.
- **Loop Topology**: When feeding geometry to the legacy `area` engine, Edges must be grouped into closed Wires. Iterating `w.Edges` and adding them individually creates disjoint open loops, which causes clearing algorithms to fail or produce no output.
- **Depth Defaults**: `ObjectOp.updateDepths` defaults to "Facing" behavior (clearing down to Model Top) when `Base` is empty. For Stock Clearing operations, override `opUpdateDepths` to force `FinalDepth` to the Model/Stock Bottom (`ZMin`).
- **Testing Context**: When running smoke tests via `FreeCADCmd` in a dev environment, remember that `FreeCAD` runs code from the `build/` directory. Changes to `src/` must be built or manually applied to `build/` to take effect during testing.
- **UX impact**: These backend fixes enable a seamless "one-click" workflow for Adaptive roughing (select op -> apply) without requiring UI changes or manual geometry selection, significantly improving usability for stock clearing.
- **Floating Point Roubustness**: When checking for geometric exact fits (e.g., hole diameter == tool diameter), always use an epsilon usage (e.g. `1e-5`) and allow fallback behaviors (like plunging instead of helical interpolation) rather than failing hard.
- **Property Expressions vs Direct Assignment**: FreeCAD properties can have expressions (e.g., from SetupSheet) that override direct value assignment. When writing tests that set property values (e.g., `op.SafeHeight = 10.0`), the value may be immediately recalculated by the expression. **Solution**: Clear expressions first with `obj.setExpression('PropertyName', None)` before setting test values. This ensures your test values stick.
- **Console.PrintWarning in Headless Tests**: `FreeCAD.Console.AddObserver()` often fails in headless/`FreeCADCmd` mode. **Solution**: Mock `FreeCAD.Console.PrintWarning` directly in the test script to capture warnings. Example:
  ```python
  original = FreeCAD.Console.PrintWarning
  captured = []
  FreeCAD.Console.PrintWarning = lambda msg: captured.append(msg)
  # ... run test ...
  FreeCAD.Console.PrintWarning = original
  ```
- **FreeCADCmd Script Execution**: `FreeCADCmd script.py` (without flags) does NOT execute the script—it just shows the banner and exits. **Solutions**:
  - Interactive with piped exec: `echo 'exec(open("/path/to/script.py").read())' | ./build/debug/bin/FreeCADCmd`
  - This is the most reliable method for smoke tests in dev environments.

## 11. Workflow Notes (Adaptive Stock)
- **Branching (private)**: Work on `camx/adaptive-stock` in your fork (origin). Keep changes private until ready to merge into the integration branch (`camx/adaptive-fixes`).
- **Commit scope (keep clean):** Only include files directly related to the change:
  - `src/Mod/CAM/Path/Op/Adaptive.py`
  - `src/Mod/CAM/PathScripts/PathUtils.py`
  - `tools/tests/cam_smoke_adaptive_stock.py`
  - `docs/camx-playbook.md`
  Exclude local/Dev artifacts (e.g., `FreeCAD-Dev.app/`, `launch_freecad.sh`, `setup_dev_env*.sh`, `QUICKSTART.md`, `SETUP_MACOS.md`).
- **Example push (to origin):**
  ```sh
  git checkout camx/adaptive-stock
  git add src/Mod/CAM/Path/Op/Adaptive.py \
          src/Mod/CAM/PathScripts/PathUtils.py \
          tools/tests/cam_smoke_adaptive_stock.py \
          docs/camx-playbook.md
  git commit -m "CAMX: Adaptive legacy fallback + loop topology + depth defaults; tests: stabilize smoke; docs: playbook; PathUtils: deterministic controller in headless"
  git push -u origin camx/adaptive-stock
  ```
- **Headless determinism**: `PathUtils.findToolController` now picks a deterministic controller in headless mode (no GUI), which stabilizes CI/smoke runs.
- **Adaptive usage: before vs now (short):**
  - Before: Create Adaptive op → select Base Geometry (bottom face/closed wire) → Add → Apply.
  - Now: Create Adaptive op → Apply. Fallback uses Job Model outline and depth override machines to model/stock bottom (`ZMin`).

---
Keep this document evolving—add nuances (e.g., fixture naming rules, coding standards) as the CAMX effort grows.
