"""Run with python -B art_retouch_test.py from the Zenny source directory."""
import json
import unittest

import numpy as np

from art_plan import expand
from art_retouch import propose


class StudyTest(unittest.TestCase):
    def test_difference(self):
        base = np.zeros((96, 128, 3), np.uint8)
        self.assertFalse(propose(base, base, [6], 3).plan["ops"])
        goal = base.copy()
        goal[48:, :20] = 255
        goal[48:, 90:] = [0, 0, 255]
        plan = propose(goal, base, [12, 6], 48).plan
        self.assertEqual(plan, propose(goal, base, [12, 6], 48).plan)
        _, strokes = expand(json.dumps(plan).encode())
        self.assertEqual({s["layer"] for s in strokes}, {"Chroma", "Value"})
        for s in strokes:
            x, y = s["path"][1][:2]
            self.assertGreaterEqual(y, 48)
            self.assertTrue(x < 20 or x >= 90)
        with self.assertRaises(ValueError):
            propose(goal, base[:-1], [4], 1)


if __name__ == "__main__":
    unittest.main()
