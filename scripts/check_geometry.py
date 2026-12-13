"""Deterministic checks for support geometry and gait sequencing."""
import math
import unittest

from gait import Gait, smooth
from observations import hull, margin


class Geometry(unittest.TestCase):
    def test_support(self):
        corners = [(-.12, -.15), (.12, -.15), (.12, .15), (-.12, .15)]
        polygon = hull(corners + corners + [(0, 0), (.12, .01)])
        self.assertEqual(polygon, corners)
        self.assertAlmostEqual(margin(polygon, (0, 0)), .12)
        self.assertAlmostEqual(margin(polygon, (.14, 0)), -.02)
        self.assertTrue(math.isnan(margin(hull([(0, 0), (1, 0)]), (0, 0))))

    def test_gait(self):
        self.assertEqual([smooth(t) for t in (-1, .5, 2)], [0., .5, 1.])
        gait = Gait()
        for i in range(10):
            gait.transfer()
            phase = gait.step(.2 if i % 2 else -.2)
            self.assertEqual(phase.swing, 1-i%2)
            self.assertAlmostEqual(phase.end[2+phase.swing], .048 if i%2 else .032)
            gait.finish()


if __name__ == '__main__':
    unittest.main()
