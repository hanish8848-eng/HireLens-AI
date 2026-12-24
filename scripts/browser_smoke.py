from playwright.sync_api import sync_playwright
from pathlib import Path
import subprocess, os, time, urllib.request, sys, tempfile
os.chdir(Path(__file__).resolve().parents[1])
tmp = tempfile.TemporaryDirectory()
env={**os.environ,'HIRELENS_STATIC':str(Path('frontend/dist').resolve()),'HIRELENS_DB':str(Path(tmp.name)/'history.sqlite3')}
server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8766','--no-access-log'],cwd='backend',env=env)
try:
    for _ in range(40):
        try:
            urllib.request.urlopen('http://127.0.0.1:8766/api/health',timeout=1);break
        except Exception:time.sleep(.3)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,headless=True,args=['--no-sandbox','--disable-gpu','--single-process','--no-zygote'] if os.getenv('CHROMIUM_PATH') else [])
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8766')
        page.get_by_role('button',name='Load sample').click()
        page.wait_for_function("document.querySelector('#resume').value.includes('Alex Morgan')")
        page.get_by_label('Save score and skill labels locally').check()
        page.get_by_role('button',name='Analyze resume').click()
        page.get_by_text('Score breakdown',exact=True).wait_for()
        print('Score',page.locator('.gauge strong').inner_text())
        for tab,heading in [('Skills','Learning gaps'),('Interview','Practice questions'),('Roadmap','Personal learning roadmap')]:
            page.get_by_role('tab',name=tab).click()
            assert page.get_by_role('heading',name=heading).is_visible()
        with page.expect_download() as download:
            page.get_by_role('button',name='PDF report').click()
        assert Path(download.value.path()).read_bytes().startswith(b'%PDF')
        page.get_by_role('button',name='Analysis history').click()
        page.get_by_text('compatibility',exact=False).last.wait_for()
        page.on('dialog',lambda d:d.accept())
        page.get_by_role('button',name='Clear history').click()
        page.get_by_text('No saved analyses yet.').wait_for()
        page.get_by_role('button',name='Resume analysis').click()
        page.locator('input[type=file]').set_input_files('sample_resumes/alex-morgan-sample.docx')
        page.get_by_text('alex-morgan-sample.docx',exact=True).wait_for()
        page.get_by_role('button',name='Light mode').click()
        assert not page.locator('html').evaluate("(x)=>x.classList.contains('dark')")
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        print('Browser smoke passed: demo, score, tabs, PDF, history, DOCX upload, light theme, mobile overflow, no JS errors.')
        browser.close()
finally:
    server.terminate()
    server.wait()
    tmp.cleanup()
