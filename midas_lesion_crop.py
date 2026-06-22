import os
import cv2
import glob
import numpy as np
from tqdm import tqdm

# ---------------- CONFIGURATION ----------------
# input_dir   = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original/benign"       # folder of images
# output_dir  = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original_cropped/benign"           # output folder
# benign 
# input_list  = ['__27__s-prd-618853435.jpg', 
            # '__46__s-prd-420075868.jpg', '__69__s-prd-431399964.jpg', 
            # '__85__s-prd-450548686.jpg', '__101__s-prd-460859781.jpg', 
            # '__117__s-prd-465587873.jpg', '__120__s-prd-468118682.jpg', 
            # '__139__s-prd-479020533.jpg', '__298__s-prd-553560061.jpg', 
            # '__312__s-prd-560604892.jpg', '__317__s-prd-556935259.jpg', 
            # '__622__s-prd-704376909.jpg'
            # ]  
#------------------------------------------------------------------------------
input_dir   = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original/malignant"       # folder of images
output_dir  = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original_cropped/malignant"           # output folder
            
# malignant           
input_list = [
    '__93__s-prd-770122804.jpg',
    '__98__s-prd-700808927.jpg',
    '__152__s-prd-484588906.jpg',    
    '__359__s-prd-593677931.jpg',
    '__385__s-prd-612095509.jpg',
    '__512__s-prd-663361738.jpg',
    '__616__s-prd-700853950.jpg',
    '__659__s-prd-725967589.jpg',
    '__790__s-prd-812956099.jpg'
]

#------------------------------------------------------------------------------            

exts        = [".jpg", ".jpeg", ".png"]          # allowed extensions
pad         = 12                                 # padding around bbox
min_area    = 500                                # minimum lesion area to keep
use_grabcut = True #False                              # set True for GrabCut refinement
save_mask   = False                                # save masks?
save_overlay= False                                # save overlays?
# ------------------------------------------------


def read_image(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Could not read image: {path}")
    return img

def ensure_dir(p):
    os.makedirs(p, exist_ok=True)

def largest_component(mask):
    num, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), connectivity=8)
    if num <= 1:
        return mask
    idx = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    return (labels == idx).astype(np.uint8) * 255

def center_bias_mask(shape, shrink=0.90):
    h, w = shape[:2]
    cy, cx = h / 2.0, w / 2.0
    r = min(cx, cy) * shrink
    Y, X = np.ogrid[:h, :w]
    dist = np.sqrt((X - cx)**2 + (Y - cy)**2)
    return (dist <= r).astype(np.uint8) * 255

def morphology_clean(mask, k_close=7, k_open=5):
    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_close, k_close))
    kernel_open  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_open,  k_open))
    m = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_close)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN,  kernel_open)
    return m

def bbox_from_mask(mask, pad=10):
    ys, xs = np.where(mask > 0)
    if len(xs) == 0 or len(ys) == 0:
        return None
    x1, x2 = int(xs.min()), int(xs.max())
    y1, y2 = int(ys.min()), int(ys.max())
    h, w = mask.shape[:2]
    return max(0, x1 - pad), max(0, y1 - pad), min(w - 1, x2 + pad), min(h - 1, y2 + pad)

def overlay_mask(img_bgr, mask, alpha=0.35):
    color = (0, 255, 0)
    overlay = img_bgr.copy()
    overlay[mask > 0] = (overlay[mask > 0] * (1 - alpha) + np.array(color) * alpha).astype(np.uint8)
    return overlay

def initial_lesion_mask(img_bgr, center_shrink=0.92):
    blur = cv2.GaussianBlur(img_bgr, (5, 5), 0)
    hsv  = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)
    H, S, V = cv2.split(hsv)

    _, s_otsu = cv2.threshold(S, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    v_thresh = np.percentile(V.flatten(), 35)
    _, v_low = cv2.threshold(V, int(v_thresh), 255, cv2.THRESH_BINARY_INV)

    cand = cv2.bitwise_or(s_otsu, v_low)
    cand = cv2.bitwise_and(cand, center_bias_mask(cand.shape, shrink=center_shrink))
    cand = morphology_clean(cand, k_close=9, k_open=5)
    return largest_component(cand)

def segment_lesion(img_bgr, use_grabcut=False):
    return initial_lesion_mask(img_bgr)

def process_image(path, out_dir, pad=12, min_area=500, use_grabcut=False, save_mask=False, save_overlay=False):
    img = read_image(path)
    mask = segment_lesion(img, use_grabcut=use_grabcut)

    if cv2.countNonZero(mask) < min_area:
        return False, "mask_too_small"

    bb = bbox_from_mask(mask, pad=pad)
    if bb is None:
        return False, "no_bbox"
    x1, y1, x2, y2 = bb
    crop = img[y1:y2+1, x1:x2+1].copy()

    base = os.path.splitext(os.path.basename(path))[0]
    crop_path = os.path.join(out_dir, f"{base}.jpg")
    ensure_dir(os.path.dirname(crop_path))
    cv2.imwrite(crop_path, crop)

    if save_mask:
        mask_dir = os.path.join(out_dir, "masks")
        ensure_dir(mask_dir)
        cv2.imwrite(os.path.join(mask_dir, f"{base}_mask.png"), mask)

    if save_overlay:
        ov_dir = os.path.join(out_dir, "overlays")
        ensure_dir(ov_dir)
        ov = overlay_mask(img, mask)
        cv2.imwrite(os.path.join(ov_dir, f"{base}_overlay.jpg"), ov)

    return True, crop_path


# ---------------- MAIN ----------------
if __name__ == "__main__":
    ensure_dir(output_dir)

    if input_list:  # use explicit list of images
        input_list = [os.path.join(input_dir, x) for x in input_list]
        img_paths = input_list
    else:  # else read from directory
        img_paths = [p for p in glob.glob(os.path.join(input_dir, "**", "*"), recursive=True)
                     if os.path.isfile(p) and os.path.splitext(p)[1].lower() in exts]

    successes, failures = 0, 0
    for p in tqdm(img_paths, desc="Cropping lesions"):
        ok, info = process_image(
            p,
            out_dir=output_dir,
            pad=pad,
            min_area=min_area,
            use_grabcut=use_grabcut,
            save_mask=save_mask,
            save_overlay=save_overlay
        )
        if ok: successes += 1
        else: failures += 1

    print(f"Done. Success: {successes}, Failures: {failures}")
