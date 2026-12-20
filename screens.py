from playwright.sync_api import sync_playwright
from pathlib import Path
lines=Path('java.log').read_text('utf-8-sig').splitlines()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    page=b.new_page(viewport={'width':610,'height':70},device_scale_factor=2)
    for name,part in [('start',lines[:8]),('end',lines[-20:])]:
        p=Path('report')/(name+'.txt')
        p.write_text('\ufeff'+'\n'.join(part),encoding='utf8')
        page.goto(p.resolve().as_uri())
        page.screenshot(path=str(p.with_suffix('.png')),full_page=True)
    b.close()

