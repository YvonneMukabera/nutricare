"""Exercise the API with a throwaway database and the trained pipeline."""
import os, tempfile, io
from pathlib import Path
from fastapi.testclient import TestClient
from openpyxl import load_workbook
with tempfile.TemporaryDirectory() as temp:
    os.environ['DATABASE_URL']='sqlite:///'+Path(temp,'demo.db').as_posix()
    from app import app,engine
    with TestClient(app) as client:
        def sign(name):
            response=client.post('/api/login',json=dict(email=name+'@nutricare.test',password='NutriDemo26!'))
            assert response.status_code==200,response.text
        assert client.get('/api/data').status_code==401
        sign('worker')
        assert not client.get('/api/data').json()['users']
        assert client.post('/api/users/1/toggle').status_code==403
        districts=client.get('/api/data').json()['districts']
        assert len(districts)==30 and len(set(districts.values()))==5
        def register(d):
            return client.post('/api/children',json=dict(name='Demo Child',sex=2,district=d,province='Wrong'))
        assert register('BYUMBA').status_code==422
        for d,province in districts.items():
            c=register(d).json()
            assert c['district']==d and c['province']==province
        c=register('Kayonza').json()
        assert c['province']=='Eastern Province'
        m=dict(age=30,height=80,weight=9.5,child=c['id'])
        assert client.post('/api/predict',json={**m,'age':60}).status_code==422
        p=client.post('/api/predict',json=m).json()['score']
        assert 0<p<1
        assert client.post('/api/save',json=m).json()['score']==p
        edited=client.post('/api/children',json=dict(id=c['id'],name=c['name'],sex=2,district='Gasabo')).json()
        assert edited['province']=='City of Kigali'
        assert client.post('/api/predict',json=m).json()['score']==p
        sign('admin')
        data=client.get('/api/data').json()
        assert data['visits'][0]['child']==c['id']
        report=client.get('/api/report.xlsx?child='+str(c['id']))
        sheet=load_workbook(io.BytesIO(report.content)).active
        assert sheet.max_row==2 and sheet['E2'].value=='Kayonza' and sheet['F2'].value=='Eastern Province'
        assert client.post('/api/children/'+str(c['id'])+'/archive').is_success
        assert client.post('/api/save',json=m).status_code==400
        from datetime import date,timedelta
        from app import months_since
        assert months_since(date(2021,12,18),date(2026,12,17))==59
        assert months_since(date(2021,12,17),date(2026,12,17))==60
        kid=dict(name='Boundary Test',sex=1,district='Huye')
        older=client.post('/api/children',json={**kid,'birth_date':str(date.today()-timedelta(days=1830))}).json()
        assert older['aged_out']
        assert client.post('/api/save',json={**m,'child':older['id']}).status_code==422
        legacy=register('Gasabo').json()
        payload={**m,'child':legacy['id'],'age':59}
        assert client.post('/api/save',json=payload).is_success
        assert client.post('/api/children/'+str(legacy['id'])+'/age',json={'age':60}).json()['aged_out']
        assert client.post('/api/predict',json=payload).status_code==422
        updated=client.get('/api/data').json()
        assert any(v['child']==legacy['id'] for v in updated['visits'])
        assert next(x for x in updated['children'] if x['id']==legacy['id'])['aged_out']
        client.post('/api/logout')
        assert client.get('/api/data').status_code==401
        print('API workflow passed. SVM score:',p)
    engine.dispose()
