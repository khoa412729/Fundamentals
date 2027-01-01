"""Read value, edge and local contrast at delivery scale. No automatic quality score."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def analyze(source, width, ground="808080"):
    # Reading via bytes also handles non-ASCII paths on Windows.
    img = cv2.imdecode(np.frombuffer(Path(source).read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None or img.dtype != np.uint8:
        raise ValueError("Expected an 8-bit image")
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 4:
        alpha = img[:, :, 3:4].astype(float) / 255
        bg = np.frombuffer(bytes.fromhex(ground), np.uint8)[::-1].reshape(1, 1, 3)
        img = np.rint(alpha * img[:, :, :3] + (1 - alpha) * bg).astype(np.uint8)
    h, w = img.shape[:2]
    if type(width) != int or not 1 <= width <= w:
        raise ValueError("Choose a positive thumbnail width within the source")
    thumb = cv2.resize(img, (width, max(1, round(h * width / w))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(thumb.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    light = lab[:, :, 0]
    values = np.minimum((light * 3 / 100).astype(int), 2)
    edges = cv2.magnitude(cv2.Sobel(light, cv2.CV_32F, 1, 0), cv2.Sobel(light, cv2.CV_32F, 0, 1))
    # Difference from a neighborhood in Lab. Peaks are candidates for visual inspection.
    broad = cv2.GaussianBlur(lab, (0, 0), max(1., width / 24))
    contrast = np.linalg.norm(lab - broad, axis=2)
    field = cv2.GaussianBlur(contrast, (0, 0), max(1., width / 60))
    peak = float(field.max())
    y, x = np.unravel_index(field.argmax(), field.shape)
    groups = []
    for i in range(3):
        pixels = thumb[values == i]
        rgb = bytes(np.rint(np.median(pixels, axis=0)).astype('uint8')[::-1]).hex() if len(pixels) else None
        groups.append(dict(area=round(len(pixels) / light.size, 4), medianRGB=rgb))
    tiles = [[round(float(c.mean()), 2) if c.size else None for c in np.array_split(r, 3, axis=1)]
             for r in np.array_split(edges, 3)]
    report = dict(source=[w, h], display=[width, len(thumb)], ground=ground, darkMidLight=groups,
                  peakNeighborhood=[int(x), int(y)] if peak > 1e-4 else None, edgeEnergy=tiles)
    heat = cv2.applyColorMap(np.rint(field * (255 / max(peak, 1e-4))).clip(0, 255).astype(np.uint8),
                             cv2.COLORMAP_INFERNO)
    masses = np.array([38, 132, 225], np.uint8)[values]
    sheet = np.hstack([thumb, cv2.cvtColor(masses, cv2.COLOR_GRAY2BGR), heat])
    return report, cv2.imencode('.png', sheet)[1].tobytes()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('sheet', type=Path)
    ap.add_argument('--width', type=int, required=True)
    ap.add_argument('--ground', default='808080')
    args = ap.parse_args()
    report, sheet = analyze(args.source, args.width, args.ground)
    with args.sheet.open('xb') as output:
        output.write(sheet)
    print(json.dumps(report))
