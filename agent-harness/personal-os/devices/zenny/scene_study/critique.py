"""Locate value, chroma and edge mismatches between two aligned opaque renders."""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from art_retouch import read


def compare(reference, current):
    if reference.shape != current.shape:
        raise ValueError("Align the canvases first")
    target, study = [cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
                     for a in (reference, current)]
    delta = target - study
    result = {}
    edges = [np.hypot(*np.gradient(a[:, :, 0])) for a in (target, study)]
    for name, field in (("lightness", abs(delta[:, :, 0])),
                        ("chroma_plane", np.linalg.norm(delta[:, :, 1:], axis=2)),
                        ("edge_strength", abs(edges[0] - edges[1]))):
        y, x = np.unravel_index(field.argmax(), field.shape)
        result[name] = dict(mean=float(field.mean()), peak=float(field[y, x]),
                            xy=[int(x), int(y)] if field[y, x] else None)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("study")
    args = parser.parse_args()
    print(json.dumps(compare(read(args.target), read(args.study))))
