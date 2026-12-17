"""Test the sample against the same per-child prediction function."""
import os, csv, io, json, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as temp:
    os.environ['DATABASE_URL']='sqlite:///'+Path(temp,'test.db').as_posix()
    import app
    with TestClient(app.app) as c:
        def upload(content,name='test.csv'):
            return c.post('/api/batch/assess',params={'filename':name},content=content,headers={'Content-Type':'text/csv'})
        raw=Path('public/NutriCare-100.csv').read_bytes()
        assert upload(raw).status_code==401
        assert c.post('/api/login',json={'email':'worker@nutricare.test','password':'NutriDemo26!'}).is_success
        before=c.get('/api/data').json()
        assert upload(raw,'bad.xlsx').status_code==415
        assert upload(b'not a csv').status_code==422
        assert upload(raw.splitlines()[0]).status_code==422
        result=upload(raw)
        assert result.is_success,result.text[:200]
        rows=list(csv.DictReader(io.StringIO(result.content.decode('utf-8-sig'))))
        counts=json.loads(result.headers['X-Counts'])
        print(counts)
        assert len(rows)==100 and len(set(r['district'] for r in rows))==30
        assert all(counts[k]>0 for k in ['Low risk','Moderate risk','High risk','Aged out'])
        assert not counts['Needs review']
        for r in rows:
            assert r['province']==app.districts[r['district']]
            if int(r['age_months'])>=60:
                assert r['status']=='Aged out' and not r['score_percent']
            else:
                reading=app.Reading(child=1,age=r['age_months'],weight=r['weight_kg'],height=r['height_cm'])
                p=app.current_score(reading,1 if r['sex']=='Male' else 2)
                assert abs(float(r['score_percent'])-p*100)<.0001
        bad=upload(raw+b'X,Example,Female,32,,90,Gasabo\r\n')
        assert json.loads(bad.headers['X-Counts'])['Needs review']==1
        assert json.loads(result.headers['X-Saved'])==dict(children=100,visits=95,duplicates=0)
        assert json.loads(bad.headers['X-Saved'])==dict(children=0,visits=0,duplicates=100)
        after=c.get('/api/data').json()
        assert len(after['children'])==len(before['children'])+100
        assert len(after['visits'])==len(before['visits'])+95
        assert sum(x['aged_out'] for x in after['children'])==sum(x['aged_out'] for x in before['children'])+5
        assert upload(raw.splitlines()[0]+b'\nNEW,Test Child,Male,25,10,80,Huye\nshort,row').status_code==422
        assert c.get('/api/data').json()==after
        follow=upload(raw.splitlines()[0]+b'\nRW-001,Eric Uwase,Male,1,4,54,Bugesera')
        assert json.loads(follow.headers['X-Saved'])==dict(children=0,visits=1,duplicates=0)
        Path('NutriCare-100-results.csv').write_bytes(result.content)
        print('Batch tests passed')
    app.engine.dispose()
