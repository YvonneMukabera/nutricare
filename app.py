import re
from sqlalchemy.exc import IntegrityError
import os, secrets, hashlib, hmac, io, random, time
from datetime import date, timedelta
import joblib, jwt, pandas as pd
from fastapi import FastAPI, HTTPException, Depends, Response, Cookie
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, Date, ForeignKey, select, func
from sqlalchemy.orm import Session, declarative_base
from openpyxl import Workbook
from typing import Literal
import localdb
import batch
from fastapi import Request
from starlette.concurrency import run_in_threadpool
from sqlalchemy import inspect, text

# NISR administrative map, Rwanda Vital Statistics Report 2024, section 1.3.
REGIONS = {
    "City of Kigali": "Gasabo Kicukiro Nyarugenge",
    "Northern Province": "Burera Gakenke Gicumbi Musanze Rulindo",
    "Southern Province": "Gisagara Huye Kamonyi Muhanga Nyamagabe Nyanza Nyaruguru Ruhango",
    "Eastern Province": "Bugesera Gatsibo Kayonza Kirehe Ngoma Nyagatare Rwamagana",
    "Western Province": "Karongi Ngororero Nyabihu Nyamasheke Rubavu Rusizi Rutsiro",
}
districts = dict(sorted((d,p) for p,names in REGIONS.items() for d in names.split()))


app = FastAPI(title="NutriCare")
engine = create_engine(os.getenv("DATABASE_URL") or localdb.start(),pool_pre_ping=True)
Base = declarative_base()
key = secrets.token_bytes(32)
bundle = joblib.load("nutricare_svm.joblib")
model = bundle["model"]
provinces = list(model.named_steps['prep'].named_transformers_['cat'].categories_[1])

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer,primary_key=True)
    name = Column(String(80))
    email = Column(String(120),unique=True)
    relationship = Column(String(32))
    phone = Column(String(16),unique=True)
    district = Column(String(50))
    role = Column(String(20))
    password = Column(String(180))
    active = Column(Boolean,default=True)

class Child(Base):
    __tablename__ = 'children'
    relationship = Column(String(32))
    owner_id = Column(Integer,ForeignKey('users.id'))
    id = Column(Integer,primary_key=True)
    name = Column(String(80))
    sex = Column(Integer)
    district = Column(String(50))
    province = Column(String(60))
    survey_location = Column(String(60))
    birth_date = Column(Date)
    age_recorded = Column(Integer)
    recorded_on = Column(Date)
    archived = Column(Boolean,default=False)

class Visit(Base):
    __tablename__ = 'assessments'
    id = Column(Integer,primary_key=True)
    child = Column(Integer,ForeignKey("children.id"))
    age = Column(Integer)
    weight = Column(Float)
    height = Column(Float)
    district = Column(String(50))
    province = Column(String(60))
    survey_location = Column(String(60))
    sex = Column(Integer)
    score = Column(Float(53))
    day = Column(Date)
    worker = Column(String(80))

class CsvEntry(Base):
    __tablename__ = 'csv_entries'
    fingerprint = Column(String(64),primary_key=True)
    child = Column(Integer,ForeignKey('children.id'),nullable=False)
    visit = Column(Integer,ForeignKey('assessments.id'))

Base.metadata.create_all(engine)
# Additive upgrade. Preserve historical survey values and previous scores.
with engine.begin() as connection:
    for table,column,kind in [('children','relationship','VARCHAR(32)'),('users','relationship','VARCHAR(32)'),('users','phone','VARCHAR(16) UNIQUE'),('users','district','VARCHAR(50)'),('children','owner_id','INTEGER')]:
        if column not in {col['name'] for col in inspect(connection).get_columns(table)}:
            connection.execute(text(f'ALTER TABLE {table} ADD COLUMN {column} {kind} NULL'))
    for table in ('children','assessments'):
        if 'survey_location' not in {col['name'] for col in inspect(connection).get_columns(table)}:
            connection.execute(text(f'ALTER TABLE {table} ADD COLUMN survey_location VARCHAR(60) NULL'))
        if 'district' not in {col['name'] for col in inspect(connection).get_columns(table)}:
            connection.execute(text(f'ALTER TABLE {table} ADD COLUMN district VARCHAR(50) NULL'))

    for column,kind in [('birth_date','DATE'),('age_recorded','INTEGER'),('recorded_on','DATE')]:
        if column not in {col['name'] for col in inspect(connection).get_columns('children')}:
            connection.execute(text(f'ALTER TABLE children ADD COLUMN {column} {kind} NULL'))

def months_since(start,today):
    return (today.year-start.year)*12 + today.month-start.month - int(today.day<start.day)

def age_info(c,latest=None):
    today=date.today()
    if c.birth_date:
        age=months_since(c.birth_date,today)
    elif c.recorded_on:
        age=c.age_recorded+months_since(c.recorded_on,today)
    elif latest:
        age=latest.age+months_since(latest.day,today)
    else:
        age=None
    return dict(months=age,aged_out=age is not None and age>=60)

def current_age(db,c):
    latest=db.scalar(select(Visit).where(Visit.child==c.id).order_by(Visit.day.desc(),Visit.id.desc()).limit(1))
    return age_info(c,latest)

def hashed(password,salt=None):
    salt = salt or secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(password.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()

def predict(rows):
    x = pd.DataFrame(rows,columns=['s135','weight_kg','s1324','s136','id04a'])
    return model.predict_proba(x)[:,1]

def current_score(a,sex):
    # The old SVM has no modern geography. Use the same mix of historical
    # categories for every district, without inventing an old/new crosswalk.
    return float(predict([[a.age,a.weight,a.height,sex,p] for p in provinces]).mean())

def seed(db):
    admin = User(name='Yvonne Mukabera',role='Administrator',email='admin@nutricare.test',password=hashed('NutriDemo26!'))
    worker = User(name='Alice Ineza',role='Health worker',email='worker@nutricare.test',password=hashed('NutriDemo26!'))
    db.add_all([admin,worker])
    rng = random.Random(17)
    rows,visits = [],[]
    for i in range(84):
        sex = i%2+1
        first = ('Eric Jean David Daniel Patrick Samuel Yves Paul Noah Isaac Kevin Emmanuel'.split() if sex==1 else 'Aline Alice Grace Diane Anne Esther Hope Sarah Joyce Ella Bella Ruth'.split())[i//7]
        name = first+' '+'Mugisha Uwase Niyonsaba Ishimwe Irakoze Nkurunziza Habimana'.split()[i%7]
        c = Child(name=name,sex=sex,province=rng.choice(provinces))
        db.add(c)
        db.flush()
        age = rng.randint(9,55)
        offset = rng.choice([-8,-4,-2,0,1,2,4])
        for j in range(rng.choice([1,2,2,3,4])):
            a = age-j*2
            h = round(52+26*(1-2.718**(-a/10))+.52*a+offset,1)
            w = round((3.6+7.5*(1-2.718**(-a/9))+.135*a+.16*offset)*rng.uniform(.83,1.08),1)
            rows.append([a,w,h,sex,c.province])
            visits.append(Visit(child=c.id,age=a,height=h,weight=w,sex=sex,province=c.province,
                day=date.today()-timedelta(days=j*60+rng.randrange(38)),worker=worker.name))
    save_examples(db,rows,visits)
    extra_examples(db,worker)
    db.commit()

def extra_examples(db,worker):
    rows,visits=[],[]
    for i,name in enumerate(['Lina Uwera','Tom Mugabo','Ella Umutesi','Ben Gatera','Lise Keza','Mike Ntwari','Anne Kamanzi','Jules Muneza','Yvan Rukundo','Jeanne Ingabire','Jolie Isimbi','Emile Tuyisenge']):
        c=Child(name=name,sex=2-i%2,province=provinces[i%len(provinces)])
        db.add(c)
        db.flush()
        for j in range(3):
            age=30+i-3*j
            h=80+i*.75-1.4*j
            w=round(9.5+i*.22-.35*j,1)
            rows.append([age,w,h,c.sex,c.province])
            visits.append(Visit(child=c.id,age=age,height=h,weight=w,sex=c.sex,province=c.province,
                day=date.today()-timedelta(days=j*90+i*3),worker=worker.name))
    save_examples(db,rows,visits)

def save_examples(db,rows,visits):
    for v,p in zip(visits,predict(rows)):
        v.score=float(p)
    db.add_all(visits)

with Session(engine) as db:
    if not db.scalar(select(User)):
        seed(db)
    # Apply staff defaults on both new and existing installations.
    for email, role, phone, district in (
        ('admin@nutricare.test', 'Administrator', '+250793835394', 'Nyarugenge'),
        ('worker@nutricare.test', 'Health worker', '+250725156108', 'Gicumbi'),
    ):
        staff = db.scalar(select(User).where(User.email == email, User.role == role))
        if staff:
            staff.district = district
            if not db.scalar(select(User.id).where(User.phone == phone, User.id != staff.id)):
                staff.phone = phone
    # Only the original, unchanged fictional profiles get sample locations.
    extra = 'Lina Uwera|Tom Mugabo|Ella Umutesi|Ben Gatera|Lise Keza|Mike Ntwari|Anne Kamanzi|Jules Muneza|Yvan Rukundo|Jeanne Ingabire|Jolie Isimbi|Emile Tuyisenge'.split('|')
    for c in db.scalars(select(Child).where(Child.district.is_(None),Child.id<=96)):
        i=c.id-1
        if i<84:
            first=('Eric Jean David Daniel Patrick Samuel Yves Paul Noah Isaac Kevin Emmanuel' if i%2==0 else 'Aline Alice Grace Diane Anne Esther Hope Sarah Joyce Ella Bella Ruth').split()[i//7]
            expected=first+' '+'Mugisha Uwase Niyonsaba Ishimwe Irakoze Nkurunziza Habimana'.split()[i%7]
        else:
            expected=extra[i-84]
        if c.name==expected:
            c.district=list(districts)[i%30]
            for v in db.scalars(select(Visit).where(Visit.child==c.id,Visit.district.is_(None),Visit.id<=227)):
                v.district=c.district
    # Preserve the original model inputs separately from the current address.
    for kind in (Child, Visit):
        for record in db.scalars(select(kind).where(kind.province.in_(provinces))):
            record.survey_location=record.province
            record.province=districts.get(record.district)
    db.commit()

def session():
    with Session(engine) as db:
        yield db

def require(token:str|None=Cookie(None),db=Depends(session)):
    try:
        u=db.get(User,jwt.decode(token or '',key,algorithms=['HS256'])['uid'])
        if u and u.active:
            return u
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(401,'Please sign in again.')

def admin(u=Depends(require)):
    if u.role!='Administrator':
        raise HTTPException(403,'Administrator access required.')
    return u

def fields(obj):
    result={c.name:getattr(obj,c.name) for c in obj.__table__.columns if c.name not in ('password','survey_location')}
    if 'district' in result:
        result['province']=districts.get(obj.district)
    return result

def owner(u):
    # Staff share the existing practice. Each caregiver has a private registry.
    return None if u.role in ('Administrator','Health worker') else u.id

def profile_for(db,u,cid):
    return db.scalar(select(Child).where(Child.id==cid,Child.owner_id==owner(u)))

def mobile(value):
    number=re.sub(r'[\s()-]','',value)
    match=re.fullmatch(r'(?:\+?250|0)?(7[0-9]{8})',number)
    if not match:
        raise HTTPException(422,'Enter a Rwandan mobile number, for example 078 123 4567.')
    return '+250'+match.group(1)

@app.get('/api/districts')
def public_districts():
    return list(districts)

Relationship = Literal['Parent','Guardian','Grandparent','Sibling','Other family member','Babysitter','Other caregiver']

class Signup(BaseModel):
    relationship:Relationship|None=None
    name:str=Field(min_length=2,max_length=80)
    phone:str=Field(max_length=32)
    district:str
    email:str|None=Field(default=None,max_length=120)
    password:str=Field(min_length=8,max_length=128)

def signed_in(u,response):
    response.set_cookie('token',jwt.encode(dict(uid=u.id,exp=int(time.time())+28800),key,algorithm='HS256'),httponly=True,samesite='strict',max_age=28800)
    return fields(u)

@app.post('/api/register',status_code=201)
def register(form:Signup,response:Response,db=Depends(session)):
    return signed_in(create_user(form,'Caregiver',db),response)

def create_user(form,role,db):
    name=' '.join(form.name.split())
    if len(name)<2 or not any(ch.isalpha() for ch in name):
        raise HTTPException(422,'Enter your full name.')
    if form.district not in districts:
        raise HTTPException(422,'Select a district.')
    email=(form.email or '').strip().lower() or None
    if email and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email):
        raise HTTPException(422,'Enter a valid email or leave it blank.')
    u=User(name=name,phone=mobile(form.phone),email=email,district=form.district,
           role=role,relationship=form.relationship if role=="Caregiver" else None,password=hashed(form.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'That phone number or email is already registered. Try signing in.')
    return u

class Credentials(BaseModel):
    # Accept the original email key for existing clients.
    identifier:str=Field(default='',max_length=120)
    email:str=Field(default='',max_length=120)
    password:str=Field(min_length=8,max_length=128)

@app.post('/api/login')
def login(form:Credentials,response:Response,db=Depends(session)):
    ident=(form.identifier or form.email).strip().lower()
    if '@' in ident:
        lookup=User.email==ident
    elif re.fullmatch(r'[+0-9 ()-]+',ident):
        lookup=User.phone==mobile(ident)
    else:
        lookup=func.lower(User.name)==' '.join(ident.split())
    matches=db.scalars(select(User).where(lookup).limit(2)).all()
    if len(matches)>1:
        raise HTTPException(401,'This name matches multiple accounts. Use your phone number or email.')
    u=matches[0] if matches else None
    if not u or not u.active or not hmac.compare_digest(hashed(form.password,u.password.split(':')[0]),u.password):
        raise HTTPException(401,'Incorrect sign-in details or disabled account.')
    return signed_in(u,response)

@app.post('/api/logout')
def logout(response:Response):
    response.delete_cookie('token')

@app.get('/api/data')
def data(u=Depends(require),db=Depends(session)):
    visits=db.scalars(select(Visit).join(Child).where(Child.owner_id==owner(u)).order_by(Visit.day.desc(),Visit.id.desc())).all()
    latest={v.child:v for v in reversed(visits)}
    return dict(me=fields(u),today=date.today(),districts=districts,
        children=[fields(c)|age_info(c,latest.get(c.id)) for c in db.scalars(select(Child).where(Child.owner_id==owner(u)).order_by(Child.id.desc()))],
        visits=[fields(v) for v in visits],
        users=[fields(a) for a in db.scalars(select(User))] if u.role=='Administrator' else [])

class Account(Signup):
    role:Literal['Administrator','Health worker']

@app.post('/api/users')
def add_user(a:Account,u=Depends(admin),db=Depends(session)):
    return fields(create_user(a,a.role,db))

@app.post('/api/users/{uid}/toggle')
def toggle(uid:int,u=Depends(admin),db=Depends(session)):
    target=db.get(User,uid)
    if not target or uid==u.id:
        raise HTTPException(400,'Choose another account.')
    target.active=not target.active
    db.commit()

class Profile(BaseModel):
    relationship:Relationship|None=None
    name:str=Field(min_length=2,max_length=80,pattern=r'\S')
    sex:Literal[1,2]
    birth_date:date|None=None
    district:str
    id:int|None=None

@app.post('/api/children')
def child(a:Profile,u=Depends(require),db=Depends(session)):
    if a.district not in districts:
        raise HTTPException(422,'Choose a valid district.')
    c=Child(owner_id=owner(u)) if a.id is None else profile_for(db,u,a.id)
    if not c:
        raise HTTPException(404,'Child not found.')
    if a.birth_date and a.birth_date>date.today():
        raise HTTPException(422,'Birth date cannot be in the future.')
    if a.birth_date:
        c.birth_date=a.birth_date
        c.age_recorded=c.recorded_on=None
    if u.role=='Caregiver':
        if 'relationship' in a.model_fields_set:
            c.relationship=a.relationship
        elif a.id is None:
            c.relationship=u.relationship
    c.name,c.sex,c.district=a.name.strip(),a.sex,a.district
    c.province=districts[a.district]
    db.add(c)
    db.commit()
    return fields(c)|current_age(db,c)

@app.post('/api/children/{cid}/archive')
def archive(cid:int,u=Depends(admin),db=Depends(session)):
    c=profile_for(db,u,cid)
    if not c:
        raise HTTPException(404,'Child not found.')
    c.archived=not c.archived
    db.commit()

class OlderAge(BaseModel):
    age:int=Field(ge=60,le=215)

@app.post('/api/children/{cid}/age')
def record_age(cid:int,a:OlderAge,u=Depends(require),db=Depends(session)):
    c=profile_for(db,u,cid)
    if not c or c.archived or c.birth_date:
        raise HTTPException(422,'Check the child profile and date of birth.')
    c.age_recorded=a.age
    c.recorded_on=date.today()
    db.commit()
    return fields(c)|current_age(db,c)

class Reading(BaseModel):
    child:int
    age:int=Field(ge=0,le=59)
    weight:float=Field(ge=2,le=25)
    height:float=Field(ge=40,le=130)

def import_csv(content,worker,workspace):
    from sqlalchemy.exc import IntegrityError
    def digest(*parts):
        if workspace is not None:
            parts=(workspace,*parts)
        return hashlib.sha256(repr(parts).encode()).hexdigest()
    def clean(name):
        return ' '.join(name.casefold().split())

    with Session(engine) as db:
        def save(row,sex,district,age,reading,score,stats):
            ref=row.get('child_id','').strip().upper()
            name=clean(row['name'])
            identity=digest('id',ref) if ref else digest('anonymous',name,sex,district,age,
                reading.weight if reading else None,reading.height if reading else None)
            if ref.startswith('NC-'):
                if not ref[3:].isdigit() or len(ref)>12 or not ref[3:].isascii():
                    return 'Invalid NutriCare ID'
                child=db.get(Child,int(ref[3:]))
                if not child or child.owner_id!=workspace:
                    return 'Unknown NutriCare ID'
            else:
                match=db.get(CsvEntry,identity)
                child=db.get(Child,match.child) if match else None
            if child:
                if child.owner_id!=workspace:
                    return "Unknown NutriCare ID"
                if clean(child.name)!=name or child.sex!=sex:
                    return 'Child ID belongs to another name or sex'
                if child.archived:
                    return 'Archived child'
            else:
                child=Child(owner_id=workspace,name=row['name'],sex=sex,district=district,province=districts[district])
                db.add(child)
                db.flush()
                db.add(CsvEntry(fingerprint=identity,child=child.id))
                stats['children']+=1
            key=digest('record',child.id,age,district,reading.weight if reading else None,
                       reading.height if reading else None,row.get('visit_id',''))
            if db.get(CsvEntry,key):
                stats['duplicates']+=1
                return
            if child.district!=district:
                return 'District differs from profile. Check the child ID or edit the profile.'
            info=current_age(db,child)
            if child.birth_date and info['months']!=age:
                return 'Age differs from date of birth'
            if info['aged_out'] and age<60:
                return 'Child already aged out'
            visit_id=None
            if reading:
                visit=Visit(child=child.id,age=age,height=reading.height,weight=reading.weight,
                    sex=sex,district=district,province=districts[district],worker=worker,day=date.today(),score=score)
                db.add(visit)
                db.flush()
                visit_id=visit.id
                stats['visits']+=1
            elif not child.birth_date:
                child.age_recorded=age
                child.recorded_on=date.today()
            db.add(CsvEntry(fingerprint=key,child=child.id,visit=visit_id))
            db.flush()
        try:
            response=batch.screen(content,districts,Reading,current_score,save)
            db.commit()
            return response
        except IntegrityError:
            db.rollback()
            raise HTTPException(409,'Another import overlapped. Retry the CSV.')

@app.post('/api/batch/assess')
async def batch_assess(request:Request,filename:str,u=Depends(require)):
    if not filename.lower().endswith('.csv') or request.headers.get('content-type','').split(';')[0]!='text/csv':
        raise HTTPException(415,'Only CSV files are accepted.')
    content=bytearray()
    async for chunk in request.stream():
        if len(content)+len(chunk)>1024*1024:
            raise HTTPException(413,'CSV files must be 1 MB or smaller.')
        content.extend(chunk)
    return await run_in_threadpool(import_csv,content,u.name,owner(u))

@app.post('/api/{action}')
def assess(action:Literal['predict','save'],a:Reading,u=Depends(require),db=Depends(session)):
    c=profile_for(db,u,a.child)
    if not c or c.archived:
        raise HTTPException(400,'Select an active child.')
    info=current_age(db,c)
    if info['aged_out']:
        raise HTTPException(422,'This child has aged out of under-five screening.')
    if c.birth_date and info['months']!=a.age:
        raise HTTPException(422,'Age does not match the birth date. Refresh the profile.')
    if c.district not in districts:
        raise HTTPException(422,'Edit the child profile to select a current district first.')
    score=current_score(a,c.sex)
    v=Visit(**a.model_dump(),district=c.district,province=districts[c.district],sex=c.sex,worker=u.name,score=score,day=date.today())
    if action=='save':
        db.add(v)
        db.commit()
    return fields(v)

@app.get('/api/report.xlsx')
def report(child:int|None=None,u=Depends(require),db=Depends(session)):
    book=Workbook()
    sheet=book.active
    sheet.title='Academic demo'
    sheet.append(['Date','Child ID','Child','Sex code','District','Province','Age (mo)','Weight (kg)','Height (cm)','SVM probability','Demo band','Worker'])
    query=select(Visit,Child).join(Child).where(Child.owner_id==owner(u)).order_by(Visit.day.desc())
    if child:
        query=query.where(Child.id==child)
    for v,c in db.execute(query):
        sheet.append([v.day,c.id,c.name,v.sex,v.district,districts.get(v.district),v.age,v.weight,v.height,v.score,
            'High' if v.score>=.7 else 'Moderate' if v.score>=.4 else 'Low',v.worker])
        for col in [3,12]:
            sheet.cell(sheet.max_row,col).data_type='s'
    sheet.freeze_panes='A2'
    for col in 'ABCDEFGHIJKL':
        sheet.column_dimensions[col].width=22
    out=io.BytesIO()
    book.save(out)
    return Response(out.getvalue(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=NutriCare.xlsx'})

app.mount('/',StaticFiles(directory="dist",html=True,check_dir=False),name='web')
