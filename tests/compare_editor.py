"""Compare matched render_editor.sh and editor_controls.cjs captures (Pillow)."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageChops


def unchanged(before, after, box, size):
    with Image.open(before) as a, Image.open(after) as b:
        if a.size != b.size or a.size != size:
            raise ValueError(f"{before.name} mismatched dimensions {a.size} {b.size}")
        left, top, right, bottom = box
        if not (0 <= left < right <= a.width and 0 <= top < bottom <= a.height):
            raise ValueError(f"{before.name} invalid photo bounds {box}")
        diff = ImageChops.difference(a.crop(box).convert("RGB"), b.crop(box).convert("RGB"))
        if diff.getbbox():
            raise ValueError(f"{before.name} changed pixels inside photo at {diff.getbbox()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mac_before", "mac_after", "web_before", "web_after"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for w, h in ((760, 590), (1170, 800)):
        # Orion is square at Fit. A 318 pt inspector and the two stage
        # bars leave 361 or 571 pt, centered in a 2x offscreen buffer.
        side = h - 229
        x, y = w - 318 - side, 269
        box = x, y, x + 2 * side, y + 2 * side
        name = f"light-{w}@2x.png"
        unchanged(args.mac_before / name, args.mac_after / name, box, (w * 2, h * 2))
        print(f"Mac {w} × {h}, {side} pt, identical photo")
    for w, h in ((1280, 800), (760, 590), (640, 400), (320, 568),
                 (390, 844), (844, 390), (568, 272)):
        name = f"develop-{w}x{h}"
        a, b = [json.loads((d / f"{name}.json").read_text()) for d in (args.web_before, args.web_after)]
        if a["photo"] != b["photo"] or b["errors"]:
            raise ValueError(f"{name} moved or obstructed: {a['photo']} {b['photo']} {b['errors']}")
        x, y, width, height = a["photo"]
        # Fractional edge pixels can include the surrounding well.
        box = math.ceil(x), math.ceil(y), math.floor(x + width), math.floor(y + height)
        unchanged(args.web_before / f"{name}.png", args.web_after / f"{name}.png", box, (w, h))
        print(f"{name}, {width} px, identical photo, {len(a['errors'])} control findings → 0")


if __name__ == "__main__":
    main()
