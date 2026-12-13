import unittest
from gaez import url
class TestGAEZ(unittest.TestCase):
    def test_official_naming(self):
        self.assertTrue(url("RES05-SIX","HP0120","AGERA5","HIST","MAIZ","HRLM").endswith("/RES05-SIX/GAEZ-V5.RES05-SIX.HP0120.AGERA5.HIST.MAIZ.HRLM.tif"))
        with self.assertRaises(ValueError):url("../x","HP0120","AGERA5","HIST","MAIZ","HRLM")
        with self.assertRaises(ValueError):url("RES05-SIX","HP0120","AGERA5","HIST","MAIZ","AUTO")
