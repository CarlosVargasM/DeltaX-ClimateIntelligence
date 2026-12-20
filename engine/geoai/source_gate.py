"""Admission checks for a local numeric source manifest. No data downloads."""
from pathlib import Path
import json
import re
from datetime import date

REGISTRY = json.loads(Path(__file__).with_name('source_registry.json').read_text())
SOURCES = {s['id']:s for s in REGISTRY['sources']}
EU_COUNTRIES = set('AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE'.split())


def admit(record, existing=()):
    """Return a reviewed candidate or raise. Existing entries are from the central catalog.

    resource_id is a stable provider identifier, not a download URL. coverage_key
    identifies a canonical variable/territory/period/geometry, normalized by the
    central catalog. Overlapping roads require an independent geometry audit; the
    supplied evidence reference is a control, not an automated conflation engine.
    """
    required=('source_id','resource_id','coverage_key','sha256','country','date','license','purpose','evidence')
    if any(not isinstance(record.get(k),str) or not record[k].strip() for k in required):
        raise ValueError('Missing lineage or coverage metadata')
    if not re.fullmatch('[0-9a-f]{64}',record['sha256']):
        raise ValueError('Invalid content fingerprint')
    date.fromisoformat(record['date'])
    source=SOURCES.get(record['source_id'])
    if not source or record['source_id']=='geoai-candidates':
        raise ValueError('Not a registered dataset')
    for old in existing:
        if record['sha256']==old.get('sha256') or record['resource_id']==old.get('resource_id') or record['coverage_key']==old.get('coverage_key'):
            raise ValueError('Duplicate resource, content or canonical coverage; reuse existing source')
    if source['role']=='external_benchmark_only':
        if record['purpose']!='benchmark' or record['country'] in REGISTRY['territorial_scope']:
            raise ValueError('External reference cannot supply DeltaX territorial observations')
        if record['source_id']=='dwd-cdc' and record['country']!='DEU':
            raise ValueError('DWD station benchmark restricted to Germany')
        if record['source_id']=='eurocrops-v2' and record['country'] not in EU_COUNTRIES:
            raise ValueError('EuroCrops benchmark restricted to European Union')
    elif source['role']=='gap_fill_candidate':
        if record['country'] not in REGISTRY['territorial_scope'] or record['purpose']!='rural_gap_fill':
            raise ValueError('OSM restricted to complementary rural segments within scope')
        if record.get('official_gap_verified') is not True or record.get('geometry_dedup_verified') is not True or record['license']!='ODbL':
            raise ValueError('Require official gap and geometry-dedup review plus ODbL')
    else:
        raise ValueError('Unsupported source role')
    return {'source_id':record['source_id'],'resource_id':record['resource_id'],'status':'candidate_admitted','production_approved':False}
