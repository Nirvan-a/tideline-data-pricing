#!/usr/bin/env python3
"""Run rubric checks in Chromium without network access."""
from pathlib import Path
import json, sys, platform, os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
URL=(ROOT/'index.html').as_uri()
passing=[]
def check(id, condition):
    if not condition: raise AssertionError(id)
    passing.append(id)
    print(f"PASS {id}",flush=True)

def value(page,id): return page.locator('#'+id).inner_text()
def select(page,name,val):
    page.locator(f'input[name="{name}"][value="{val}"] + span').click()

def input_calls(page,n): page.locator('#calls').fill(str(n))
def recommend(page,name,amount):
    return value(page,'planName').startswith(name) and value(page,'total')==amount and page.locator('.recommended').count()==1

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN') or None,headless=True,args=['--no-sandbox','--no-zygote'])
    print('Python',sys.version.split()[0], 'OS',platform.platform(), 'Chromium',browser.version,flush=True)
    context=browser.new_context(viewport={'width':1200,'height':1000},offline=True,accept_downloads=True)
    page=context.new_page()
    errors=[]; external=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http://','https://')) else None)
    page.goto(URL); page.locator('#total').wait_for()
    check('F01',recommend(page,'近岸','¥246.20') and page.locator('#calls').input_value()=='58000' and not errors and not external)
    control=page.locator('.controls').bounding_box(); result=page.locator('.result').bounding_box()
    hbg=page.locator('header').evaluate('(e)=>getComputedStyle(e).backgroundImage')
    check('V01',control['x']+control['width']+10<=result['x'] and abs(control['y']-result['y'])<3 and 'linear-gradient' in hbg)
    page.screenshot(path=str(ROOT.parent/'clawhunt-desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    positions=[page.locator(s).bounding_box() for s in ['.controls','.result','[data-plan=shore]','[data-plan=bay]','[data-plan=ocean]']]
    check('V02',all(a['y']+a['height']<=b['y']+1 for a,b in zip(positions,positions[1:])) and page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    page.screenshot(path=str(ROOT.parent/'clawhunt-mobile.png'),full_page=True)
    page.set_viewport_size({'width':1200,'height':1000})
    recommended=page.locator('.recommended')
    v03_recommended=recommended.get_by_text('推荐',exact=True).count()==1 and recommended.evaluate('(e)=>getComputedStyle(e).borderTopWidth')=='2px'
    # Keyboard sequential navigation and selected states.
    page.locator('#calls').focus()
    expected=['slider','refresh','billing','reset','download','print']; actual=[]
    for _ in expected:
        page.keyboard.press('Tab')
        actual.append(page.evaluate('document.activeElement.name || document.activeElement.id'))
    check('V05',actual==expected and page.locator('input[name=refresh][value="60"]').is_checked() and page.locator('input[name=billing][value=monthly]').is_checked())
    check('Q02',recommend(page,'近岸','¥246.20') and value(page,'base')=='¥99.00' and value(page,'over')=='¥147.20')
    input_calls(page,58001)
    check('F02',page.locator('#calls').input_value()=='58001' and recommend(page,'海湾','¥249.00'))
    print('Q02 boundary: 58000 -> ¥246.20; 58001 -> ¥249.00',flush=True)
    page.locator('#slider').focus();page.keyboard.press('ArrowRight')
    check('F03',page.locator('#calls').input_value()=='59000' and recommend(page,'海湾','¥249.00'))
    select(page,'refresh','10')
    ok10=page.locator('[data-plan=shore]').get_by_text('时效不符',exact=True).count()==1
    select(page,'refresh','1')
    check('F04',ok10 and recommend(page,'远洋','¥699.00') and page.locator('.plan.off').count()==2)
    check('V03',v03_recommended and page.locator('.plan.off').get_by_text('时效不符',exact=True).count()==2 and '超过 1 分钟上限' in page.locator('[data-plan=bay]').inner_text())
    select(page,'refresh','60')
    input_calls(page,350000)
    check('Q03',recommend(page,'海湾','¥489.00') and value(page,'base')=='¥249.00' and value(page,'over')=='¥240.00')
    print('Q03 350000/month:',value(page,'planName'),value(page,'base'),value(page,'over'),value(page,'total'),flush=True)
    select(page,'billing','annual')
    check('Q04',recommend(page,'海湾','¥5,270.40') and value(page,'base')=='¥2,390.40' and value(page,'over')=='¥2,880.00')
    print('Q04 350000/year:',value(page,'base'),value(page,'over'),value(page,'total'),flush=True)
    check('F05','年基础预付' in value(page,'baseLabel') and '全年' in value(page,'period') and page.locator('[data-plan=bay] [data-field=total]').inner_text()=='¥5,270.40')
    import re
    prices=page.locator('.plan-price').all_inner_texts()
    check('V04',all(re.fullmatch(r'¥[\d,]+\.\d{2}',v) for v in prices) and '年基础预付' in value(page,'baseLabel') and '预计全年超额费' in value(page,'overLabel'))
    for bad in ['', '-1','2.5','1e4','abc','10000001',' 12','+1']:
        input_calls(page,bad)
        assert page.locator('#calls-error').is_visible() and page.locator('#validQuote').is_hidden() and page.locator('#invalidQuote').is_visible()
        assert page.locator('#download').is_disabled() and page.locator('#print').is_disabled() and page.locator('.recommended').count()==0
        assert page.locator('.plan-price').all_inner_texts()==['—','—','—']
    input_calls(page,350000)
    check('F06',recommend(page,'海湾','¥5,270.40') and page.locator('#download').is_enabled() and page.locator('#print').is_enabled())
    with page.expect_download() as d:page.locator('#download').click()
    text=d.value.path().read_text(encoding='utf-8-sig')
    check('F08',all(s in text for s in ['350,000','60 分钟','年付','海湾','¥5,270.40','¥2,390.40','¥2,880.00','近岸','远洋','不产生真实订单']))
    page.evaluate('window.print=()=>{window.printCalled=true}')
    page.locator('#print').click();called=page.evaluate('window.printCalled')
    page.emulate_media(media='print')
    check('F09',called and page.locator('.controls').is_hidden() and page.locator('.actions').is_hidden() and page.locator('#total').is_visible() and page.locator('.plan').count()==3)
    page.pdf(path=str(ROOT.parent/'clawhunt-print.pdf'),format='A4',print_background=True)
    page.emulate_media(media='screen')
    page.locator('#reset').click()
    check('F07',recommend(page,'近岸','¥246.20') and page.locator('#calls').input_value()=='58000' and page.locator('input[name=refresh][value="60"]').is_checked() and page.locator('input[name=billing][value=monthly]').is_checked())
    embedded=json.loads(page.locator('#tariff-data').text_content())
    check('Q01',embedded==json.loads((ROOT/'tariffs.json').read_text()) and embedded['billing']['overageBlockCalls']==1000)
    input_calls(page,0)
    zero=value(page,'over')=='¥0.00' and recommend(page,'近岸','¥99.00')
    input_calls(page,12000); exact=value(page,'over')=='¥0.00'
    input_calls(page,12001); plus=value(page,'over')=='¥3.20'
    input_calls(page,10000000)
    cap=page.locator('#calls-error').is_hidden() and page.locator('#download').is_enabled() and not any('NaN' in s for s in page.locator('.plan-price').all_inner_texts())
    # Independently recompute using fixture for many boundary cases against in-page quote.
    for c in [0,1,12000,12001,58000,58001,100000,100001,350000,500000,500001,10000000]:
     for refresh in [1,10,60]:
      for billing in ['monthly','annual']:
       actual=page.evaluate('a=>calculate(a[0],a[1],a[2])',[c,refresh,billing])
       calc=[]
       for z in embedded['plans']:
        base=z['baseCents'] if billing=='monthly' else z['baseCents']*12*80//100
        extra=max(0,c-z['includedCalls']); blocks=(extra+999)//1000
        over=blocks*z['overageBlockCents']*(12 if billing=='annual' else 1)
        calc.append((z['id'],base,over,base+over,blocks,z['refreshMinutes']<=refresh,z['order']))
       assert all((v['plan']['id'],v['base'],v['over'],v['total'],v['blocks'],v['eligible'])==t[:6] for v,t in zip(actual['quotes'],calc))
       assert actual['recommended']['plan']['id']==min((t for t in calc if t[5]),key=lambda t:(t[3],t[6]))[0]
    check('Q05',zero and exact and plus and cap and not errors and not external)
    required=['01-模拟委托.md','tariffs.json','assets/brief.svg','index.html','02-运行与来源.md','03-验收表.md','README.md']
    rights=(ROOT/'02-运行与来源.md').read_text()
    check('C01',all((ROOT/r).is_file() and (ROOT/r).stat().st_size>0 for r in required) and all(s in rights for s in ['非独占','AI 模型训练','评测','改写加工','合成']))
    assert len(passing)==20 and len(set(passing))==20, passing
    print('PASS 20/20 rubric conditions; 72 independent tariff combinations verified; 0 external HTTP requests; 0 page errors.',flush=True)
    context.close();browser.close()
