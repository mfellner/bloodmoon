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


def joint(args):
    # Fixed Fit view bounds measured on the six HST inputs used by
    # star_ui.py --joint and field.cjs joint-before / joint-field.
    mac=[(760,590,(548,466,972,890)),(1170,800,(755,397,1585,1227))]
    web=[(1440,900,(203,124,862,783)),(760,590,(40,124,389,473)),
         (390,844,(77,99,314,336)),(320,568,(102,99,218,215)),
         (844,390,(131,47,401,317)),(568,272,(86,47,238,199))]
    for label in ('setup','overlay'):
        for before,after,boxes,scale in [(args.mac_before,args.mac_after,mac,2),
                                         (args.web_before,args.web_after,web,1)]:
            for w,h,box in boxes:
                name=f'joint-{label}-{w}/view.png' if scale==2 else f'{label}-{w}.png'
                with Image.open(before/name) as image:
                    plane=image.crop(box).convert('L')
                    if plane.getextrema()[1]<128 or sum(plane.histogram()[:14])<plane.width*plane.height/2:
                        raise ValueError(f'{name} expected the star field within {box}')
                unchanged(before/name,after/name,box,(w*scale,h*scale))
                print(name,box[2]-box[0],'px square, identical')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mac_before", "mac_after", "web_before", "web_after"):
        parser.add_argument(name, type=Path)
    parser.add_argument('--joint',action='store_true',help='Measure the six-light stack and pair overlay')
    parser.add_argument('--blind',action='store_true',help='Measure the TESS field in the Measure panel')
    args = parser.parse_args()
    if args.joint:
        return joint(args)
    for w, h in ((760, 590), (1170, 800)):
        # Orion is square at Fit. A 318 pt inspector and the two stage
        # bars leave 361 or 571 pt, centered in a 2x offscreen buffer.
        side = h - 229
        x, y = w - 318 - side, 269
        box = x, y, x + 2 * side, y + 2 * side
        panel = 'measure' if args.blind else 'light'
        name = f"{panel}-{w}@2x.png"
        unchanged(args.mac_before / name, args.mac_after / name, box, (w * 2, h * 2))
        print(f"Mac {w} × {h}, {side} pt, identical photo")
    if args.blind:
        for w,h in ((1440,900),(760,590),(390,844),(320,568),(844,390),(568,320)):
            a,b,c = args.web_before/f'index-{w}',args.web_after/f'index-{w}',args.web_after/f'solved-{w}'
            rects = [json.loads(p.with_suffix('.json').read_text()) for p in (a,b,c)]
            if rects[0]!=rects[1] or rects[1]!=rects[2]:
                raise ValueError(f'Field moved at {w} × {h}')
            x,y,width,height = [rects[0][key] for key in ('x','y','width','height')]
            box = math.ceil(x), math.ceil(y), math.floor(x+width), math.floor(y+height)
            for p in (b,c):
                unchanged(a.with_suffix('.png'),p.with_suffix('.png'),box,(w,h))
            print(w,h,width,'px identical before and after identification')
        return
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
