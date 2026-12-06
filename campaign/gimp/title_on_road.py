"""Lay "MUFFIN" and "MUSIC" on the road of the cover open in GIMP, via the Script-Fu server,
then wear them like old road paint with a layer mask.

    python campaign/gimp/title_on_road.py IMAGE_ID [--seed N]

Needs GIMP's Script-Fu server running: Filters → Development → Script-Fu → Start Server…, IP 127.0.0.1,
port 10008. IMAGE_ID is the image to work on; python campaign/gimp/sf.py "(gimp-get-images)" lists them.
To start fresh, open the no-title cover (campaign/images/Hootin_MuffinMusic_Art_no-title.jpg) and work on a copy
(Image → Duplicate), or on campaign/images/Hootin_MuffinMusic_Art.xcf. Never on the no-title JPG's own window:
File → Overwrite there would bake the title into the only original.

Rebuilds the title layers each run: it deletes any layer it made before (by name) first, so any hand
painting on their masks is lost. The titled cover was made with the values below and seed 7 (2026-12-05).
"""
import argparse
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image

from sf import send

FONT = "Bahnschrift Bold"
SIZE = 400  # px, before the perspective squeeze
COLOR = (244, 196, 64)  # #F4C440, warm road-paint yellow

VANISH = (1525.0, 2570.0)  # where the flat stretch's lines meet
Y_TOP, Y_BOTTOM = 2815.0, 2965.0  # the letters' top and bottom on the road
# Bottom-edge x range each word may use (inside the road, clear of the center line and its dashes).
LANES = {"MUFFIN": (709.0, 1490.0), "MUSIC": (1700.0, 2343.0)}
FIT = 0.97  # a little breathing room inside the lanes

# Wear, in the flat text's own pixels (a letter is ~230 px wide, a stroke ~70 px, at SIZE 400).
WEAR_HOLES = 0.09  # share of the paint flaked off, before the wheel tracks add more
WHEEL_TRACKS_X = (790.0, 1250.0, 1950.0, 2330.0)  # image x on the bottom row of the letters
WHEEL_TRACK_WIDTH = 150.0  # image px on the bottom row
WHEEL_TRACK_WEAR = 0.07
SPECKLE = 0.05  # share of tiny chips
GRAIN = 0.16  # how much the paint's opacity flickers pixel to pixel
MASK_BOX = (480, 2770, 2560, 3000)  # image region the mask can vary in (x0, y0, x1, y1)

FLAT = " (flat, to edit)"


def mask_png_path() -> Path:
    """Where the wear mask goes on its way into GIMP: the temp folder, never the repo."""
    return Path(tempfile.gettempdir()) / "hootin-wear-mask.png"


def run(code: str) -> str:
    err, out = send(code)
    if err:
        raise RuntimeError(f"{out}\n--- in ---\n{code}")
    return out


def homography(src, dst) -> np.ndarray:
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(a))
    h = vt[-1].reshape(3, 3)
    return h / h[2, 2]


def apply(h: np.ndarray, x, y):
    u = h[0, 0] * x + h[0, 1] * y + h[0, 2]
    v = h[1, 0] * x + h[1, 1] * y + h[1, 2]
    w = h[2, 0] * x + h[2, 1] * y + h[2, 2]
    return u / w, v / w


def on_road(x_bottom: float, y: float) -> float:
    """The x at height y of the line from (x_bottom, Y_BOTTOM) toward the vanishing point."""
    vx, vy = VANISH
    return vx + (x_bottom - vx) * (y - vy) / (Y_BOTTOM - vy)


def value_noise(rng, u, v, cell):
    """Smooth random noise in 0..1 at plane points (u, v), with features about `cell` px across."""
    gu, gv = u / cell, v / cell
    u0, v0 = np.floor(gu).astype(int), np.floor(gv).astype(int)
    ou, ov = u0.min(), v0.min()
    grid = rng.random((v0.max() - ov + 2, u0.max() - ou + 2))
    fu, fv = gu - u0, gv - v0
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i, j = v0 - ov, u0 - ou
    top = grid[i, j] * (1 - fu) + grid[i, j + 1] * fu
    bottom = grid[i + 1, j] * (1 - fu) + grid[i + 1, j + 1] * fu
    return top * (1 - fv) + bottom * fv


def wear_mask(h_to_image: np.ndarray, scale: float, seed: int) -> np.ndarray:
    """A 3000x3000 0..1 mask: 1 where the paint is intact. Worn in the road's plane, so wear shrinks with distance."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = MASK_BOX
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(float)
    u, v = apply(np.linalg.inv(h_to_image), xs, ys)  # flat-text coordinates on the road plane

    n = 0.55 * value_noise(rng, u, v, 60) + 0.30 * value_noise(rng, u, v, 24) + 0.15 * value_noise(rng, u, v, 9)
    threshold = np.quantile(n, 1 - WEAR_HOLES)
    bottom_u, _ = apply(np.linalg.inv(h_to_image), np.array(WHEEL_TRACKS_X), np.full(len(WHEEL_TRACKS_X), Y_BOTTOM))
    sigma = WHEEL_TRACK_WIDTH / scale / 2.5
    tracks = sum(np.exp(-0.5 * ((u - tu) / sigma) ** 2) for tu in bottom_u)
    worn = n + WHEEL_TRACK_WEAR * tracks
    paint = np.clip((threshold - worn) / 0.012, 0, 1)

    fine = value_noise(rng, u, v, 3.5)
    paint = paint * np.where(fine > np.quantile(fine, 1 - SPECKLE), 0.1, 1.0)
    paint = paint * (1 - GRAIN * rng.random(paint.shape))

    mask = np.ones((3000, 3000))
    mask[y0:y1, x0:x1] = paint
    return mask


@contextmanager
def undo_group(img: int):
    """One undo step for the whole run, closed even if a call fails part way (GIMP would keep it open)."""
    run(f"(gimp-image-undo-group-start {img})")
    try:
        yield
    finally:
        send(f"(gimp-image-undo-group-end {img})")


def main(img: int, seed: int) -> None:
    with undo_group(img):
        build(img, seed)


def build(img: int, seed: int) -> None:
    names = list(LANES) + [w + FLAT for w in LANES]
    quoted = " ".join(f'"{n}"' for n in names)
    run(f"""(for-each (lambda (l) (if (member (car (gimp-item-get-name l)) (list {quoted})) (gimp-image-remove-layer {img} l)))
                (vector->list (car (gimp-image-get-layers {img}))))""")

    r, g, b = COLOR
    layers = {}
    for word in LANES:
        out = run(f"""(let* ((font (car (gimp-font-get-by-name "{FONT}")))
                             (l (car (gimp-text-layer-new {img} "{word}" font {SIZE} UNIT-PIXEL))))
          (gimp-image-insert-layer {img} l 0 -1)
          (gimp-item-set-name l "{word}")
          (gimp-text-layer-set-color l '({r} {g} {b}))
          (gimp-image-select-item {img} CHANNEL-OP-REPLACE l)
          (let ((bounds (gimp-selection-bounds {img})))
            (gimp-selection-none {img})
            (list l (gimp-drawable-get-offsets l) (car (gimp-drawable-get-width l)) (car (gimp-drawable-get-height l)) bounds)))""")
        nums = [int(n) for n in re.findall(r"-?\d+", out)]
        layer, ox, oy, w, h, _, x1, y1, x2, y2 = nums
        layers[word] = dict(id=layer, ox=ox, oy=oy, w=w, h=h, x1=x1, x2=x2, y1=y1, y2=y2)

    # The same cap band for both words (MUFFIN's, whose flat-topped letters don't overshoot),
    # so both sit on the same road surface at the same letter height.
    cap_top, cap_bottom = layers["MUFFIN"]["y1"], layers["MUFFIN"]["y2"]
    scale = FIT * min((hi - lo) / (layers[w]["x2"] - layers[w]["x1"]) for w, (lo, hi) in LANES.items())

    hmats = {}
    for word, (lo, hi) in LANES.items():
        d = layers[word]
        width = scale * (d["x2"] - d["x1"])
        xl = (lo + hi - width) / 2
        xr = xl + width
        src = [(d["ox"] + d["x1"], d["oy"] + cap_top), (d["ox"] + d["x2"], d["oy"] + cap_top),
               (d["ox"] + d["x1"], d["oy"] + cap_bottom), (d["ox"] + d["x2"], d["oy"] + cap_bottom)]
        dst = [(on_road(xl, Y_TOP), Y_TOP), (on_road(xr, Y_TOP), Y_TOP), (xl, Y_BOTTOM), (xr, Y_BOTTOM)]
        hmat = homography(src, dst)
        hmats[word] = hmat
        corners = [(d["ox"], d["oy"]), (d["ox"] + d["w"], d["oy"]),
                   (d["ox"], d["oy"] + d["h"]), (d["ox"] + d["w"], d["oy"] + d["h"])]
        pts = " ".join(f"{float(c):.2f}" for x, y in corners for c in apply(hmat, x, y))
        print(word, "bottom", round(xl), "-", round(xr), "top", round(dst[0][0]), "-", round(dst[1][0]))
        run(f"""(let* ((l {d['id']}) (flat (car (gimp-layer-copy l))))
          (gimp-image-insert-layer {img} flat 0 -1)
          (gimp-item-set-name flat "{word}{FLAT}")
          (gimp-item-set-visible flat FALSE)
          (gimp-context-set-interpolation INTERPOLATION-CUBIC)
          (gimp-item-transform-perspective l {pts}))""")

    # Wear: one mask over the whole road, in MUFFIN's plane coordinates (MUSIC shares the plane).
    mask = wear_mask(hmats["MUFFIN"], scale, seed)
    alpha = Image.fromarray(np.round(mask * 255).astype(np.uint8), "L")
    rgba = Image.new("RGBA", (3000, 3000), (0, 0, 0, 0))
    rgba.putalpha(alpha)
    mask_png = mask_png_path()
    rgba.save(mask_png)
    ids = " ".join(str(layers[w]["id"]) for w in LANES)
    run(f"""(let ((ml (car (gimp-file-load-layer RUN-NONINTERACTIVE {img} "{mask_png.as_posix()}"))))
      (gimp-image-insert-layer {img} ml 0 -1)
      (gimp-image-select-item {img} CHANNEL-OP-REPLACE ml)
      (for-each (lambda (l) (gimp-layer-add-mask l (car (gimp-layer-create-mask l ADD-MASK-SELECTION)))) (list {ids}))
      (gimp-selection-none {img})
      (gimp-image-remove-layer {img} ml))""")
    run(f"(begin (gimp-image-set-selected-layers {img} (vector {layers['MUFFIN']['id']})) (gimp-displays-flush))")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("image", type=int)
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()
    main(a.image, a.seed)
