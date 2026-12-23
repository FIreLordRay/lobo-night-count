"""Drives index.html in headless Chrome the way a closing shift would. Run: python check_night_count.py"""
import base64, datetime, io, pathlib, re, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

PAGE = (pathlib.Path(__file__).parent / "index.html").read_text(encoding="utf-8")
CHROME = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(p).exists())
HELP = """
const $=id=>document.getElementById(id), T=()=>$('main').innerText.replace(/\\s+/g,' '), is=(c,m)=>{if(!c)throw Error(m+' | '+T().slice(0,300))};
const set=(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))};
const row=n=>[...document.querySelectorAll('#main li')].find(l=>l.innerText.includes(n)), box=n=>row(n).querySelector('input');
const tab=v=>document.querySelector(`[data-v=${v}]`).click(), act=a=>document.querySelector(`#main [data-act=${a}]`).click(), st=()=>$('status').textContent;
const raw=()=>localStorage.getItem('night-count'), saved=()=>{const s=JSON.parse(raw());s.nights=s.nights.nights||s.nights;return s};
"""
USE = """
is(st()==='8 of 19 counted','sample starts part way');
set(box('Red sauce'),'2'); is(st()==='9 of 19 counted'&&saved().counts[8]===2,'typing saves right away');
set(box('Red sauce'),''); is(st()==='8 of 19 counted'&&!(8 in saved().counts),'blank means not counted');
set(box('Red sauce'),'0'); is(saved().counts[8]===0,'zero is a real count');
set(box('Red sauce'),'2x'); is(row('Red sauce').innerText.includes('Numbers only')&&!(8 in saved().counts),'bad number refused');
set(box('Red sauce'),'-3'); is(!(8 in saved().counts),'no negatives');
row('Ketel One').querySelector('[data-d="1"]').click(); row('Ketel One').querySelector('[data-p="0.5"]').click(); is(saved().counts[15]===1.5&&box('Ketel One').value==='1.5','1 full + half bottle');
row('Ketel One').querySelector('[data-p="0.25"]').click(); is(saved().counts[15]===1.25,'switch to a quarter');
row('Ketel One').querySelector('[data-p="0.25"]').click(); is(saved().counts[15]===1,'tap again removes it');
row('Aperol').querySelector('[data-d="-1"]').click(); is(saved().counts[16]===0,'never below zero');
set(box('Flour'),'70'); is(row('Flour').innerText.includes('A lot more'),'slip of the finger flagged'); set(box('Flour'),'7'); is(!row('Flour').innerText.includes('A lot more'),'flag clears');
tab('order'); is(row('Shredded mozz').innerText.includes('6 cases')&&row('Shredded mozz').innerText.includes('Line 2 of 4 tubs'),'two spots: 5 cases + 2 tubs at 4 a case = 5.5, so 6'); is(row('Pepperoni').innerText.includes('2 cases'),'4-2.5 rounds up to 2'); is(row('Sausage').innerText.includes('2 cases'),'18 lb short at 10 lb a case');
is(!row('Cremini mushrooms'),'full items not ordered'); is(T().includes('not counted yet')&&T().includes('High Life'),'uncounted named'); is(!row('High Life'),'uncounted never ordered'); is(!T().includes('Dough')&&!T().includes('Red sauce'),'prep stays off the order');
tab('prep'); is(row('Dough balls').innerText.includes('16 trays')&&!row('Ricotta')&&T().includes('Red sauce')&&!T().includes('High Life'),'prep list on its own'); tab('order');
act('finish'); is($('askDlg').open&&$('aTitle').textContent==='8 not counted','warns first'); $('aGo').click();
is(saved().nights.length===2&&saved().nights[0].rows.length===11&&saved().nights[0].missed===8&&st()==='0 of 19 counted','night saved');
is(T().includes('From ')&&row('Shredded mozz').innerText.includes('6 cases')&&T().includes('High Life'),'order reads the same after saving');
$('undoBtn').click(); is(saved().nights.length===1&&st()==='11 of 19 counted','undo save'); act('finish'); $('aGo').click();
tab('past'); is(document.querySelectorAll('details').length===2,'both nights listed'); document.querySelector('details').open=true; act('reopen'); is(st()==='11 of 19 counted'&&saved().nights.length===1,'open it again');
tab('items'); act('add'); set($('iName'),'shredded MOZZ'); set($('iArea'),'walk-in'); set($('iPar'),'2'); $('iSave').click(); is($('iErr').textContent.includes('already'),'no duplicate items');
set($('iName'),'<img src=x onerror=alert(1)>'); set($('iPar'),'abc'); $('iSave').click(); is($('iErr').textContent.includes('number'),'par must be a number'); set($('iPar'),'2'); set($('iUnit'),'box'); $('iSave').click();
is(row('<img src=x')&&!document.querySelector('#main img'),'typed text stays text');
tab('count'); set(box('Ricotta'),'5'); is($('undo').hidden,'undo cannot wipe a newer count');
tab('items'); document.querySelector('[data-areaup=Bar]').click(); tab('count'); is([...document.querySelectorAll('.tape')].map(h=>h.textContent).join().includes('Line,Bar,Dry storage'),'area order: '+[...document.querySelectorAll('.tape')].map(h=>h.textContent)); is(saved().counts[2]===5,'moving keeps counts');
tab('items'); act('paste'); set($('tText'),'Shredded mozz, Walk-in, case, 10, Cheese and meat\\nLimes, Bar, case, x, Produce'); $('tGo').click(); is($('tErr').textContent.includes('Line 2')&&saved().items[0].par===8,'bad line stops the whole paste');
set($('tText'),'Shredded mozz, Walk-in, case, 10, Cheese and meat\\n\\nLimes\\tBar\\tcase\\t2\\tProduce'); $('tGo').click(); is(saved().items.length===21&&saved().items.find(i=>i.n==='Shredded mozz').par===10&&saved().items.find(i=>i.n==='Limes').par===2,'commas and spreadsheet rows');
const all=raw(); act('clear'); is(st()==='0 of 0 counted'&&T().includes('list is empty'),'clear'); act('sample'); is(st()==='8 of 19 counted'&&box('Ketel One'),'sample button'); tab('past'); act('restore'); set($('tText'),'junk'); $('tGo').click(); is($('tErr').textContent.includes('not a backup'),'junk backup refused');
set($('tText'),all); $('tGo').click(); is(raw()===all,'backup comes back exactly');
tab('count'); for(const i of document.querySelectorAll('.num input')) set(i,'1'); tab('order'); act('finish'); is(!$('askDlg').open&&saved().nights[0].missed===0,'full count saves with no warning');
"""
KITCHEN = """
const add=o=>{tab('items');act('add');for(const k in o) set($(k),o[k]);}, order=()=>{tab('order');return T()}, find=(n,a)=>saved().items.find(i=>i.n===n&&i.area===a);
tab('items'); act('clear'); add({iName:'Mozz',iArea:'Walk-in',iUnit:'case',iPar:'6',iSup:'Dairy'}); is($('iPerRow').hidden,'no extra question when the units match'); $('iSave').click();
add({iName:'mozz',iArea:'Line',iUnit:'tub',iPar:'2'}); is(!$('iPerRow').hidden&&$('iPerText').textContent==='How many tubs make one case?','asks for the conversion'); $('iSave').click(); is($('iErr').textContent.includes('tubs make one case'),'cannot skip it');
set($('iPer'),'0'); $('iSave').click(); is($('itemDlg').open,'zero refused'); set($('iPer'),'4'); $('iSave').click(); is(find('mozz','Line').sup==='Dairy'&&find('mozz','Line').buy==='case','second spot copies supplier and unit');
tab('count'); set(box('Mozz'),'5'); is(order().includes('mozz (Line)')&&!row('Mozz'),'held back until both spots are counted');
tab('count'); set(document.querySelectorAll('.num input')[1],'6'); is(order().includes('Nothing to order'),'extra on the line covers the walk-in: 1 short, 1 over');
tab('count'); set(document.querySelectorAll('.num input')[1],'1'); is(order()&&row('Mozz').innerText.includes('2 cases'),'1 + 0.25 rounds up to 2');
tab('items'); document.querySelectorAll('[data-edit]')[0].click(); set($('iBuy'),'bag'); set($('iPer'),'2'); $('iSave').click();
is(row('How many tubs make one bag'),'changing the order unit flags the other spot'); is(order().includes('Left out until you fix')&&!row('Mozz'),'and never guesses');
tab('items'); [...document.querySelectorAll('[data-edit]')].at(-1).click(); is($('iBuy').value==='bag','shows the new unit'); set($('iPer'),'8'); $('iSave').click(); is(order()&&row('Mozz').innerText.includes('1 bag'),'1/2 + 1/8 = 1 bag');
tab('items'); document.querySelectorAll('[data-edit]')[0].click(); $('iPrep').click(); is($('iSupRow').hidden,'no supplier for prep'); $('iSave').click(); is(!order().includes('Mozz')&&find('mozz','Line').sup==='Made here','both spots move to prep'); tab('prep'); is(row('Mozz').innerText.includes('1 bag'),'on the prep list');
tab('items'); document.querySelectorAll('[data-edit]')[0].click(); is($('iPrep').checked,'remembers prep'); $('iPrep').click(); $('iSave').click(); is(find('Mozz','Walk-in').sup==='No supplier'&&find('mozz','Line').sup==='No supplier','can be taken off prep');
tab('items'); act('paste'); set($('tText'),'Sausage, Walk-in, lb, 30, Meat, case'); $('tGo').click(); is($('tErr').textContent.includes('How many lb make one case'),'paste asks too'); set($('tText'),'Sausage, Walk-in, lb, 30, Meat, case, 10\\nSausage, Line, lb, 5\\nDough, Walk-in, tray, 9, made here'); $('tGo').click(); is($('tErr').textContent.includes('Line 2'),'second spot in a paste needs its own conversion'); set($('tText'),'Sausage, Walk-in, lb, 30, Meat, case, 10\\nSausage, Line, lb, 5, , , 10\\nDough, Walk-in, tray, 9, made here'); $('tGo').click();
is(find('Sausage','Line').sup==='Meat'&&find('Sausage','Line').per===10,'pasted spots match'); tab('count'); for(const [n,q] of [['Sausage',12],['Dough',4]]) set(box(n),String(q)); set([...document.querySelectorAll('#main li')].filter(l=>l.innerText.includes('Sausage'))[1].querySelector('input'),'3'); is(order()&&row('Sausage').innerText.includes('2 cases'),'(18+2)/10 is exactly 2, not 3');
act('finish'); if($('askDlg').open) $('aGo').click(); is(row('Sausage').innerText.includes('2 cases'),'same after saving');
tab('items'); act('paste'); set($('tText'),'Sausage, Walk-in, lb, 40, Meat'); $('tGo').click(); is(find('Sausage','Walk-in').par===40&&find('Sausage','Walk-in').per===10,'updating an amount keeps the conversion');
tab('items'); act('clear'); act('sample'); tab('items'); document.querySelector('[data-edit="4"]').click(); set($('iUnit'),'case'); set($('iBuy'),'case'); set($('iPar'),'3'); $('iSave').click();
is(!(4 in saved().counts)&&$('undoText').textContent.includes('Sausage'),'new unit throws out the old count and says so'); tab('count'); is(!row('Sausage').innerText.includes('Last'),'last night in pounds is not shown as cases'); is(saved().counts[1]===3,'other counts untouched');
tab('items'); document.querySelector('[data-edit="1"]').click(); set($('iPar'),'9'); $('iSave').click(); is(saved().counts[1]===3,'changing only the amount keeps the count');
"""
OLD_LIST = "{items:[{id:1,n:'Mozz',area:'Walk-in',unit:'case',par:8,sup:'Dairy'},{id:2,n:'Mozz',area:'Line',unit:'tub',par:4,sup:'Dairy'},{id:3,n:'Dough',area:'Walk-in',unit:'tray',par:9,sup:'Made here'}],counts:{},start:null,nights:[{start:Date.now()-86400000,end:Date.now()-86000000,missed:1,rows:[{id:1,n:'Mozz',area:'Walk-in',unit:'case',par:8,sup:'Dairy',q:5},{id:3,n:'Dough',area:'Walk-in',unit:'tray',par:9,sup:'Made here',q:4}]}]}"
COMING = """
const btn=(k,v)=>document.querySelector(`[data-${k}${v===undefined?'':`="${v}"`}]`), sup='Cheese and meat';
tab('order'); btn('ordered',sup).click(); is(!btn('ordered',sup)&&T().includes('ALREADY ORDERED')&&T().includes('6 cases Shredded mozz'),'ordered items leave the order'); is(btn('ordered','Produce'),'other suppliers stay');
$('undoBtn').click(); is(btn('ordered',sup)&&!T().includes('ALREADY ORDERED'),'undo'); btn('ordered',sup).click();
tab('count'); set(box('Shredded mozz'),'1'); tab('order'); is(row('Shredded mozz').innerText.includes('2 cases')&&row('Shredded mozz').innerText.includes('6 cases already coming'),'found less later: 7.5 short, 6 coming, 2 more');
act('finish'); $('aGo').click(); is(T().includes('ALREADY ORDERED')&&!T().includes('Did this come in'),'no question the same night');
btn('came').click(); is(row('Shredded mozz').innerText.includes('8 cases'),'marked as here: back to the full need'); is(!saved().coming.length,'and cleared');
"""
def NEXT(night): return "{items:[{id:1,n:'Mozz',area:'Walk-in',unit:'case',par:8,sup:'Dairy'},{id:2,n:'Milk',area:'Walk-in',unit:'case',par:3,sup:'Dairy'}],counts:{1:3,2:1},start:Date.now(),nights:[],coming:[{sup:'Dairy',night:" + night + ",lines:[{n:'Mozz',q:4,unit:'case'}]}]}"
def store(js): return "localStorage.setItem('night-count'," + js + ");"
ONE = "{items:[{id:1,n:'Pie',area:'Line',unit:'each',par:4,sup:'Us'}],counts:{1:3},start:Date.now()-3*86400000,last:Date.now()-3*86400000+40*60000,nights:[]}"
EXCEL = """
URL.createObjectURL=f=>{window.F=f;return 'x'}; HTMLAnchorElement.prototype.click=()=>{};
tab('items'); document.querySelector('[data-edit="4"]').click(); set($('iName'),'=1+1 <b>&\\u0001"é'); $('iSave').click();
tab('past'); act('excel'); F.arrayBuffer().then(b=>{document.title='XLSX '+F.name+'|'+btoa(String.fromCharCode(...new Uint8Array(b)))});
"""

def workbook_problem(title):
    """Reads the file with nothing but a zip and an XML reader. Returns what is wrong, or None."""
    name, data = title[5:].split("|")
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(data)))
    if z.testzip(): return "damaged zip"
    for f in z.namelist(): ET.fromstring(z.read(f))
    m = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    def grid(i):
        return [[c.findtext(f"{m}is/{m}t") if c.get("t") == "inlineStr" else float(c.findtext(f"{m}v")) for c in r] for r in ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")).iter(m + "row")]
    count, order, prep, nights = map(grid, (1, 2, 3, 4))
    yesterday = (datetime.datetime.now() - datetime.timedelta(days=1, hours=5, minutes=58)).date()
    tests = {
        "file name": re.fullmatch(r"Lobo count \d{4}-\d\d-\d\d\.xlsx", name),
        "sheet names": [x.get("name") for x in ET.fromstring(z.read("xl/workbook.xml")).iter(m + "sheet")] == ["Count", "Order", "Prep", "All nights"],
        "every item is there": len(count) == 20 and ["Shredded mozz", "Walk-in", 3, "case", 8, "Cheese and meat", "case", 1] in count,
        "uncounted says so": any(r[0] == "Flour" and r[2] == "not counted" for r in count) and ["Dry goods", "Flour (Dry storage)", "not counted"] in order,
        "order math": ["Cheese and meat", "Shredded mozz", 6, "case"] in order,
        "strange names stay text": ["Cheese and meat", '=1+1 <b>&"é', 2, "case"] in order and b"<f>" not in z.read("xl/worksheets/sheet2.xml"),
        "prep is separate": ["Dough balls", 16, "tray"] in prep and not any("Dough balls" in r for r in order),
        "real dates": len(nights) == 20 and datetime.date(1899, 12, 30) + datetime.timedelta(days=nights[1][0]) == yesterday,
    }
    return next((k for k, ok in tests.items() if not ok), None)

FINDING = """
is(!$('next').hidden,'Next shows while some are left'); $('next').click(); is(document.activeElement.id==='c8','first one missed'); $('next').click(); is(document.activeElement.id==='c9','then the one after, even if left blank');
row('Pickled').querySelector('[data-d="1"]').click(); $('next').click(); is(document.activeElement.id==='c13','carries on from the last tap'); set($('c18'),'1'); $('next').click(); is(document.activeElement.id==='c8','wraps to the top');
tab('order'); is($('next').hidden,'only on Count'); [...document.querySelectorAll('[data-find]')].find(b=>b.textContent==='Aperol').click(); is(document.activeElement.id==='c16','tap a missed name to go there');
tab('order'); act('finish'); $('aFind').click(); is(!$('askDlg').open&&document.activeElement.id==='c8'&&saved().nights.length===1,'Find them goes back without saving');
for(const i of document.querySelectorAll('.num input')) if(!i.value) set(i,'2'); is($('next').hidden,'gone when everything is counted');
"""
CASES = {
    "finding missed items": ("", FINDING),
    "Excel file": ("", EXCEL),
    "a closing shift": ("", USE),
    "spots, units and prep": ("", KITCHEN),
    "marking orders": ("", COMING),
    "asks the next night": (store(f"JSON.stringify({NEXT(chr(39) + 'Mon, Jan 5' + chr(39))})"), "tab('order'); is(T().includes('Did this come in?')&&T().includes('4 cases Mozz')&&!row('Mozz')&&row('Milk').innerText.includes('2 cases'),'holds only what was ordered'); document.querySelector('[data-still]').click(); is(row('Mozz').innerText.includes('1 case')&&row('Mozz').innerText.includes('4 cases already coming')&&!T().includes('Did this'),'5 short, 4 coming, 1 more'); $('undoBtn').click(); document.querySelector('[data-came]').click(); is(row('Mozz').innerText.includes('5 cases'),'it came and was counted, so 5 more'); tab('prep'); is(!T().includes('Did this'),'not on prep');"),
    "broken order data": (store(f"JSON.stringify(Object.assign({NEXT(chr(39) + 'x' + chr(39))},{{coming:[{{}}]}}))"), "is(st()==='8 of 19 counted','falls back instead of crashing');"),
    "saved before this update": (store(f"JSON.stringify({OLD_LIST})"), "tab('order'); is(row('Mozz').innerText.includes('3 cases')&&!T().includes('Dough'),'old night still reads'); tab('prep'); is(row('Dough').innerText.includes('5 trays'),'old Made here items land on prep'); tab('count'); const b=document.querySelectorAll('.num input'); set(b[0],'5'); set(b[2],'1'); tab('order'); is([...document.querySelectorAll('#main li')].map(l=>l.querySelector('.qty').textContent).join()==='3 cases,3 tubs','different units are never added together');"),
    "phone closed, reopened": (store(f"JSON.stringify({ONE.replace('3*86400000', '600000')})"), "is(st()==='1 of 1 counted'&&box('Pie').value==='3','count is still there');"),
    "forgot to save 3 nights ago": (store(f"JSON.stringify({ONE})"), "is(T().includes('never saved'),'says so'); act('finish'); tab('past'); is(T().includes('counted in 40 min'),'real time, not 3 days');"),
    "broken saved data": (store("'{oops'"), "is(st()==='8 of 19 counted','falls back to the sample'); is(localStorage.getItem('night-count-unreadable')==='{oops','and keeps the unreadable copy');"),
    "no storage allowed": ("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})", "set(box('Red sauce'),'2'); is(st()==='9 of 19 counted','still counts'); tab('order'); is(T().includes('not saving'),'warns it is not saving');"),
}

def run(case):
    first, then = CASES[case]
    html = PAGE.replace("<meta charset", f"<script>{first}</script><meta charset", 1).replace("</body>", f"<script>try{{{HELP}{then};document.title='PASS'}}catch(e){{document.title='FAIL '+e.message}}</script></body>")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f = pathlib.Path(t) / "t.html"
        f.write_text(html, encoding="utf-8")
        out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={t}/p", "--virtual-time-budget=3000", "--dump-dom", f.as_uri()], capture_output=True, timeout=50).stdout.decode("utf-8", "replace")
    m = re.search(r"<title>(.*?)</title>", out, re.S)
    title = m[1] if m else "FAIL no page"
    if case == "Excel file" and title.startswith("XLSX "):
        if len(sys.argv) > 1: pathlib.Path(sys.argv[1]).write_bytes(base64.b64decode(title.split("|")[1]))
        bad = workbook_problem(title)
        title = f"FAIL {bad}" if bad else "PASS"
    elif case == "Excel file": title = "FAIL " + title
    return case, title

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(run, CASES))
    for r in results:
        print(*r, sep=": ")
    sys.exit(any(r != "PASS" for _, r in results))
