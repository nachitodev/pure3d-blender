"""
build.py — Auto-build script for io_scene_lucas_pure3d_editor_model_xml Blender addon.

Usage:
    python build.py

Output:
    io_scene_lucas_pure3d_editor_model_xml_v{VERSION}.zip
    packaged_addon.zip  (copy of the latest build, for quick installs)

Blender requires the .zip to contain a single top-level folder named
after the addon (io_scene_lucas_pure3d_editor_model_xml), with __init__.py
inside it.
"""

import os
import re
import shutil
import zipfile
import sys

# ── Config ────────────────────────────────────────────────────────────────────

ADDON_NAME    = "io_scene_lucas_pure3d_editor_model_xml"
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
ADDON_SUBDIR  = os.path.join(SCRIPT_DIR, ADDON_NAME)   # nested copy (if it exists)

# Files to include in the zip (relative to SCRIPT_DIR)
SOURCE_FILES = [
    "__init__.py",
    "import_lucas_pure3d_editor_model_xml.py",
    "export_lucas_pure3d_editor_model_xml.py",
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_version():
    """Read version tuple from bl_info in __init__.py without importing bpy."""
    init_path = os.path.join(SCRIPT_DIR, "__init__.py")
    with open(init_path, "r", encoding="utf-8") as f:
        content = f.read()
    match = re.search(r'"version"\s*:\s*\((\d+)\s*,\s*(\d+)\s*,\s*(\d+)\)', content)
    if match:
        return tuple(int(x) for x in match.groups())
    return (0, 0, 0)


def build():
    version = get_version()
    version_str = "_".join(str(v) for v in version)
    zip_name     = f"{ADDON_NAME}_v{version_str}.zip"
    zip_path     = os.path.join(SCRIPT_DIR, zip_name)
    quick_path   = os.path.join(SCRIPT_DIR, "packaged_addon.zip")

    print(f"╔══════════════════════════════════════════════════════╗")
    print(f"  Building {ADDON_NAME}")
    print(f"  Version : {'.'.join(str(v) for v in version)}")
    print(f"  Output  : {zip_name}")
    print(f"╚══════════════════════════════════════════════════════╝")

    # Validate sources exist
    missing = [f for f in SOURCE_FILES if not os.path.isfile(os.path.join(SCRIPT_DIR, f))]
    if missing:
        print(f"\n[ERROR] Missing source files: {missing}")
        sys.exit(1)

    # Remove old zip if present
    if os.path.exists(zip_path):
        os.remove(zip_path)
        print(f"  Removed old {zip_name}")

    # Create zip
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename in SOURCE_FILES:
            src = os.path.join(SCRIPT_DIR, filename)
            # Blender expects: <addon_folder>/<file>
            arcname = f"{ADDON_NAME}/{filename}"
            zf.write(src, arcname)
            print(f"  + {arcname}")

    # Also package any .py files from the nested subfolder (if it exists)
    if os.path.isdir(ADDON_SUBDIR):
        with zipfile.ZipFile(zip_path, "a", compression=zipfile.ZIP_DEFLATED) as zf:
            for fname in os.listdir(ADDON_SUBDIR):
                if fname.endswith(".py") and fname not in SOURCE_FILES:
                    src = os.path.join(ADDON_SUBDIR, fname)
                    arcname = f"{ADDON_NAME}/{fname}"
                    zf.write(src, arcname)
                    print(f"  + {arcname}  (from subfolder)")

    # Copy as packaged_addon.zip for convenience
    shutil.copy2(zip_path, quick_path)

    size_kb = os.path.getsize(zip_path) / 1024
    print(f"\n[OK] Built  →  {zip_path}  ({size_kb:.1f} KB)")
    print(f"[OK] Copied →  {quick_path}")
    print(f"\nInstall in Blender:")
    print(f"  Preferences → Add-ons → Install → select packaged_addon.zip")


if __name__ == "__main__":
    build()
