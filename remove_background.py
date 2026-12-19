"""Remove the background from every clothing photo in a folder.

Usage:
    python remove_background.py photos photos_clean
    python remove_background.py photos photos_clean --rename item

The second form calls the results item_01.png, item_02.png and so on. Use it when the
original file names say something private, such as when a photo was taken.

Each photo becomes a square PNG with a transparent background.
The original photos are never changed. Everything runs on your computer;
the model is downloaded once, the first time you run the script.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from rembg import new_session, remove
from scipy import ndimage

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()  # iPhone photos (.heic)
except ImportError:
    pass

PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
MAX_INPUT = 2000  # longest side in pixels before processing
MARGIN = 0.06  # empty space around the item


def load_photo(path):
    """Open a photo the right way up, without its hidden data (such as location)."""
    photo = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    photo.thumbnail((MAX_INPUT, MAX_INPUT), Image.LANCZOS)
    return Image.fromarray(np.asarray(photo))


def clean_mask(alpha):
    """Drop small leftovers. Keep every large part, because shoes come in pairs."""
    labels, count = ndimage.label(alpha > 40)
    if count == 0:
        return alpha
    sizes = ndimage.sum_labels(np.ones_like(labels), labels, range(1, count + 1))
    keep = [i + 1 for i, size in enumerate(sizes) if size >= 0.05 * sizes.max()]
    near = ndimage.binary_dilation(np.isin(labels, keep), iterations=3)
    return np.where(near, alpha, 0).astype(np.uint8)


def find_problems(alpha):
    """Return reasons why a person should look at this result."""
    solid = alpha > 128
    share = solid.mean()
    problems = []
    if share < 0.05:
        problems.append("very little was kept")
    if share > 0.90:
        problems.append("almost nothing was removed")
    unsure = ((alpha > 40) & (alpha < 215)).sum() / max((alpha > 40).sum(), 1)
    if unsure > 0.12:
        problems.append("parts of the item are half transparent")
    edges = [solid[0], solid[-1], solid[:, 0], solid[:, -1]]
    if any(edge.mean() > 0.15 for edge in edges):
        problems.append("the item is cut off by the edge of the photo")
    return problems


def crop_to_square(image, size):
    """Center the item on a transparent square."""
    box = image.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    item = image.crop(box)
    side = round(max(item.size) * (1 + 2 * MARGIN))
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(item, ((side - item.width) // 2, (side - item.height) // 2))
    if side > size:
        square = square.resize((size, size), Image.LANCZOS)
    return square


def process(path, session, size):
    photo = load_photo(path)
    alpha = clean_mask(np.asarray(remove(photo, session=session, only_mask=True)))
    if not (alpha > 40).any():
        return photo, None, ["no item was found"]
    result = photo.copy()
    result.putalpha(Image.fromarray(alpha))
    return photo, crop_to_square(result, size), find_problems(alpha)


def save_check_sheet(rows, path, cell=260):
    """Save before and after side by side, so that all photos can be checked at once."""
    columns = 3
    height = cell + 24
    lines = -(-len(rows) // columns)
    sheet = Image.new("RGB", (columns * cell * 2, lines * height), "white")
    draw = ImageDraw.Draw(sheet)
    for number, (name, photo, result, problems) in enumerate(rows):
        x = number % columns * cell * 2
        y = number // columns * height
        before = ImageOps.contain(photo, (cell - 10, cell - 10))
        sheet.paste(before, (x + 5, y + 5))
        draw.rectangle((x + cell, y, x + 2 * cell - 6, y + cell - 1), fill="#E4E9E4")
        if result is not None:
            after = ImageOps.contain(result, (cell - 10, cell - 10))
            sheet.paste(after, (x + cell + 2, y + 5), after)
        label = f"{number + 1}. " + name.encode("ascii", "replace").decode()
        draw.text((x + 5, y + cell + 4), label, fill="#B00020" if problems else "black")
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description="Remove the background from clothing photos.")
    parser.add_argument("input", type=Path, help="folder with your photos")
    parser.add_argument("output", type=Path, help="folder for the clean photos")
    parser.add_argument("--model", default="u2net", help="rembg model name")
    parser.add_argument("--rename", metavar="WORD", help="call the results WORD_01.png, WORD_02.png and so on")
    parser.add_argument("--size", type=int, default=900, help="largest output side in pixels")
    args = parser.parse_args()

    if not args.input.is_dir():
        sys.exit(f"Folder not found: {args.input}")
    if args.input.resolve() == args.output.resolve():
        sys.exit("Choose a different output folder, so that your originals stay safe.")
    photos = sorted(p for p in args.input.iterdir() if p.suffix.lower() in PHOTO_TYPES)
    if not photos:
        sys.exit(f"No photos in {args.input}. Accepted: {', '.join(sorted(PHOTO_TYPES))}")

    args.output.mkdir(parents=True, exist_ok=True)
    session = new_session(args.model)
    rows, used = [], set()
    for path in photos:
        try:
            photo, result, problems = process(path, session, args.size)
        except OSError as error:
            print(f"SKIPPED {path.name}: cannot open this file ({error})")
            continue
        if result is not None:
            # Two photos may share a name, such as 1.jpg and 1.png.
            name = path.stem if path.stem not in used else path.name.replace(".", "_")
            if args.rename:
                name = f"{args.rename}_{len(rows) + 1:02}"
            used.add(name)
            result.save(args.output / f"{name}.png")
        note = f"CHECK: {'; '.join(problems)}" if problems else "ok"
        rows.append((path.name, photo, result, problems))
        print(f"{len(rows)}. {path.name}{f' -> {name}.png' if result is not None else ''}: {note}")

    if rows:
        save_check_sheet(rows, args.output / "_check.png")
        flagged = sum(bool(row[3]) for row in rows)
        print(f"\n{len(rows)} photos, {flagged} to check. See {args.output / '_check.png'}")


if __name__ == "__main__":
    main()
