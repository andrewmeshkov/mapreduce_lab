from pathlib import Path
import gzip,requests,hashlib,zipfile,io
import duckdb
if not Path('rustfs.exe').exists():
    r=requests.get('https://github.com/rustfs/rustfs/releases/download/1.1.0/rustfs-windows-x86_64-v1.1.0.zip',timeout=120)
    r.raise_for_status()
    assert hashlib.sha256(r.content).hexdigest()=='4252b25f06682cd08de9b4a97ed5aed95dad3fa0c8cb0cf46b7f08a7276ac664'
    z=zipfile.ZipFile(io.BytesIO(r.content))
    Path('rustfs.exe').write_bytes(z.read(next(n for n in z.namelist() if n.endswith('rustfs.exe'))))
v=duckdb.sql('pragma version').fetchall()[0][0]
platform=duckdb.sql('pragma platform').fetchall()[0][0]
r=requests.get(f'https://extensions.duckdb.org/{v}/{platform}/httpfs.duckdb_extension.gz',timeout=60)
r.raise_for_status()
ext=Path('httpfs.duckdb_extension')
ext.write_bytes(gzip.decompress(r.content))
duckdb.load_extension(str(ext.resolve()))


