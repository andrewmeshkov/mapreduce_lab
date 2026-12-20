from pathlib import Path
import os,subprocess,secrets,time,sys
import boto3
from botocore.config import Config
from contextlib import contextmanager

bucket='hh-lake'
source='raw/jobs.jsonl'
def client():
    return boto3.client('s3',endpoint_url='http://127.0.0.1:19283',
        aws_access_key_id=os.environ['LAB_KEY'],aws_secret_access_key=os.environ['LAB_SECRET'],
        region_name='us-east-1',config=Config(signature_version='s3v4',s3={'addressing_style':'path'},
        request_checksum_calculation='when_required',retries={'max_attempts':0},connect_timeout=2))

@contextmanager
def local():
    exe=Path(os.environ.get('RUSTFS_EXE','rustfs.exe' if Path('rustfs.exe').exists() else '../rustfs.exe')).resolve()
    root=Path('state').resolve()
    disks=[root/f'disk{i}' for i in range(1,5)]
    for d in disks:d.mkdir(parents=True,exist_ok=True)
    os.environ.update(LAB_KEY=secrets.token_hex(10),LAB_SECRET=secrets.token_hex(20))
    env=dict(os.environ,RUSTFS_ACCESS_KEY=os.environ['LAB_KEY'],RUSTFS_SECRET_KEY=os.environ['LAB_SECRET'],
        RUSTFS_UNSAFE_BYPASS_DISK_CHECK='true',RUSTFS_CONSOLE_ENABLE='false')
    print(subprocess.check_output([exe,'--version']).decode().splitlines()[0],'127.0.0.1:19283 disk1 disk2 disk3 disk4')
    with (root/'server.log').open('ab') as out:
        p=subprocess.Popen([exe,'server','--address','127.0.0.1:19283',*disks],env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            s=client()
            for _ in range(35):
                if p.poll() is not None:raise RuntimeError('See state/server.log')
                try:
                    buckets=s.list_buckets()['Buckets']
                    break
                except Exception:time.sleep(.4)
            else:raise RuntimeError('Startup failed')
            if not any(x['Name']==bucket for x in buckets):
                print('create_bucket',bucket,s.create_bucket(Bucket=bucket)['ResponseMetadata']['HTTPStatusCode'])
            yield s
        finally:
            if p.poll() is None:p.terminate();p.wait()

if __name__=='__main__':
    with local() as s:print(s.list_objects_v2(Bucket=bucket)['KeyCount'],'objects')


