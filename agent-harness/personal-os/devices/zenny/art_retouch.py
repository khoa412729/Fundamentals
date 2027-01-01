"""Propose editable, contour-aligned corrections for two registered opaque studies."""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from art_studies import Study


def read(path):
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        if rgba.getextrema()[3][0] != 255:
            raise ValueError("Composite both views over the same ground first")
        return np.asarray(rgba.convert("RGB"))


def propose(goal, current, widths, count):
    if goal.shape != current.shape:
        raise ValueError("Match framing and dimensions before comparing")
    h, w = goal.shape[:2]
    study = Study(0, (w, h))
    lab = [cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
           for a in (goal, current)]
    occupied = np.all(goal == current, axis=2).astype(np.uint8)
    for width in widths:
        if not 0.5 <= width <= 256:
            raise ValueError("Width outside Art v1 brush range")
        target, actual = [cv2.GaussianBlur(a, (0, 0), width / 4) for a in lab]
        delta = target - actual
        error = np.linalg.norm(delta, axis=2)
        error[occupied != 0] = 0
        light = target[:, :, 0]
        gy, gx = np.gradient(light)
        for _ in range(count):
            _, peak, _, (x, y) = cv2.minMaxLoc(error)
            if peak <= 0:
                break
            tangent = np.array([-gy[y, x], gx[y, x]])
            length = np.linalg.norm(tangent)
            tangent = tangent / length if length else np.array([1., 0.])
            ends = []
            for sign in (-1, 1):
                tip = np.array([x, y], dtype=float)
                direction = tangent * sign
                for _ in range(4):
                    candidate = tip + direction * width / 2
                    u, v = np.rint(candidate).astype(int)
                    if not (0 <= u < w and 0 <= v < h and error[v, u] >= peak / 4):
                        break
                    tip = candidate
                    local = np.array([-gy[v, u], gx[v, u]])
                    norm = np.linalg.norm(local)
                    if norm:
                        direction = local / norm * (1 if local @ direction >= 0 else -1)
                ends.append(tip)
            path = [ends[0], [x, y], ends[1]]
            if np.array_equal(ends[0], ends[1]):
                path[-1] = [x + (1 if x < w - 1 else -1), y]
            dl, da, db = delta[y, x]
            layer = "Value" if abs(dl) >= np.hypot(da, db) else "Chroma"
            rgb = cv2.cvtColor(target[y:y+1, x:x+1], cv2.COLOR_Lab2RGB)
            color = np.rint(rgb.clip(0, 1) * 255).astype(np.uint8).tobytes().hex()
            study.ink(layer, color, width, np.asarray(path) / [w-1, h-1], .75)
            line = np.rint(path).astype(np.int32)
            for mask, value in ((error, 0), (occupied, 1)):
                cv2.polylines(mask, [line], False, value, max(1, round(width)))
    return study


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("--widths", type=float, nargs="+", default=[24, 10, 4])
    p.add_argument("--count", type=int, default=48, help="proposals per width")
    args = p.parse_args()
    if args.count < 1:
        p.error("count must be positive")
    result = propose(read(args.reference), read(args.study), args.widths, args.count)
    if result.plan["ops"]:
        result.save(args.plan)
    else:
        print("No corrections proposed. No plan written.")
