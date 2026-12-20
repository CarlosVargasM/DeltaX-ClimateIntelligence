import unittest
from ibicus_benchmark import synthetic_series
class TestFixture(unittest.TestCase):
    def test_independent_windows(self):
        obs,model,validation=synthetic_series()
        self.assertEqual((len(obs),len(model),len(validation)),(60,60,30))
        self.assertTrue(all(abs(y-x-3)<1e-10 for x,y in zip(obs,model)))
if __name__=="__main__":unittest.main()
