import os
import pandas as pd

# ================== CONFIG ==================
image_root = "/mnt/d/Naved/Data/MRA-MIDAS/sample_original_manual_crop/"   # directory containing images (with subdirs)
xlsx_path = "/mnt/d/Naved/Data/MRA-MIDAS/midasmultimodalimagedatasetforaibasedskincancer/release_midas.xlsx"  # input CSV (must have midas_record_id, midas_file_name)
output_csv = "/mnt/d/Naved/Data/MRA-MIDAS/sample_original_manual_crop/midas100_metadata.csv"
valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}  # allowed extensions
# ============================================

# Step 1: collect all image filenames under directory
image_filenames = []
for root, _, files in os.walk(image_root):
    for file in files:
        image_filenames.append(file)

print(f"Found {len(image_filenames)} image files")

# Step 2: load Excel file
df = pd.read_excel(xlsx_path, dtype=str)

# Step 3: match each row to an image filename
image_set = set(image_filenames)
matched_rows = []

for _, row in df.iterrows():
    record_id = str(row["midas_record_id"])
    file_name = str(row["midas_file_name"])
    candidate = f"__{record_id}__{file_name}"
    if candidate in image_set:
        row["imagename"] = candidate
        matched_rows.append(row)

# Step 4: Create DataFrame with matched rows only
filtered_df = pd.DataFrame(matched_rows)

# Step 5: Save to CSV
filtered_df.to_csv(output_csv, index=False)
print(f"Saved {len(filtered_df)} matched rows to: {output_csv}")

