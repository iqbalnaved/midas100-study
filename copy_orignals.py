import os
import shutil
from pathlib import Path

# === set your paths here ===
source_dir = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized/benign/" # resized 
other_dir  = "/mnt/d/Naved/Data/MRA-MIDAS/midasmultimodalimagedatasetforaibasedskincancer/" # original 
dest_dir   = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original/benign/" # renamed originals 

for root, _, files in os.walk(source_dir):
    for fname in files:
        # skip files without double underscores
        if "__" not in fname:
            continue

        # split on "__" and take the last part (original name)
        original_name = fname.split("__")[-1]

        # full path of that file inside other_dir
        other_path = Path(other_dir) / original_name
        if not other_path.exists():
            print(f"Missing: {original_name}")
            continue

        # mirror directory structure of source
        rel_path = os.path.relpath(root, source_dir)
        dest_path = Path(dest_dir) / rel_path
        dest_path.mkdir(parents=True, exist_ok=True)

        # copy but keep the SOURCE filename (with __1__ prefix)
        shutil.copy2(other_path, dest_path / fname)
        print(f"Copied {other_path} -> {dest_path / fname}")
