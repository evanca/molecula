"""Geometry contracts: absolute shapes, invariance and unsafe human traces."""
import unittest
import numpy as np
from geometry import category, measure, polygon_mask

class Geometry(unittest.TestCase):
    def test_visual_threshold_edges(self):
        self.assertEqual([category(x) for x in [1,1.249999,1.25,1.799999,1.8,3]],
                         ['ROUND','ROUND','OVAL','OVAL','ELONGATED','ELONGATED'])
    def test_known_shapes_and_rotation(self):
        for h,w,label in [(20,20,'ROUND'),(20,30,'OVAL'),(20,40,'ELONGATED')]:
            mask=np.zeros((100,100),bool);mask[30:30+h,25:25+w]=True
            m=measure(mask);self.assertEqual(m['codeCategory'],label)
            self.assertAlmostEqual(m['ratio'],w/h)
            self.assertAlmostEqual(measure(np.rot90(mask))['ratio'],m['ratio'])
            self.assertAlmostEqual(measure(np.roll(mask,10,axis=0))['ratio'],m['ratio'])
        self.assertEqual(measure(mask)['angleDegreesClockwiseFromRight'],0)
        self.assertEqual(measure(np.rot90(mask))['angleDegreesClockwiseFromRight'],90)
    def test_invalid_polygons_are_not_measurements(self):
        for p in [[],[(1,1),(3,3)],[(1,1),(20,20),(1,20),(20,1)],[(1,1),(1,1),(10,10)],[(1,1),(200,2),(3,4)]]:
            with self.assertRaises(ValueError):polygon_mask(p,100,100)
    def test_human_polygon_rasterizes_original_coordinates(self):
        m=measure(polygon_mask([(30,30),(69,30),(69,49),(30,49)],100,100))
        self.assertEqual(m['pixels'],800);self.assertEqual(m['ratio'],2)
        self.assertEqual(m['codeCategory'],'ELONGATED')

if __name__=='__main__':unittest.main()
