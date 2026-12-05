import unittest
import pandas as pd
from src.data import sample_data, fleet_summary
from components.wind_map import render

class SampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.df=sample_data(2025)
    def test_intervals(self):
        self.assertEqual(len(self.df),365*144*6)
        self.assertEqual(self.df.duplicated(['timestamp','turbine']).sum(),0)
        self.assertEqual(str(self.df.timestamp.dt.tz),'UTC')
    def test_missing_and_energy(self):
        d=self.df;self.assertTrue(d.loc[d.status=='No data','power_mw'].isna().all())
        self.assertTrue(d.power_mw.dropna().between(0,2.05).all())
        self.assertTrue(((d.power_mw/6-d.energy_mwh).dropna().abs()<1e-10).all())
        self.assertEqual(len(fleet_summary(d)),6)
    def test_render(self):
        d=self.df[self.df.timestamp<pd.Timestamp('2025-01-02',tz='UTC')];s=render(d,[1,2,3,4,5,6]);self.assertNotIn('__DATA__',s);self.assertNotIn('__TURBINES__',s);self.assertIn('requestAnimationFrame',s)
