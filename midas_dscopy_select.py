import os
import shutil
import pandas as pd

# === CONFIGURATION ===
xlsx_path = "/mnt/d/Naved/Data/MRA-MIDAS/midasmultimodalimagedatasetforaibasedskincancer/release_midas.xlsx"  # Path to your CSV file
images_root_dir = "/mnt/d/Naved/Data/MRA-MIDAS/all_resized"  # Directory where the image files are located
destination_dir = "/mnt/d/Naved/Data/MRA-MIDAS/dscopy_resized"  # Directory to copy the selected images to

# === SCRIPT START ===

# Load Excel
df = pd.read_excel(xlsx_path)

# Keep only rows where midas_iscontrol == 'no' AND midas_distance == 'dscope'
df = df[
    (df["midas_iscontrol"].astype(str).str.lower() == "no") &
    (df["midas_distance"].astype(str).str.lower() == "dscope")
]

# Deduplicate by midas_record_id (keep first occurrence)
df = df.drop_duplicates(subset="midas_record_id", keep="first")

# Process each row
for _, row in df.iterrows():
    image_name = str(row["midas_file_name"])
    image_src = os.path.join(images_root_dir, image_name)

    # Decide subdirectory based on diagnosis info
    midas_path = str(row.get("midas_path", "")).lower()
    

    if "benign-melanocytic nevus" in midas_path:
        subfolder = "benign"
    elif "malignant- melanoma" in midas_path:
        subfolder = "malignant"
    else:
        print(f"Skipped (no match): {image_name}")
        continue

    # Ensure subdirectory exists
    target_dir = os.path.join(destination_dir, subfolder)
    os.makedirs(target_dir, exist_ok=True)

    # Copy file
    dest_path = os.path.join(target_dir, image_name)
    if os.path.exists(image_src):
        shutil.copy2(image_src, dest_path)
        print(f"Copied {image_name} -> {subfolder}")
    else:
        print(f"Missing file: {image_name}")

print("Done.")



