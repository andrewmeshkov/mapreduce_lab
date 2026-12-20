from pathlib import Path
import csv,io,zipfile,json,re,hashlib
from collections import Counter
import duckdb
a=Path('base.jsonl').read_bytes()
assert a==Path('sql.jsonl').read_bytes()
print('identical keys and counts:',len(a.splitlines()),hashlib.sha256(a).hexdigest())
rows=list(map(json.loads,open('jobs.jsonl',encoding='utf8')))
ids={r['id'] for r in rows if re.search(r'\bjava\b',r['title'].lower())}
sql=Path('counts.sql').read_text('utf-8-sig').split('), singles AS')[0].replace('s3://hh-lake/raw/jobs.jsonl','jobs.jsonl')+') SELECT id FROM jobs'
assert ids=={i for i, in duckdb.connect().execute(sql).fetchall()}
print('identical ID sets',len(ids),'substring',sum('java' in r['title'].lower() for r in rows))
x={}
with zipfile.ZipFile('hh3.zip') as z:
    for f in sorted(z.namelist()):
        for r in csv.DictReader(io.TextIOWrapper(z.open(f),encoding='utf-8-sig')):
            i=r['url'].split('vacancyId=')[-1]
            if i not in x or r['created']>x[i]['created']:x[i]=r
d=[r for r in rows if r['id'] in ids and r['salary']]
for key in ['postgresql;ооп','postgresql','java;sql;ооп','java;sql','java;jms','linux;mysql','java ee;spring framework;sql','java;linux;mysql']:
    group=[r for r in d if set(key.split(';'))<=set(s.lower().strip() for s in r['skills'])]
    print(key,len(group),'employers',len(set(x[r['id']]['employer'] for r in group)),Counter(x[r['id']]['experience'] for r in group))
for k in (2,3):
    r=list(csv.DictReader(open(f'results/pay{k}.csv',encoding='utf-8-sig')))
    for threshold in (5,20):
        sub=[x for x in r if int(x['paid'])>=threshold]
        print(k,threshold,len(sub),sub[0]['stack'],sub[0]['delta'],sub[-1]['stack'],sub[-1]['delta'])


