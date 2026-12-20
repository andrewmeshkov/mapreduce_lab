from pathlib import Path
import csv,io,zipfile,json,hashlib
import requests
url='https://www.kaggle.com/api/v1/datasets/download/pavfedotov/heaadhunter-vacancies'
src=Path('hh3.zip')
if not src.exists():
    r=requests.get(url,timeout=90)
    r.raise_for_status()
    src.write_bytes(r.content)
print('zip',hashlib.sha256(src.read_bytes()).hexdigest())
rows={}
with zipfile.ZipFile(src) as z:
    for name in sorted(z.namelist()):
        for x in csv.DictReader(io.TextIOWrapper(z.open(name),encoding='utf-8-sig')):
            uid=x['url'].split('vacancyId=')[-1]
            assert uid.isdigit()
            pay=[float(x[k]) for k in ['salary_from','salary_to'] if x[k] and float(x[k])>0]
            job=dict(id=uid,title=x['vacancy'],skills=x['skills'].split(';'),area=x['area'],
                     salary=sum(pay)/len(pay) if pay and x['currency']=='RUR' else None,date=x['created'])
            if uid not in rows or rows[uid]['date']<job['date']:rows[uid]=job
with open('jobs.jsonl','w',encoding='utf8',newline='\n') as f:
    for job in rows.values():print(json.dumps(job,ensure_ascii=False),file=f)
print('rows',len(rows),'bytes',Path('jobs.jsonl').stat().st_size)

