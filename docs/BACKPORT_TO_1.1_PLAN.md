# CAMX Backport to FreeCAD 1.1 Plan

## Goal
Backport all 5 CAMX improvements from FreeCAD 1.2 dev to stable FreeCAD 1.1 release to avoid GUI instability.

## Why Backport?
- Headless tests confirm all fixes work perfectly (pocket islands: 0 collisions!)
- FreeCAD 1.2 dev has GUI stability issues  
- FreeCAD 1.1 release is stable production branch
- All CAMX changes are CAM-module specific with minimal dependencies

## Commits to Backport (in order)

### 1. Adaptive Stock (`camx/adaptive-stock`)
- **Commits**: 
  - `275eb4f899` - CAMX: Adaptive stock uses polygon-with-holes + smoke test
  - `9a86ba30fb` - CAMX: Adaptive legacy fallback + loop topology + depth defaults
- **Files Modified**: 
  - `src/Mod/CAM/Path/Op/Adaptive.py`
  - `src/Mod/CAM/PathScripts/PathUtils.py`
  - `tools/tests/cam_smoke_adaptive_stock.py` (test file)
- **Impact**: Enables stock-only clearing without Base geometry

### 2. Helix Epsilon (`camx/helix-epsilon`)
- **Commits**:
  - `21a0099b8d` - CAMX: Helix/plunge epsilon guards & fallback logic
  - `d01d06c95e` - CAMX: Fix helix smoke test - handle None self.model
- **Files Modified**:
  - `src/Mod/CAM/Path/Op/CircularHoleBase.py`
  - `src/Mod/CAM/Path/Base/Generator/helix.py`
  - `tools/tests/cam_smoke_helix.py` (test file)
- **Impact**: Floating-point tolerance + robust fallback to plunge

### 3. Base Preflight (`camx/base-preflight`)
- **Commit**: `3fbc889d2b` - CAMX: Base preflight checks for Safe/Clearance heights
- **Files Modified**:
  - `src/Mod/CAM/Path/Op/Base.py`
- **Impact**: Validation warnings for unsafe height configurations

### 4. Post Safety (`camx/post-safety`)
- **Commit**: `0bf20a71ce` - CAM: Post-safety standardization - remove duplicate SAFETYBLOCK
- **Files Modified**:
  - `src/Mod/CAM/Path/Post/UtilsExport.py`
  - `tools/tests/cam_smoke_post_safety.py` (test file)
- **Impact**: Fixes duplicate safety blocks + adds validation warnings

### 5. Pocket Islands (`camx/pocket-islands`) **[C++ - CRITICAL]**
- **Commit**: `0a1cf619d3` - CAM: Fix pocket islands toolpath collisions via per-wire offset
- **Files Modified**:
  - `src/Mod/CAM/libarea/AreaClipper.cpp` (C++ - requires rebuild!)
  - `tools/tests/cam_smoke_pocket_islands.py` (test file)
  - `tools/tests/cam_test_suite.py` (test framework)
- **Impact**: Fixes 27 collision points → 0 collisions (100% success!)

## Backport Strategy

### Option A: All-in-One Branch (Recommended)
Create single `camx/all-fixes-v1.1` branch with all commits:

```bash
git checkout -b camx/all-fixes-v1.1 upstream/releases/FreeCAD-1-1
git cherry-pick 275eb4f899  # Adaptive stock 1
git cherry-pick 9a86ba30fb  # Adaptive stock 2  
git cherry-pick 21a0099b8d  # Helix epsilon 1
git cherry-pick d01d06c95e  # Helix epsilon 2
git cherry-pick 3fbc889d2b  # Base preflight
git cherry-pick 0bf20a71ce  # Post-safety
git cherry-pick 0a1cf619d3  # Pocket islands (C++)

