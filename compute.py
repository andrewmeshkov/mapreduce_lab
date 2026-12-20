from collections import Counter
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor,as_completed
from storage import client,bucket,source
from pathlib import Path
import json,re,os,sys,time,psutil
from functools import partial

def ranges(s,size):
    # Every newline ends a record, including when a UTF-8 character crosses a boundary.
    meta=s.head_object(Bucket=bucket,Key=source)
    n=meta['ContentLength']
    tail=b''
    for off in range(0,n,size):
        stop=min(n-1,off+size-1)
        r=s.get_object(Bucket=bucket,Key=source,Range=f'bytes={off}-{stop}',IfMatch=meta['ETag'])
        assert r['ResponseMetadata']['HTTPStatusCode']==206
        block=r['Body'].read()
        assert len(block)==stop-off+1
        lines=(tail+block).split(b'\n')
        tail=lines.pop()
        if lines:yield lines
    if tail:yield [tail]

def normalize(row):
    return sorted(set(x.strip(' ').lower() for x in row['skills'] if x.strip(' ')))

def mapper(lines,pattern,fail=False):
    local=Counter()
    for i,line in enumerate(lines):
        x=json.loads(line)
        if re.search(pattern,x['title'].lower()):
            skills=normalize(x)
            for k in (1,2,3):local.update(combinations(skills,k))
        if fail and i==len(lines)//2:raise ArithmeticError('injected mapper failure')
    return local

def mr(pattern,mode):
    s=client()
    counts=Counter()
    size=16384 if mode=='base' else 262144
    chunks=0
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending={}
        def reduce_one():
            f=next(as_completed(pending))
            i,lines=pending.pop(f)
            try:result=f.result()
            except ArithmeticError:
                print('mapper',i,'failed; discarded partial counts; retry=1')
                result=pool.submit(mapper,lines,pattern).result()
            counts.update(result)
        for i,lines in enumerate(ranges(s,size)):
            chunks+=1
            pending[pool.submit(mapper,lines,pattern,mode=='fault' and i==0)]=(i,lines)
            if len(pending)>=4:reduce_one()
        while pending:reduce_one()
    print('range_bytes',size,'batches',chunks)
    return counts

def sql():
    import duckdb
    db=duckdb.connect(config={'threads':3})
    db.load_extension(str(Path('httpfs.duckdb_extension').resolve()))
    db.execute(f"""CREATE SECRET (TYPE s3, KEY_ID '{os.environ["LAB_KEY"]}',
        SECRET '{os.environ["LAB_SECRET"]}', REGION 'us-east-1', URL_STYLE 'path',
        ENDPOINT '127.0.0.1:19283', USE_SSL false)""")
    db.execute(Path('counts.sql').read_text('utf-8-sig'))
    return {tuple(key):n for key,n in db.fetchall()}

if __name__=='__main__':
    mode,pattern=sys.argv[1:]
    start=time.perf_counter()
    res=sql() if mode=='sql' else mr(pattern,mode)
    elapsed=time.perf_counter()-start
    peak=psutil.Process().memory_info().peak_wset/1048576
    print(mode,round(elapsed,4),'s',round(peak,2),'MiB')
    Path('measurement.json').write_text(json.dumps([elapsed,peak]))
    with open('counts.jsonl','w',encoding='utf8') as f:
        for key in sorted(res):print(json.dumps([key,res[key]],ensure_ascii=False),file=f)

