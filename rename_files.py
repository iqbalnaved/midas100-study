import os

def remove_string_from_filenames(root_dir, remove_str, recursive=True):
    """
    Removes a given string from all file names under a directory.

    Parameters:
    -----------
    root_dir : str
        Path to the directory containing files.
    remove_str : str
        The string to remove from file names.
    recursive : bool
        If True, process files in all subdirectories too. Default = True.
    """
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if remove_str in filename:
                old_path = os.path.join(dirpath, filename)
                new_filename = filename.replace(remove_str, "")
                new_path = os.path.join(dirpath, new_filename)

                # Rename the file
                os.rename(old_path, new_path)
                print(f"Renamed: {old_path} → {new_path}")

        if not recursive:
            break  # only process the top-level directory

# ==== Example usage ====
# root_directory = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized/malignant"
# string_to_remove = "malignant"  # for example
# remove_string_from_filenames(root_directory, string_to_remove, recursive=True)


# root_directory = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized/benign"
# string_to_remove = "benign"  # for example
# remove_string_from_filenames(root_directory, string_to_remove, recursive=True)

# root_directory = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized_labeled/malignant"
# string_to_remove = "malignant"  # for example
# remove_string_from_filenames(root_directory, string_to_remove, recursive=True)


# root_directory = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_resized_labeled/benign"
# string_to_remove = "benign"  # for example
# remove_string_from_filenames(root_directory, string_to_remove, recursive=True)

root_directory = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original_cropped/malignant"
string_to_remove = "crop"  # for example
remove_string_from_filenames(root_directory, string_to_remove, recursive=False)
