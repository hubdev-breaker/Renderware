"""Optional end-to-end WebGL 2 test. Requires Playwright and Chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),
        args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    for mobile in (True,False):
        page=browser.new_page(viewport=dict(width=390,height=680) if mobile else dict(width=880,height=480),
                              has_touch=mobile,is_mobile=mobile,device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda e:errors.append(e.text[:600]) if e.type=='error' else None)
        page.set_default_timeout(90000)
        page.goto(Path('out/Casa.html' if mobile else 'out/player/index.html').resolve().as_uri())
        page.wait_for_function("document.querySelector('#status').hidden")
        for size in [(320,600),(390,680),(844,390),(1280,720),(390,680) if mobile else (880,480)]:
            page.set_viewport_size(dict(width=size[0],height=size[1]))
            assert page.evaluate("""()=>{const q=document.querySelector('#quality').getBoundingClientRect();
              return q.left>=0&&q.right<=innerWidth&&[...document.querySelectorAll('nav button')].every(b=>{
               const a=b.getBoundingClientRect();return !a.width||a.top>=q.bottom||a.left>=q.right})}"""),size
        def click(name):
            page.locator('#'+name).click()
            page.wait_for_function("!document.querySelector('#adaptive').disabled")
            assert page.locator('#status').is_hidden(),errors
            assert page.evaluate("()=>{let g=document.querySelector('canvas').getContext('webgl2');return !g.isContextLost()&&!g.getError()}"),errors
            assert not errors,errors
            print('touch' if mobile else 'desktop',name,flush=True)
        click('visit')
        click('adaptive')
        assert page.locator('#adaptive').get_attribute('aria-pressed')=='true'
        click('compact')
        if mobile:
            click('light');click('compact');click('maximum');click('compact')
        click('compare');click('bed')
        page.wait_for_function("document.querySelector('#reference').naturalWidth===1080")
        click('adaptive')
        assert page.locator('#adaptive').get_attribute('aria-pressed')=='false'
        click('exit');click('fps')
        assert page.locator('#meter').is_visible()
        page.close()
    browser.close()
