import json,sqlite3,zipfile,pathlib,shutil,hashlib,math,datetime,collections,sys
P=pathlib.Path(sys.argv[1]).resolve()
manifest=json.loads((P/'manifest.json').read_text())
start=int(datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
end=int(datetime.datetime(2026,12,19,tzinfo=datetime.timezone.utc).timestamp()*1000)
expected_scope={'SV':{f'SV-{i:02}' for i in range(1,26)},'PA':{'PA-ANCON-01','PA-BIOMUSEO-01','PA-PNM-01'}}
def day(s):return datetime.datetime.fromtimestamp(s/1000,datetime.timezone.utc).date().isoformat()
summary=[];samples=[];issues=[]
for a in manifest:
 c,s=a['country'],a['source']
 f=P/a['archive']; d=P/(f.stem+'.sqlite')
 try:
  assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==a['sha256'],'digest mismatch'
  with zipfile.ZipFile(f) as z:
   names=[i for i in z.infolist() if i.filename.endswith('.sqlite')]
   assert len(names)==1 and pathlib.PurePosixPath(names[0].filename).name==f.stem+'.sqlite',(f.name,[i.filename for i in names])
   assert names[0].file_size<2_000_000_000,'unexpected huge SQL'
   with z.open(names[0]) as src,d.open('wb') as dest:shutil.copyfileobj(src,dest)
  db=sqlite3.connect(f'file:{d}?mode=ro',uri=True)
  assert db.execute('PRAGMA quick_check').fetchall()==[('ok',)],'sqlite invalid'
  tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
  assert {'territory','acquisition','grid','variable','observation','progress'}<=tables,('schema',tables)
  scoped={r[0] for r in db.execute('select id from territory')}
  assert scoped<=expected_scope[c],('unexpected scope',scoped-expected_scope[c])
  q="""WITH eligible AS (
   SELECT source,asset,CAST(stamp AS INTEGER) AS stamp FROM acquisition
   WHERE source=? AND CAST(stamp AS INTEGER)>=? AND CAST(stamp AS INTEGER)<?
  ),
  raw AS (
   SELECT o.territory,o.source,o.asset,o.band,e.stamp,count(*) n,
   sum(CASE WHEN o.valid=1 AND typeof(o.value) IN ('integer','real') AND abs(o.value)<=1.7976931348623157e308 THEN 1 ELSE 0 END) v,
   sum(CASE WHEN o.valid=1 THEN 1 ELSE 0 END) marked,
   sum(CASE WHEN o.valid=1 AND typeof(o.value) IN ('integer','real') AND abs(o.value)<=1.7976931348623157e308 THEN o.value*1.0 ELSE 0 END) sumv,
   count(DISTINCT o.grid) grids
   FROM observation o JOIN eligible e ON e.source=o.source AND e.asset=o.asset
   GROUP BY o.territory,o.source,o.asset,o.band,e.stamp
  ) SELECT r.territory,r.asset,r.band,r.stamp,r.n,r.v,r.marked,r.sumv,r.grids,p.status,p.expected,p.valid
  FROM raw r LEFT JOIN progress p ON p.territory=r.territory AND p.source=r.source AND p.asset=r.asset AND p.band=r.band"""
  rows=db.execute(q,(s,start,end)).fetchall()
  window_acq=db.execute('select count(*) from acquisition where source=? and cast(stamp as integer)>=? and cast(stamp as integer)<?',(s,start,end)).fetchone()[0]
  out_of_window=db.execute('select count(*) from acquisition where source=? and (cast(stamp as integer)<? or cast(stamp as integer)>=? or stamp is null)',(s,start,end)).fetchone()[0]
  errors=db.execute("SELECT count(*) FROM progress WHERE source=? AND status='error' AND (asset='' OR asset IN (SELECT asset FROM acquisition WHERE source=? AND cast(stamp as integer)>=? AND cast(stamp as integer)<?))",(s,s,start,end)).fetchone()[0]
  accepted=[]; rejected=0;empty_groups=0
  for t,asset,band,ts,n,v,marked,sv,grids,status,exp,pvalid in rows:
   if t not in expected_scope[c] or status!='done' or exp!=n or pvalid!=v or marked!=v or grids!=1 or v>n:
    rejected+=1; continue
   if v==0:empty_groups+=1;continue
   rec={"country":c,"source":s,"artifact_id":a['id'],"territory":t,"asset":asset,"band":band,"stamp_ms":ts,"day":day(ts),"valid_cells":v,"total_cells":n,"mean_native":sv/v}
   accepted.append(rec)
  samples.extend(accepted)
  summary.append({"country":c,"source":s,"artifact_id":a['id'],"integrity":"ok","registry_count":len(scoped),"window_acquisitions":window_acq,"out_of_window_acquisitions":out_of_window,"progress_errors":errors,"eligible_rows":sum(x[4] for x in rows),"accepted_groups":len(accepted),"accepted_valid_cells":sum(x['valid_cells'] for x in accepted),"masked_only_groups":empty_groups,"rejected_groups":rejected,"territories_with_values":sorted({x['territory'] for x in accepted}),"days_with_values":sorted({x['day'] for x in accepted}),"bands":sorted({x['band'] for x in accepted})})
  db.close()
 except Exception as e:
  issues.append({"country":c,"source":s,"artifact_id":a['id'],"error":str(e)})
(P/'audit.json').write_text(json.dumps({"summary":summary,"issues":issues,"records":samples},indent=2,allow_nan=False))
for c in expected_scope:
 z=[x for x in summary if x['country']==c]
 print(c,'OK',len(z),'nonempty',sum(x['accepted_groups']>0 for x in z),'valid rows',sum(x['accepted_valid_cells'] for x in z),'territories',len({t for x in z for t in x['territories_with_values']}),'dates',sorted({t for x in z for t in x['days_with_values']}),'errors',sum(x['progress_errors'] for x in z),'rejected groups',sum(x['rejected_groups'] for x in z))
 for x in sorted(z,key=lambda x:x['source']):
  print(x['source'],x['window_acquisitions'],len(x['territories_with_values']),len(x['days_with_values']),x['accepted_valid_cells'],x['progress_errors'],x['rejected_groups'],','.join(x['bands'][:15]))
print('issues',issues)