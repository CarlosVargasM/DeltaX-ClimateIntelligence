import unittest
from codeforearth_screening import forecast_verification,compound_screen,grid_events,fire_clusters
class TestScreening(unittest.TestCase):
    def test_verification(self):
        self.assertEqual(forecast_verification([{"forecast":12,"observed":10},{"forecast":8,"observed":10},{"forecast":None,"observed":1}]),{"matched":2,"missing":1,"bias":0,"mae":2,"rmse":2})
    def test_compound_and_missing(self):
        rules={"t":("ge",30),"rain":("le",5)}
        self.assertEqual(compound_screen({"t":32,"rain":1},rules)["status"],"compound")
        self.assertEqual(compound_screen({"t":32},rules)["status"],"incomplete")
    def test_grid(self):
        r=grid_events([[3,3,0],[0,None,4]],2)
        self.assertEqual([x["cell_count"] for x in r["events"]],[2,1])
        self.assertEqual(r["missing_cells"],1)
    def test_fire(self):
        rows=[{"id":"a","lat":9,"lon":-79,"time":"2026-12-20T00:00:00Z","frp_mw":20},{"id":"b","lat":9.01,"lon":-79,"time":"2026-12-20T01:00:00Z"},{"id":"c","lat":10,"lon":-79,"time":"2026-12-20T01:00:00Z"}]
        r=fire_clusters(rows,3,2)
        self.assertEqual([x["detections"] for x in r],[2,1])
        self.assertEqual(r[0]["max_frp_mw"],20)
        self.assertIsNone(r[1]["max_frp_mw"])
if __name__=="__main__":unittest.main()
