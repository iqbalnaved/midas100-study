import os
import glob
import random
import shutil
from collections import defaultdict

# === CONFIGURATION ===
grouped_root   = "/mnt/d/Naved/Data/MRA-MIDAS/grouped_resized"   # source tree with benign|malignant/<record_id>/dscope/*
dest_root      = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized"   # existing sampled tree (to EXCLUDE duplicates by original filename)
resampled_root = "/mnt/d/Naved/Data/MRA-MIDAS/resampled_resized" # NEW separate tree to save resampled images
sample_size_per_class = 50                                       # 50 benign + 50 malignant
random_seed = 42

# === SCRIPT START ===
random.seed(random_seed)

def list_dscope_images(root, class_name):
    """List all dscope images for a class."""
    pattern = os.path.join(root, class_name, "*", "dscope", "*")
    return [p for p in glob.glob(pattern) if os.path.isfile(p)]

def extract_record_id(file_path):
    """Extract record_id from .../<class>/<record_id>/dscope/<file>."""
    dscope_dir = os.path.dirname(file_path)        # .../<class>/<record_id>/dscope
    record_dir = os.path.dirname(dscope_dir)       # .../<class>/<record_id>
    return os.path.basename(record_dir)

def safe_copy(src, dst):
    """Copy src -> dst; avoid overwrites by appending __dupN if needed."""
    base, ext = os.path.splitext(dst)
    final_dst = dst
    i = 1
    while os.path.exists(final_dst):
        final_dst = f"{base}__dup{i}{ext}"
        i += 1
    shutil.copy2(src, final_dst)
    return final_dst

def get_already_sampled_originals(class_name):
    """
    Return a set of original filenames already present in dest_root/class_name.
    We assume files there are named like <class>__<record_id>__<original_filename>.
    """
    out_dir = os.path.join(dest_root, class_name)
    files = [f for f in glob.glob(os.path.join(out_dir, "*")) if os.path.isfile(f)]
    originals = set()
    for f in files:
        name = os.path.basename(f)
        # Extract the tail after two '__' parts if present; else use full name
        parts = name.split("__", 2)
        originals.add(parts[-1] if len(parts) >= 3 else name)
    return originals

def sample_new_images(class_name, k):
    """
    Build candidates: one fresh (not previously sampled) dscope image per record.
    Then sample up to k of those candidates and copy into resampled_root/class_name,
    renaming to <class>__<record_id>__<original_filename>.
    """
    all_images = list_dscope_images(grouped_root, class_name)
    if not all_images:
        print(f"[WARN] No dscope images found for '{class_name}'.")
        return 0

    # Group images by record_id
    by_record = defaultdict(list)
    for p in all_images:
        rid = extract_record_id(p)
        by_record[rid].append(p)

    # Exclude previously sampled originals (in dest_root)
    already = get_already_sampled_originals(class_name)
    print(f"[INFO] {class_name}: {len(already)} original filename(s) already in {dest_root}/{class_name}")

    # Build one fresh candidate per record (if available)
    candidates = []
    for rid, paths in by_record.items():
        fresh = [p for p in paths if os.path.basename(p) not in already]
        if fresh:
            chosen = random.choice(fresh)  # pick one per record
            candidates.append((rid, chosen))

    if not candidates:
        print(f"[WARN] No fresh candidates available for {class_name}.")
        return 0

    n = min(k, len(candidates))
    sampled = random.sample(candidates, n)
    print(f"[INFO] {class_name}: resampling {n} of {len(candidates)} fresh record-level candidates.")

    # Ensure output dir exists
    out_dir = os.path.join(resampled_root, class_name)
    os.makedirs(out_dir, exist_ok=True)

    # Copy with renaming
    copied = 0
    for rid, src in sampled:
        orig_name = os.path.basename(src)
        new_name = f"{class_name}__{rid}__{orig_name}"
        dst = os.path.join(out_dir, new_name)
        safe_copy(src, dst)
        copied += 1
        print(f"[COPIED] {src} -> {dst}")

    return copied

def main():
    os.makedirs(os.path.join(resampled_root, "benign"), exist_ok=True)
    os.makedirs(os.path.join(resampled_root, "malignant"), exist_ok=True)

    copied_benign = sample_new_images("benign", sample_size_per_class)
    copied_malig  = sample_new_images("malignant", sample_size_per_class)

    print("\n=== SUMMARY ===")
    print(f"Benign copied:    {copied_benign}")
    print(f"Malignant copied: {copied_malig}")
    print(f"Saved under: {resampled_root}")

if __name__ == "__main__":
    main()
