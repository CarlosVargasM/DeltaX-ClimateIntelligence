import json
import unittest
from pathlib import Path
from export_risk_grid import build

class TestPublishedMatrix(unittest.TestCase):
    def test_export_matches_python_engine(self):
        config = json.loads(Path("risk-config.json").read_text(encoding="utf-8"))
        actual = json.loads(Path("risk-grid.json").read_text(encoding="utf-8"))
        self.assertEqual(build(config), actual)
        self.assertEqual(actual["levels"][2][2], "Crítico")
        self.assertEqual(actual["kind"], "scenario")
