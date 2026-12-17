"""Screen CSV rows and save eligible records transactionally."""
import csv
import io
import json
from collections import Counter
from fastapi import HTTPException, Response
from pydantic import ValidationError

required = ['name','sex','age_months','weight_kg','height_cm','district']
extra = ['province','score_percent','status','notes']
statuses = ['Low risk','Moderate risk','High risk','Aged out','Needs review']

def safe(value):
    return "'" + value if value.lstrip().startswith(('=','+','-','@')) else value

def screen(content, districts, reading, score, save):
    try:
        data = content.decode('utf-8-sig')
        if '\0' in data:
            raise ValueError()
        reader = csv.reader(io.StringIO(data,newline=''),strict=True)
        header = [s.strip().lower() for s in next(reader,[])]
        if not set(required).issubset(header) or len(set(header))!=len(header) or '' in header:
            raise HTTPException(422,'Use unique column headings including '+', '.join(required)+'. Download the template to check the format.')
        columns = [k for k in header if k not in extra]
        out = io.StringIO(newline='')
        writer = csv.writer(out)
        writer.writerow([safe(k) for k in columns]+extra)
        counts = Counter({s:0 for s in statuses})
        saved=dict(children=0,visits=0,duplicates=0)
        total=0
        for row in reader:
            if not any(v.strip() for v in row):
                continue
            total+=1
            if total>1000:
                raise HTTPException(413,'Upload up to 1,000 children at a time.')
            if len(row)!=len(header):
                raise HTTPException(422,f'Check the number of columns near line {reader.line_num}.')
            record = dict(zip(header,(v.strip() for v in row)))
            district = record['district'].title()
            province = districts.get(district,'')
            gender = {'male':1,'female':2,'m':1,'f':2,'1':1,'2':2}.get(record['sex'].lower())
            age = record['age_months']
            problems=[]
            if len(record['name'])>80:
                problems.append('Name exceeds 80 characters')
            if not record['name']:
                problems.append('Name missing')
            if not province:
                problems.append('Check district')
            if not gender:
                problems.append('Check sex')
            a=p=None
            percent=''
            status='Needs review'
            if not age.isascii() or not age.isdecimal() or len(age)>3 or int(age)>215:
                problems.append('Enter age in completed months (0-215)')
            elif int(age)>=60:
                status='Aged out'

            else:
                try:
                    a=reading(child=0,age=int(age),weight=record['weight_kg'],height=record['height_cm'])
                except ValidationError as exc:
                    for err in exc.errors():
                        problems.append('Check weight (2-25 kg)' if err['loc'][0]=='weight' else 'Check height (40-130 cm)')
                if not problems:
                    p=score(a,gender)
                    percent=f'{100*p:.4f}'
                    status=statuses[2 if p>=.7 else 1 if p>=.4 else 0]
            if not problems:
                note=save(record,gender,district,int(age),a,p,saved)
                if note:
                    problems.append(note)
                    status='Needs review'
                    percent=''
            else:
                status='Needs review'
            if status=='Aged out':
                problems.append('Outside 0-59 month range')
            counts[status]+=1
            writer.writerow([safe(record[k]) for k in columns]+[province,percent,status,'; '.join(problems)])
        if not total:
            raise HTTPException(422,'Add at least one child below the CSV header.')
    except (ValueError,csv.Error):
        raise HTTPException(422,'Choose a valid comma-separated CSV saved as UTF-8.')
    return Response(out.getvalue().encode('utf-8-sig'),media_type='text/csv',
        headers={'Content-Disposition':'attachment; filename="NutriCare-results.csv"',
                 'Cache-Control':'no-store','X-Counts':json.dumps(counts),'X-Saved':json.dumps(saved)})
