from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading
from playwright.sync_api import sync_playwright
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
out=Path("festival-screenshots");out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,args=["--no-sandbox"])
    for width,height in [(1440,900),(390,844),(320,568)]:
        ctx=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,is_mobile=width<768,has_touch=width<768,service_workers="block")
        def route(r):
            u=r.request.url
            if 'unpkg.com/leaflet@1.9.4/dist/leaflet.js' in u:r.fulfill(path='/tmp/leaflet.js',content_type='application/javascript')
            elif 'unpkg.com/leaflet@1.9.4/dist/leaflet.css' in u:r.fulfill(path='/tmp/leaflet.css',content_type='text/css')
            elif 'tile.openstreetmap.org/' in u:r.abort()
            else:r.continue_()
        ctx.route("**/*",route)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url,wait_until="domcontentloaded")
        page.locator(".wander-home").wait_for()
        assert page.evaluate("DATA.length") == 187
        assert page.evaluate("DATA.every(f=>monthsFor(f).every(m=>m>=1&&m<=12))")
        assert page.evaluate("monthLabel(DATA_MAP[200])") == "二月"
        assert page.evaluate("monthLabel(DATA_MAP[526])") == "十二月"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator(".calendar-feature").count()>=5
        assert page.locator(".calendar-feature .festival-photo").count()==3
        page.wait_for_function("Array.from(document.querySelectorAll('.calendar-feature .festival-photo')).every(img=>img.complete&&img.naturalWidth>0)")
        assert page.evaluate("new Set(DATA.map(f=>f.id)).size===187")
        assert page.evaluate("eventDate(DATA_MAP[1001])==='2027 年 6 月 24–26 日' && monthsFor(DATA_MAP[1002]).includes(3)")
        page.locator(".calendar-feature").filter(has_text="康提佛牙节").first.click()
        page.locator("#detail.show").wait_for()
        assert page.locator(".festival-photo-detail a").count()==2
        page.locator(".detail-close").click()
        page.locator('.tab[data-tab="calendar"]').click()
        if width in (1440,390):page.screenshot(path=str(out/f"calendar-{width}.png"))
        page.get_by_role("button",name="十二月",exact=True).click()
        assert page.locator("#month-planner").get_by_text("纽伦堡圣诞集市",exact=True).is_visible()
        assert page.locator("#month-planner").get_by_text("瓜达卢佩圣母节",exact=True).is_visible()
        page.get_by_role("button",name="六月",exact=True).click()
        assert page.locator("#month-planner").get_by_text("TENGER 世界萨满大会",exact=True).is_visible()
        page.locator(".calendar-feature").filter(has_text="TENGER 世界萨满大会").first.click()
        page.locator("#detail.show").wait_for()
        assert page.locator(".leaflet-atlas-world-pane path").count()>100
        page.wait_for_function("document.querySelector('.atlas-world-note').textContent.includes('暂不可用')",timeout=12000)
        assert "2027 日程待公布" in page.locator(".date-section").inner_text()
        assert "2026 年活动为 6 月 12–15 日" in page.locator(".date-section").inner_text()
        assert page.locator(".date-section a").get_attribute("href") == "https://worldshamanfestival.com/en/"
        if width==390:page.screenshot(path=str(out/"detail-390.png"))
        page.get_by_role("button",name="♡ 加入心愿单").click()
        assert page.evaluate("JSON.parse(localStorage.getItem('wc_wish')).includes(21)")
        page.locator(".detail-close").click()
        page.locator('.tab[data-tab="wishlist"]').click()
        assert page.locator("#sidebar").get_by_text("TENGER 世界萨满大会",exact=True).is_visible()
        if width<768:assert page.locator("#sidebar").evaluate("(e)=>e.classList.contains('mobile-show')")
        assert not errors, (width, errors)
        print(f"PASS {width}x{height}: month grouping, verified/archived schedule, source, favorites, list",flush=True)
        ctx.close()
    browser.close()
