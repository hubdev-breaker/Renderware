"""Exercise the shipped settings panel on Chromium, including actual context recreation."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys

def run(page,path):
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)[:300]))
    page.set_default_timeout(240000)
    page.goto(path.resolve().as_uri())
    def ready():
        page.wait_for_function("!document.getElementById('tune').disabled && document.getElementById('status').hidden")
    def active():
        page.wait_for_function("!document.getElementById('sInputs').disabled")
        assert not errors,errors
    def value(key):
        return page.locator('#'+key).text_content()
    def click(key):
        print('Click',key,flush=True)
        page.locator('#'+key).click()
    def option(key,v):
        print('Set',key,v,flush=True)
        page.locator('#'+key).select_option(str(v))
        active()
    def wait(expression):
        page.wait_for_function('()=>'+expression)
        assert not errors,errors
    def picture(label):
        folder=os.getenv('RW_SCREENSHOTS')
        if folder:page.screenshot(path=str(Path(folder)/(label+'.png')))
    def check_gl():
        assert page.evaluate("""()=>{const g=scene.getContext('webgl2');
            return !g.isContextLost() && g.getError()===g.NO_ERROR &&
              document.getElementById('sAAReal').textContent===(g.getParameter(g.SAMPLES)?g.getParameter(g.SAMPLES)+'×':'Não')}""")
    ready()
    click('tune')
    check_gl()
    print('Initial',value('sBuffer'),value('sAAReal'),value('sAtlas'),value('sMaterial'),flush=True)
    picture('settings')
    assert page.evaluate("document.getElementById('sBody').scrollWidth<=document.getElementById('sBody').clientWidth")
    assert page.locator('#sPre').get_attribute('aria-pressed')=='true'
    initial=value('sBuffer')
    page.locator('#sScale').evaluate("(e)=>{e.value=85;e.dispatchEvent(new Event('input'))}")
    page.wait_for_timeout(550)
    assert page.locator('#sScale').input_value()=='85'
    page.locator('#sScale').dispatch_event('change')
    wait("document.getElementById('sPercent').textContent==='85%'")
    assert value('sBuffer')!=initial
    click('sOne')
    assert value('sBuffer')==initial
    option('sCap',30)
    option('sCapture',128)
    option('sFaces',2)
    option('sWork',4)
    assert value('sCaptureInfo').startswith('128 × 128')
    if page.locator('#sPlane').is_visible():
        option('sMirror',0)
        assert value('sMirrorInfo')=='Desligado'
        option('sMirror',75)
        option('sMirrorLimit',512)
        wait("document.getElementById('sMirrorInfo').textContent.includes('×')")
    click('sHybrid')
    assert page.locator('#worldState').get_attribute('data-gi')=='baked'
    click('sPre')
    option('sCompact',1)
    option('sRadiance',1)
    click('sLight')
    active()
    assert page.locator('#light').get_attribute('aria-pressed')=='true'
    print('Changed',value('sAtlas'),value('sCaptureInfo'),value('sGI'),flush=True)
    check_gl()
    click('sReset')
    active()
    wait("document.getElementById('sCapture').value==='0' && document.getElementById('medium').getAttribute('aria-pressed')==='true'")
    assert page.locator('#sCompact').input_value()==page.locator('#sCap').input_value()=='0'
    click('sDone')
    click('scanOpen')
    click('vTune')
    assert page.locator('#settings').is_visible()
    page.keyboard.press('Escape')
    click('vExit')
    page.keyboard.press('o')
    assert page.locator('#settings').is_visible()
    click('sMeasure')
    wait("document.getElementById('sTime').textContent.startsWith('Teste')")
    print('Measured',value('sTime'),value('sRate'),flush=True)
    option('sCap',45)
    option('sAA',0)
    assert page.locator('#sRestart').is_visible()
    with page.expect_navigation(wait_until='domcontentloaded',timeout=240000):
        click('sRestart')
    ready()
    wait("document.getElementById('settings').open")
    check_gl()
    assert value('sAAReal')=='Não' and page.locator('#sCap').input_value()=='45'
    assert page.locator('#sError').is_hidden()
    print('PASS: actual MSAA off after restart, settings, scale, probes, GI, meter, inspector and reset',flush=True)
    picture('restart')
    assert not errors,errors

if __name__=='__main__':
    with sync_playwright() as pw:
        args=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
        b=pw.chromium.launch(args=args,executable_path=os.getenv('CHROME'))
        try:
            p=b.new_page(viewport={'width':390,'height':760},device_scale_factor=1)
            run(p,Path(sys.argv[1]))
        except Exception:
            print(p.evaluate("()=>[document.getElementById('status')?.textContent,document.getElementById('sError')?.textContent]"))
            raise
        finally:b.close()
