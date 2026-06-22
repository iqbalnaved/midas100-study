# How it works
# Drag Left Mouse Button to draw a box. Release to “stage” it.
# Keys:
# s → save current staged boxes (stays on the same image; good for multiple crops).
# Enter → save and advance to next image.
# u → undo last box; 
# r → reset all boxes for the image.
# n → skip without saving; 
# q/Esc → quit.
# The preview is scaled to fit your screen, but crops are saved in original resolution (coordinates are mapped back).
import os
import glob
import cv2
import numpy as np

# ==================== CONFIG ====================
# benign 
# input_dir   = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original/benign"       # folder of images
# output_dir  = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original_cropped/benign"           # output folder
# input_list  = ['__27__s-prd-618853435.jpg', 
            # '__46__s-prd-420075868.jpg', '__69__s-prd-431399964.jpg', 
            # '__85__s-prd-450548686.jpg', '__101__s-prd-460859781.jpg', 
            # '__117__s-prd-465587873.jpg', '__120__s-prd-468118682.jpg', 
            # '__139__s-prd-479020533.jpg', '__298__s-prd-553560061.jpg', 
            # '__312__s-prd-560604892.jpg', '__317__s-prd-556935259.jpg', 
            # '__622__s-prd-704376909.jpg'
            # ]  
#------------------------------------------------------------------------------
# malignant           
input_dir   = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original/malignant"       # folder of images
output_dir  = "/mnt/d/Naved/Data/MRA-MIDAS/sampled_original_cropped/malignant"           # output folder
            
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


#------------------------------------------------------------------
exts       = [".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"]

suffix     = ""     # appended to filename
allow_multi_crops = True # multiple boxes per image (press 's' to save and keep going)

# display sizing (window shows a scaled preview; crops saved in ORIGINAL resolution)
max_disp_w = 1400
max_disp_h = 900
# =================================================

input_list = [os.path.join(input_dir, x) for x in input_list]

os.makedirs(output_dir, exist_ok=True)

def list_images():
    if input_list:
        return input_list
    paths = [p for p in glob.glob(os.path.join(input_dir, "**", "*"), recursive=True)
             if os.path.isfile(p) and os.path.splitext(p)[1].lower() in exts]
    paths.sort()
    return paths

class Cropper:
    def __init__(self, img_path):
        self.img_path = img_path
        self.img_bgr = cv2.imread(img_path, cv2.IMREAD_COLOR)
        if self.img_bgr is None:
            raise ValueError(f"Could not read {img_path}")
        self.h, self.w = self.img_bgr.shape[:2]

        # compute display scale
        scale = min(max_disp_w / self.w, max_disp_h / self.h, 1.0)
        self.disp_scale = scale
        self.disp_w, self.disp_h = int(self.w * scale), int(self.h * scale)

        self.preview = cv2.resize(self.img_bgr, (self.disp_w, self.disp_h), interpolation=cv2.INTER_AREA)
        self.preview_draw = self.preview.copy()

        self.dragging = False
        self.start = None
        self.end = None
        self.boxes = []  # store boxes in ORIGINAL coords (x1,y1,x2,y2)

    def disp_to_orig(self, x, y):
        inv = 1.0 / self.disp_scale
        ox = int(round(x * inv))
        oy = int(round(y * inv))
        ox = max(0, min(self.w - 1, ox))
        oy = max(0, min(self.h - 1, oy))
        return ox, oy

    def on_mouse(self, event, x, y, flags, param):
        self.preview_draw = self.preview.copy()

        if event == cv2.EVENT_LBUTTONDOWN:
            self.dragging = True
            self.start = (x, y)
            self.end = (x, y)

        elif event == cv2.EVENT_MOUSEMOVE and self.dragging:
            self.end = (x, y)

        elif event == cv2.EVENT_LBUTTONUP:
            self.dragging = False
            self.end = (x, y)
            self._commit_current_box()

        # redraw current box and all saved boxes
        self._draw_boxes()

    def _commit_current_box(self):
        if self.start is None or self.end is None:
            return
        x1, y1 = self.start
        x2, y2 = self.end
        if abs(x2 - x1) < 5 or abs(y2 - y1) < 5:
            return  # too small / accidental
        # normalize
        dx1, dy1 = min(x1, x2), min(y1, y2)
        dx2, dy2 = max(x1, x2), max(y1, y2)
        # map to original
        ox1, oy1 = self.disp_to_orig(dx1, dy1)
        ox2, oy2 = self.disp_to_orig(dx2, dy2)
        # enforce bounds & nonzero size
        if ox2 <= ox1 or oy2 <= oy1:
            return
        self.boxes.append((ox1, oy1, ox2, oy2))

    def _draw_boxes(self):
        # draw committed boxes
        for (ox1, oy1, ox2, oy2) in self.boxes:
            x1 = int(round(ox1 * self.disp_scale))
            y1 = int(round(oy1 * self.disp_scale))
            x2 = int(round(ox2 * self.disp_scale))
            y2 = int(round(oy2 * self.disp_scale))
            cv2.rectangle(self.preview_draw, (x1, y1), (x2, y2), (0, 255, 0), 2)

        # draw live box (if dragging)
        if self.dragging and self.start and self.end:
            x1, y1 = self.start
            x2, y2 = self.end
            cv2.rectangle(self.preview_draw, (x1, y1), (x2, y2), (255, 200, 0), 2)

    def save_crops(self):
        base = os.path.splitext(os.path.basename(self.img_path))[0]
        saved_paths = []
        if not self.boxes:
            return saved_paths
        for i, (x1, y1, x2, y2) in enumerate(self.boxes, start=1):
            crop = self.img_bgr[y1:y2, x1:x2].copy()
            name = f"{base}{suffix}.jpg" if len(self.boxes) == 1 else f"{base}{suffix}_{i}.jpg"
            out_path = os.path.join(output_dir, name)
            cv2.imwrite(out_path, crop)
            saved_paths.append(out_path)
        return saved_paths

def help_overlay(img, path, n_saved, allow_multi):
    out = img.copy()
    msg1 = f"{os.path.basename(path)}  |  Drag: draw box  |  s: save  |  r: reset box(es)  |  u: undo  |  n: next  |  q/ESC: quit"
    if allow_multi:
        msg1 = msg1.replace("s: save", "s: save (keep adding)")
        msg2 = "ENTER: save & next"
    else:
        msg2 = "ENTER: save & next (single box)"
    msg3 = f"Saved boxes: {n_saved}"
    for i, msg in enumerate([msg1, msg2, msg3]):
        y = 25 + i*24
        cv2.rectangle(out, (5, y-18), (5 + 12*len(msg), y+6), (0,0,0), -1)
        cv2.putText(out, msg, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255,255,255), 1, cv2.LINE_AA)
    return out

def main():
    paths = list_images()
    if not paths:
        print("No images found.")
        return

    cv2.namedWindow("Crop", cv2.WINDOW_NORMAL)
    i = 0
    while i < len(paths):
        c = Cropper(paths[i])
        cv2.setMouseCallback("Crop", c.on_mouse)

        while True:
            show = help_overlay(c.preview_draw, c.img_path, len(c.boxes), allow_multi_crops)
            cv2.imshow("Crop", show)
            key = cv2.waitKey(20) & 0xFF

            if key in (ord('q'), 27):  # q or ESC
                cv2.destroyAllWindows()
                return

            elif key == ord('r'):  # reset all boxes for this image
                c.boxes = []

            elif key == ord('u'):  # undo last
                if c.boxes:
                    c.boxes.pop()

            elif key == ord('s'):  # save crops but stay on same image (multi-crop mode)
                saved = c.save_crops()
                if saved:
                    print("Saved:", *saved, sep="\n  ")
                if not allow_multi_crops:
                    # move on if only one crop allowed
                    break

            elif key in (10, 13):  # Enter: save and go next
                saved = c.save_crops()
                if saved:
                    print("Saved:", *saved, sep="\n  ")
                i += 1
                break

            elif key == ord('n'):  # skip to next without saving
                i += 1
                break

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
