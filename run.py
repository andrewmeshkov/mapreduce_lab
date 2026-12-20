from storage import local,bucket,source
from compute import normalize,ranges
import hashlib,sys,subprocess,re,json,csv,math
from pathlib import Path
from statistics import median
from collections import Counter,defaultdict
from itertools import combinations

out=Path('results')
out.mkdir(exist_ok=True)
def write(name,header,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def analysis(s,pattern,ref):
    jobs=[]
    for batch in ranges(s,262144):
        for line in batch:
            x=json.loads(line)
            if re.search(pattern,x['title'].lower()):
                x['skills']=normalize(x)
                jobs.append(x)
    assert jobs
    pay=defaultdict(list)
    for x in jobs:
        if x['salary']:
            for k in (1,2,3):
                for a in combinations(x['skills'],k):pay[a].append(x['salary'])
    print('matched',len(jobs),'with skills',sum(bool(x['skills']) for x in jobs),'with salary',sum(bool(x['salary']) for x in jobs))
    for k in (1,2,3):
        data=sorted(((a,n) for a,n in ref.items() if len(a)==k),key=lambda p:(-p[1],p[0]))
        expected=sum(math.comb(len(x['skills']),k) for x in jobs)
        assert sum(n for a,n in data)==expected
        print('k',k,'distinct',len(data),'occurrences',expected)
        write(f'top{k}.csv',[f'skill{i+1}' for i in range(k)]+['count'],[(*a,n) for a,n in data])
        if k==1:continue
        effects=[]
        for a,n in data:
            if len(pay[a])<5:continue
            base=min(combinations(a,k-1),key=lambda t:(-ref[t],t))
            b,v=median(pay[base]),median(pay[a])
            effects.append((' + '.join(a),n,len(pay[a]),v,' + '.join(base),ref[base],len(pay[base]),b,v-b,round(100*(v/b-1),2)))
        write(f'pay{k}.csv',['stack','n','paid','median','base','base_n','base_paid','base_median','delta','pct'],sorted(effects,key=lambda x:-x[-2]))
    regions,ranking=[],[]
    cities=Counter(x['area'] for x in jobs)
    for area,n in cities.most_common(3):
        subset=[x for x in jobs if x['area']==area]
        sal=[x['salary'] for x in subset if x['salary']]
        regions.append([area,n,len(sal),median(sal) if sal else '',sum(bool(x['skills']) for x in subset)])
        for k in (1,2,3):
            c=Counter(a for x in subset for a in combinations(x['skills'],k))
            for a,f in sorted(c.items(),key=lambda p:(-p[1],p[0]))[:10]:
                ranking.append([area,k,' + '.join(a),f,round(100*f/n,2)])
    write('regions.csv',['area','n','paid','median','with_skills'],regions)
    write('regional_top.csv',['area','k','skills','count','pct'],ranking)
    print(regions)

def main(pattern):
    with local() as s:
        raw=Path('jobs.jsonl').read_bytes()
        s.put_object(Bucket=bucket,Key=source,Body=raw)
        assert s.get_object(Bucket=bucket,Key=source)['Body'].read()==raw
        print('s3://'+bucket+'/'+source,len(raw),'SHA256',hashlib.sha256(raw).hexdigest())
        print('Java | head_object',s.head_object(Bucket=bucket,Key=source)['ContentLength'],'bytes')
        ref=None
        perf=[]
        modes=['base','fast','sql']
        for run in range(4):
            for mode in (modes[run:]+modes[:run] if run<3 else ['fault']):
                subprocess.run([sys.executable,'compute.py',mode,pattern],check=True)
                current={tuple(a):n for a,n in map(json.loads,Path('counts.jsonl').read_text('utf8').splitlines())}
                if ref is None:ref=current
                if run==0 and mode in ('base','sql'):
                    Path(f'{mode}.jsonl').write_bytes(Path('counts.jsonl').read_bytes())
                    print(mode,'SHA256',hashlib.sha256(Path('counts.jsonl').read_bytes()).hexdigest())
                diff=sum(ref.get(a)!=current.get(a) for a in ref.keys()|current.keys())
                print('attempt',run+1,mode,'different keys',diff)
                assert diff==0
                perf.append([mode,run+1,*json.loads(Path('measurement.json').read_text())])
        write('profile.csv',['method','attempt','seconds','peak_MiB'],perf)
        analysis(s,pattern,ref)
        for f in sorted(out.glob('*.csv')):
            key='results/java/'+f.name
            data=f.read_bytes()
            s.put_object(Bucket=bucket,Key=key,Body=data)
            assert s.get_object(Bucket=bucket,Key=key)['Body'].read()==data
            print('verified',key,len(data))
if __name__=='__main__':
    main(r'\bjava\b')
