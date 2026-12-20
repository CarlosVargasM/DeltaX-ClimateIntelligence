import importlib.util
import unittest
import numpy as np
from engine.geoai.candidates import evaluate


class Candidates(unittest.TestCase):
    def setUp(self):
        self.y=np.tile([0,1],16); self.groups=np.repeat(['a','b','c','d'],8)
        self.test=self.groups=='d'; self.base=np.zeros(8,dtype=int)
        self.rng=np.random.default_rng(42)

    def tabular(self):
        return np.stack([self.y*2-1,self.rng.normal(size=32)],axis=1)

    def check(self,r):
        self.assertEqual(r['test_samples'],8); self.assertFalse(r['production_approved']); self.assertTrue(np.isfinite(r['gain']))

    def test_rf_class_and_regression(self):
        self.check(evaluate('random_forest',self.tabular(),self.y,self.groups,self.test,self.base))
        y=self.tabular()[:,0]*1.5
        self.check(evaluate('random_forest',self.tabular(),y,self.groups,self.test,self.base,task='regression'))

    @unittest.skipUnless(importlib.util.find_spec('xgboost'),'XGBoost dependency not installed')
    def test_xgboost(self):
        self.check(evaluate('xgboost',self.tabular(),self.y,self.groups,self.test,self.base))

    @unittest.skipUnless(importlib.util.find_spec('torch'),'PyTorch dependency not installed')
    def test_unet(self):
        y=np.zeros((32,8,8),dtype=int); y[:,:,4:]=1
        x=y[:,None]*2-1+self.rng.normal(0,.1,size=(32,1,8,8))
        self.check(evaluate('unet',x,y,self.groups,self.test,np.zeros((8,8,8)),epochs=2))

    @unittest.skipUnless(importlib.util.find_spec('torch'),'PyTorch dependency not installed')
    def test_temporal_cnn(self):
        x=(self.y*2-1)[:,None,None]+self.rng.normal(0,.1,size=(32,2,6))
        self.check(evaluate('temporal_cnn',x,self.y,self.groups,self.test,self.base,epochs=2))

    def test_leakage(self):
        with self.assertRaisesRegex(ValueError,'leakage'):
            evaluate('random_forest',self.tabular(),self.y,self.groups,self.y==1,np.zeros(16))

    def test_missing_values(self):
        x=self.tabular(); x[0,0]=np.nan
        with self.assertRaisesRegex(ValueError,'finite'):
            evaluate('random_forest',x,self.y,self.groups,self.test,self.base)


if __name__=='__main__': unittest.main()
