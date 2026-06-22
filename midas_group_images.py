import os
import re
import shutil
import pandas as pd

# === CONFIGURATION ===
xlsx_path = "/mnt/d/Naved/Data/MRA-MIDAS/midasmultimodalimagedatasetforaibasedskincancer/release_midas.xlsx"  # Path to your CSV file
images_root_dir = "/mnt/d/Naved/Data/MRA-MIDAS/midasmultimodalimagedatasetforaibasedskincancer/"  # Directory where the image files are located
destination_dir = "/mnt/d/Naved/Data/MRA-MIDAS/grouped_original"  # Directory to copy the selected images to

# --- Options ---
malignant_priority = True   # If a record matches both benign and malignant, assign malignant

# === SCRIPT START ===

# Load Excel
df = pd.read_excel(xlsx_path)

# Ensure needed columns exist
required_cols = ["midas_record_id", "midas_file_name", "midas_path", "midas_distance", "midas_iscontrol"]
for col in required_cols:
    if col not in df.columns:
        raise ValueError(f"Missing required column: {col}")

# Normalize text
df["midas_path"] = df["midas_path"].astype(str).str.lower().str.strip()
df["midas_distance"] = df["midas_distance"].astype(str).str.lower().str.strip()
df["midas_iscontrol"] = df["midas_iscontrol"].astype(str).str.lower().str.strip()

# Exclude rows where midas_iscontrol == 'yes'
df = df[df["midas_iscontrol"] != "yes"]

# Regex patterns
pat_benign = r"benign\s*-\s*melanocytic\s+nevus"
pat_malignant = r"malignant\s*-\s*melanoma"

has_benign = df["midas_path"].str.contains(pat_benign, regex=True, na=False)
has_malignant = df["midas_path"].str.contains(pat_malignant, regex=True, na=False)

# Keep only rows with benign or malignant
df = df[has_benign | has_malignant].copy()

# Assign row-level label
df["row_label"] = df.apply(
    lambda r: "malignant" if re.search(pat_malignant, r["midas_path"]) else
              ("benign" if re.search(pat_benign, r["midas_path"]) else None),
    axis=1
)

# Assign record-level label with malignant priority
def label_for_group(g):
    labels = set(g["row_label"].dropna().unique().tolist())
    if "malignant" in labels and "benign" in labels:
        return "malignant" if malignant_priority else "benign"
    return "malignant" if "malignant" in labels else "benign"

record_labels = df.groupby("midas_record_id").apply(label_for_group).rename("record_label")
df = df.merge(record_labels, on="midas_record_id", how="left")

# Prepare destination parent folders
for parent in ["benign", "malignant"]:
    os.makedirs(os.path.join(destination_dir, parent), exist_ok=True)

# Copy files
copied, missing = 0, 0
for record_id, g in df.groupby("midas_record_id"):
    record_label = g["record_label"].iloc[0]
    record_dir = os.path.join(destination_dir, record_label, str(record_id))

    for _, row in g.iterrows():
        fname = str(row["midas_file_name"])
        src = os.path.join(images_root_dir, fname)

        # dscope or non-dscope
        subdir = "dscope" if row["midas_distance"] == "dscope" else "non-dscope"
        target_dir = os.path.join(record_dir, subdir)
        os.makedirs(target_dir, exist_ok=True)

        dst = os.path.join(target_dir, fname)

        if os.path.exists(src):
            shutil.copy2(src, dst)
            copied += 1
            print(f"[Copied] {fname} -> {record_label}/{record_id}/{subdir}")
        else:
            missing += 1
            print(f"[Missing] {fname}")

print("\n=== SUMMARY ===")
print(f"Records grouped: {df['midas_record_id'].nunique()}")
print(f"Files copied: {copied}")
print(f"Missing files: {missing}")
