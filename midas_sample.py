import os
import glob
import random
import shutil
import pandas as pd
from collections import defaultdict

# === CONFIGURATION ===
grouped_root = "/mnt/d/Naved/Data/MRA-MIDAS/grouped_resized"  # contains benign/ and malignant/
dest_root    = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized"  # destination for sampled images
sample_size_per_class = 50                                    # 50 benign + 50 malignant
random_seed = 42                                              # reproducibility

# === SCRIPT START ===
random.seed(random_seed)

def list_dscope_images(root, class_name):
    """List dscope images for a class."""
    pattern = os.path.join(root, class_name, "*", "dscope", "*")
    return [p for p in glob.glob(pattern) if os.path.isfile(p)]

def extract_record_id(file_path):
    """Extract record_id from .../<class>/<record_id>/dscope/<file>."""
    dscope_dir = os.path.dirname(file_path)        # .../<class>/<record_id>/dscope
    record_dir = os.path.dirname(dscope_dir)       # .../<class>/<record_id>
    return os.path.basename(record_dir)

def safe_copy(src, dst):
    """Copy src -> dst, avoiding overwrite by suffixing __dupN if needed."""
    base, ext = os.path.splitext(dst)
    final_dst = dst
    i = 1
    while os.path.exists(final_dst):
        final_dst = f"{base}__dup{i}{ext}"
        i += 1
    shutil.copy2(src, final_dst)
    return final_dst

def one_candidate_per_record(class_name):
    """
    Build a list of (record_id, class_name, chosen_path) where we pick exactly
    one dscope image per record_id for the given class.
    """
    all_images = list_dscope_images(grouped_root, class_name)
    if not all_images:
        print(f"[WARN] No dscope images found for '{class_name}'.")
        return []

    by_record = defaultdict(list)
    for p in all_images:
        rid = extract_record_id(p)
        by_record[rid].append(p)

    print(f"[INFO] {class_name}: {len(by_record)} records with dscope images.")
    candidates = []
    for rid, paths in by_record.items():
        chosen = random.choice(paths)  # choose one per record
        candidates.append((rid, class_name, chosen))
    return candidates

def sample_and_copy(class_name, k):
    """
    From one-per-record candidates, sample up to k records and copy images.
    Renames to <class>__<record_id>__<original_filename>.
    Returns manifest rows.
    """
    candidates = one_candidate_per_record(class_name)
    if not candidates:
        return []

    n = min(k, len(candidates))
    sampled = random.sample(candidates, n)
    print(f"[INFO] {class_name}: sampling {n} of {len(candidates)} unique-record candidates.")

    out_dir = os.path.join(dest_root, class_name)
    os.makedirs(out_dir, exist_ok=True)

    manifest_rows = []
    for rid, cls, src in sampled:
        orig_name = os.path.basename(src)
        new_name = f"{cls}__{rid}__{orig_name}"
        dst = os.path.join(out_dir, new_name)
        final_dst = safe_copy(src, dst)

        manifest_rows.append({
            "class": cls,
            "record_id": rid,
            "source_path": src,
            "dest_path": final_dst,
            "dest_filename": os.path.basename(final_dst),
        })
        print(f"[COPIED] {src} -> {final_dst}")

    return manifest_rows

def main():
    # Prepare output structure
    os.makedirs(os.path.join(dest_root, "benign"), exist_ok=True)
    os.makedirs(os.path.join(dest_root, "malignant"), exist_ok=True)

    manifest = []
    manifest += sample_and_copy("benign", sample_size_per_class)
    manifest += sample_and_copy("malignant", sample_size_per_class)

    # Save manifest
    if manifest:
        df = pd.DataFrame(manifest)
        manifest_path = os.path.join(dest_root, "sample_manifest.csv")
        df.to_csv(manifest_path, index=False)
        print(f"\n[SUMMARY] Wrote manifest to {manifest_path}")
        print(f"Benign: {(df['class']=='benign').sum()}, Malignant: {(df['class']=='malignant').sum()}")
    else:
        print("[SUMMARY] No files copied.")

if __name__ == "__main__":
    main()
