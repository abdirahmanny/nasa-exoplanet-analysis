"""Exercise the production static export, real read API, and full fallback.

Build with NEXT_PUBLIC_ATLAS_API_URL=http://127.0.0.1:8766, then run:
python frontend/tests/e2e.py
Set ATLAS_BROWSER_EXECUTABLE for a custom Chromium binary.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import urlopen
import gzip,json,os,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.app.api.bundle import rank_features
from playwright.sync_api import sync_playwright

@contextmanager
def servers():
    static=ThreadingHTTPServer(("127.0.0.1",8765),partial(SimpleHTTPRequestHandler,directory=str(ROOT/"frontend/out")))
    thread=Thread(target=static.serve_forever,daemon=True);thread.start()
    api=subprocess.Popen([sys.executable,"-m","uvicorn","backend.app.api.main:app","--host","127.0.0.1","--port","8766"],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                with urlopen("http://127.0.0.1:8766/health",timeout=.5) as response:
                    if response.status==200:break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("API failed to start")
        yield
    finally:
        api.terminate();api.wait(timeout=5)
        static.shutdown();static.server_close()

def run():
    with gzip.open(ROOT/"data/published/bundle.json.gz","rt") as f:bundle=json.load(f)
    rows=bundle["quality"]["rows"];rankings=rank_features(bundle,bundle["ranking"]["defaults"]);first,second=rankings[:2]
    root="http://127.0.0.1:8765"
    with servers(),sync_playwright() as p:
        kwargs={"headless":True,"args":["--no-sandbox","--disable-gpu","--disable-dev-shm-usage"]}
        if os.getenv("ATLAS_BROWSER_EXECUTABLE"):kwargs["executable_path"]=os.environ["ATLAS_BROWSER_EXECUTABLE"]
        browser=p.chromium.launch(**kwargs)
        page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True,reduced_motion="reduce")
        page.set_default_timeout(15000)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(root+"/")
        page.get_by_text(first["name"],exact=True).wait_for()
        page.get_by_text("Live API",exact=True).wait_for()
        assert float(page.locator(".hero-scene").evaluate("(e)=>parseFloat(getComputedStyle(e).animationDuration)"))<.1
        assert page.locator(".site-nav-gateway").count()==1
        assert page.locator(".hero-caption").count()==0
        assert page.locator(".hero-bottom .hero-stat").count()==4
        assert page.locator(".hero").evaluate("(e)=>parseFloat(getComputedStyle(e).borderRadius)")>=20
        page.get_by_role("link",name="Open observatory").click()
        page.get_by_role("heading",name=first["name"],exact=True).wait_for()
        page.locator(".site-nav-gateway").wait_for(state="detached")
        assert str(round(first["score"],1)) in page.locator(".profile-score strong").inner_text()
        page.get_by_role("button",name="Earth comparison",exact=True).click()
        page.get_by_text("LOG / LOG").wait_for()
        page.get_by_role("tab",name="Clustering",exact=True).click()
        page.get_by_role("heading",name="Model evaluation").wait_for()
        assert page.locator(".sky-panel").count()==0
        page.get_by_role("tab",name="Similarity",exact=True).click()
        page.get_by_role("heading",name="Score decomposition").wait_for()
        page.get_by_role("button",name=second["name"],exact=True).click()
        page.get_by_text(second["name"]+" · weighted contributions",exact=True).wait_for()
        page.get_by_role("slider",name="Planet radius").fill("90")
        page.get_by_role("button",name="Reset weights").click()
        with page.expect_download() as download:page.get_by_role("button",name="CSV",exact=True).click()
        assert download.value.suggested_filename=="atlas-ranked-candidates.csv"
        page.get_by_role("tab",name="Statistics",exact=True).click()
        page.get_by_role("heading",name="Discovery timeline").wait_for()
        page.get_by_role("heading",name="Stellar flux consistency").wait_for()
        page.get_by_role("tab",name="Data pipeline",exact=True).click()
        page.get_by_role("heading",name="Ingestion history").wait_for()
        page.get_by_role("link",name="Top candidates",exact=True).click()
        page.get_by_role("heading",name=first["name"],exact=True).wait_for()
        assert page.locator(".runner-up").count()==2
        assert page.locator(".candidate-portrait").count()==1
        page.goto(root+"/explorer/")
        page.get_by_text(f"{rows:,} of {rows:,} records").wait_for()
        before=page.locator(".planet-name").count()
        page.locator(".catalog-viewport").evaluate("(e)=>{e.scrollTop=e.scrollHeight}")
        page.wait_for_function("(n)=>document.querySelectorAll('.planet-name').length>n",arg=before)
        page.get_by_role("textbox",name="Search planets or host stars").fill(second["name"])
        page.locator(".planet-name").filter(has_text=second["name"]).first.click()
        page.get_by_role("heading",name=second["name"],exact=True).wait_for()
        page.get_by_role("link",name="Open in observatory").click()
        page.get_by_role("heading",name=second["name"],exact=True).wait_for()
        # Separate context forces failed API access and a full bundled reload.
        offline=browser.new_page(viewport={"width":1440,"height":900},reduced_motion="reduce")
        offline.on("pageerror",lambda e:errors.append(str(e)))
        offline.route("http://127.0.0.1:8766/v1/bundle",lambda route:route.abort())
        offline.goto(root+"/analysis/")
        offline.get_by_text("NASA data · "+bundle["fetched_at"][:10],exact=True).wait_for()
        offline.get_by_role("heading",name=first["name"],exact=True).wait_for()
        assert str(round(first["score"],1)) in offline.locator(".profile-score strong").inner_text()
        offline.goto(root+"/explorer/")
        offline.get_by_text(f"{rows:,} of {rows:,} records").wait_for()
        offline.set_viewport_size({"width":390,"height":844})
        offline.goto(root+"/")
        offline.get_by_role("heading",name="Beyond Earth, could life exist?").wait_for()
        offline.get_by_text(first["name"],exact=True).wait_for()
        assert offline.locator("body").evaluate("(e)=>e.scrollWidth")<=390
        assert offline.locator(".hero-bottom").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==2
        offline.get_by_role("button",name="Open navigation").click()
        offline.get_by_role("link",name="Observatory",exact=True).click()
        offline.get_by_role("heading",name=first["name"],exact=True).wait_for()
        assert offline.locator("body").evaluate("(e)=>e.scrollWidth")<=390
        offline.goto(root+"/candidates/")
        offline.get_by_role("heading",name=first["name"],exact=True).wait_for()
        assert offline.locator("body").evaluate("(e)=>e.scrollWidth")<=390
        # Decorative motion must not change measured coordinates or block selection.
        motion=browser.new_page(viewport={"width":1440,"height":900},reduced_motion="no-preference")
        motion.on("pageerror",lambda e:errors.append(str(e)))
        motion.goto(root+"/")
        motion.get_by_role("heading",name="Beyond Earth, could life exist?").wait_for()
        assert motion.locator(".hero-scene").evaluate("(e)=>getComputedStyle(e).animationName")=="hero-drift"
        assert motion.locator(".comet").evaluate("(e)=>getComputedStyle(e).animationName")=="hero-comet"
        assert motion.locator(".hero-caption").count()==0
        motion.goto(root+"/analysis/")
        motion.get_by_role("heading",name=first["name"],exact=True).wait_for()
        halo=motion.locator(".selection-halo")
        halo.wait_for(state="visible")
        assert motion.locator(".twinkle-star").first.evaluate("(e)=>getComputedStyle(e).animationName")=="starlight"
        assert motion.locator(".meteor").first.evaluate("(e)=>getComputedStyle(e).animationName")=="meteor-flight"
        assert motion.locator("body").evaluate("(e)=>getComputedStyle(e,'::after').animationName")=="orbit-drift"
        position=halo.evaluate("(e)=>[e.style.left,e.style.top]")
        motion.wait_for_timeout(450)
        assert halo.evaluate("(e)=>[e.style.left,e.style.top]")==position
        motion.locator(".rank-row").nth(1).click()
        motion.get_by_role("heading",name=second["name"],exact=True).wait_for()
        assert halo.evaluate("(e)=>[e.style.left,e.style.top]")!=position
        motion.get_by_role("button",name="Earth comparison",exact=True).click()
        motion.get_by_text("LOG / LOG").wait_for()
        halo.wait_for(state="visible")
        motion.get_by_role("tab",name="Statistics",exact=True).click()
        assert motion.locator(".year-column i").first.evaluate("(e)=>getComputedStyle(e).animationName")=="reveal-column"
        motion.set_viewport_size({"width":390,"height":844})
        motion.goto(root+"/candidates/")
        motion.get_by_role("heading",name=first["name"],exact=True).wait_for()
        assert motion.locator(".candidate-scene").evaluate("(e)=>getComputedStyle(e).animationName")=="scene-drift"
        assert motion.locator("body").evaluate("(e)=>e.scrollWidth")<=390
        motion.emulate_media(reduced_motion="reduce")
        assert motion.locator(".candidate-scene").evaluate("(e)=>getComputedStyle(e).animationName")=="none"
        assert motion.locator(".meteor").first.evaluate("(e)=>getComputedStyle(e).display")=="none"
        assert not errors,errors
        browser.close()
        print("PASS: desktop navigation, charts, weight control, exports, profiles, mobile, animations, reduced motion, API and full snapshot fallback.")

if __name__=="__main__":run()
