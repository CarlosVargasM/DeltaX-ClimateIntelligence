import unittest
from engine.geoai.source_gate import admit


class SourceGate(unittest.TestCase):
    def setUp(self):
        self.r={'source_id':'osm-rural','resource_id':'osm:v1:gap-1','coverage_key':'road:SLV:gap-1:2026','sha256':'a'*64,'country':'SLV','date':'2026-12-20','license':'ODbL','purpose':'rural_gap_fill','evidence':'synthetic review example','official_gap_verified':True,'geometry_dedup_verified':True}

    def test_rural_gap_and_duplicate(self):
        self.assertFalse(admit(self.r)['production_approved'])
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            admit(self.r,[dict(self.r)])
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            admit(self.r,[{'coverage_key':self.r['coverage_key']}])

    def test_rural_unverified(self):
        with self.assertRaisesRegex(ValueError,'review'):
            admit(dict(self.r, geometry_dedup_verified=False))

    def test_external_references(self):
        record=dict(self.r,source_id='dwd-cdc',purpose='benchmark',country='DEU')
        self.assertFalse(admit(record)['production_approved'])
        for source in ('dwd-cdc','eurocrops-v2'):
            with self.assertRaisesRegex(ValueError,'External'):
                admit(dict(record,source_id=source,country='PAN'))


if __name__=='__main__': unittest.main()
