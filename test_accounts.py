"""Exercise account registration and separate family workspaces with temporary data."""
import os,tempfile,io
from pathlib import Path
from fastapi.testclient import TestClient
from openpyxl import load_workbook

with tempfile.TemporaryDirectory() as temp:
    os.environ['DATABASE_URL']='sqlite:///'+Path(temp,'accounts.db').as_posix()
    from app import app,engine
    with TestClient(app) as client:
        def post(route,**values):
            return client.post('/api/'+route,json=values)
        def data():
            return client.get('/api/data').json()
        def register(**values):
            return post('register',**values)
        def check_empty():
            assert not data()['children'] and not data()['visits']
            assert load_workbook(io.BytesIO(client.get('/api/report.xlsx').content)).active.max_row==1
        profile=dict(name='Test Parent',district='Gasabo',phone='078 000 0001',password='CaregiverTest!')
        assert len(client.get('/api/districts').json())==30
        for k in profile:
            assert register(**{a:b for a,b in profile.items() if a!=k}).status_code==422
        assert register(**profile,relationship='Administrator').status_code==422
        assert register(**profile,relationship='Parent').status_code==201
        assert data()['me']['relationship']=='Parent'
        assert data()['me']['role']=='Caregiver' and not data()['users']
        check_empty()
        assert register(**{**profile,'phone':'+250780000001'}).status_code==409
        child=post('children',name='Test Child',district='Gasabo',sex=2).json()
        assert child['relationship']=='Parent'
        assert post('children',id=child['id'],name=child['name'],sex=2,district='Gasabo',relationship='Guardian').json()['relationship']=='Guardian'
        reading=dict(child=child['id'],age=24,height=83,weight=11)
        assert post('save',**reading).is_success
        post('logout')
        assert client.get('/api/data').status_code==401
        assert post('login',identifier='Test Parent',password='WrongPassword').status_code==401
        assert post('login',identifier='  test   PARENT ',password=profile['password']).is_success
        assert len(data()['visits'])==1
        post('logout')
        assert post('login',identifier='+250780000001',password=profile['password']).is_success
        assert len(data()['visits'])==1
        post('logout')
        assert register(**{**profile,'phone':'0780000002','email':'','role':'Administrator'}).is_success
        assert data()['me']['role']=='Caregiver'
        check_empty()
        assert post('save',**reading).status_code==400
        assert post('children',name='Test Child',district='Huye',sex=2,id=child['id']).status_code==404
        csv='child_id,name,sex,age_months,weight_kg,height_cm,district\nNC-{}'.format(child['id'])+',Test Child,Female,24,11,83,Gasabo'
        response=client.post('/api/batch/assess?filename=sample.csv',content=csv,headers={'content-type':'text/csv'})
        assert 'Unknown NutriCare ID' in response.text
        check_empty()
        post('logout')
        assert post('login',identifier='Test Parent',password=profile['password']).status_code==401
        assert post('login',identifier='0780000002',password=profile['password']).is_success
        check_empty()
        post('logout')
        assert register(**{**profile,'phone':'0780000003','email':'example@nutricare.test'}).is_success
        post('logout')
        assert post('login',identifier='example@nutricare.test',password=profile['password']).is_success
        for account in ['admin','worker']:
            post('logout')
            assert post('login',identifier=account+'@nutricare.test',password='NutriDemo26!').is_success
            assert len(data()['children'])==96
        print('Account checks passed')
    engine.dispose()
