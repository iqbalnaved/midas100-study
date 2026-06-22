#!/usr/bin/env python3
import os
import sys
import argparse
from pathlib import Path
from PIL import Image, ImageOps

# Compatible LANCZOS import for both old/new Pillow
try:
    LANCZOS = Image.Resampling.LANCZOS  # Pillow >= 10
except AttributeError:
    LANCZOS = Image.LANCZOS             # Pillow < 10

VALID_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

def process_image(src_path: Path, dst_path: Path, overwrite: bool = True, jpeg_quality: int = 95):
    # Ensure destination parent exists
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if dst_path.exists() and not overwrite:
        return

    with Image.open(src_path) as im:
        # Respect EXIF orientation if present
        im = ImageOps.exif_transpose(im)

        w, h = im.size

        # "Flip the dimension": if portrait (w < h), rotate 90° so width >= height
        if w < h:
            im = im.rotate(90, expand=True)
            w, h = im.size

        # Resize so width = 500, keep aspect ratio
        target_w = 500
        if w != target_w:
            scale = target_w / float(w)
            target_h = max(1, int(round(h * scale)))
            im = im.resize((target_w, target_h), resample=LANCZOS)

        # Preserve format by extension; default to PNG if unknown
        ext = src_path.suffix.lower()
        fmt = {
            ".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG",
            ".bmp": "BMP", ".tif": "TIFF", ".tiff": "TIFF", ".webp": "WEBP"
        }.get(ext, "PNG")

        save_kwargs = {}
        if fmt == "JPEG":
            save_kwargs.update(dict(quality=jpeg_quality, optimize=True))
        if fmt == "PNG":
            save_kwargs.update(dict(optimize=True))

        im.save(dst_path, format=fmt, **save_kwargs)

def main():
    p = argparse.ArgumentParser(
        description="Rotate portrait images to landscape (if needed) and resize to width=500 using LANCZOS."
    )
    p.add_argument("src_dir", type=Path, help="Source directory of images")
    p.add_argument("dst_dir", type=Path, help="Destination directory to save processed images")
    p.add_argument("--recursive", "-r", action="store_true", help="Recurse into subdirectories")
    p.add_argument("--no-overwrite", action="store_true", help="Skip files that already exist at destination")
    p.add_argument("--quality", type=int, default=95, help="JPEG quality (default: 95)")
    args = p.parse_args()

    if not args.src_dir.is_dir():
        print(f"Error: {args.src_dir} is not a directory.", file=sys.stderr)
        sys.exit(1)

    src_dir = args.src_dir.resolve()
    dst_dir = args.dst_dir.resolve()
    dst_dir.mkdir(parents=True, exist_ok=True)

    if args.recursive:
        files = [p for p in src_dir.rglob("*") if p.suffix.lower() in VALID_EXTS and p.is_file()]
    else:
        files = [p for p in src_dir.iterdir() if p.suffix.lower() in VALID_EXTS and p.is_file()]

    total = len(files)
    if total == 0:
        print("No images found to process.")
        return

    for i, src_path in enumerate(files, 1):
        # Mirror relative structure when recursive; otherwise flatten into dst_dir
        rel = src_path.relative_to(src_dir) if args.recursive else src_path.name
        dst_path = dst_dir / rel

        try:
            process_image(src_path, dst_path, overwrite=not args.no_overwrite, jpeg_quality=args.quality)
        except Exception as e:
            print(f"[{i}/{total}] ERROR processing {src_path}: {e}", file=sys.stderr)
        else:
            print(f"[{i}/{total}] Saved -> {dst_path}")

if __name__ == "__main__":
    main()
