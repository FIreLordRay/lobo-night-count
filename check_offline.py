"""Opens the app from a local server, shuts the server off, and opens it again. Run: python check_offline.py (needs: pip install websockets)"""
import asyncio, functools, http.server, json, pathlib, shutil, subprocess, sys, tempfile, threading, time, urllib.request
import websockets
from check_night_count import CHROME

HERE = pathlib.Path(__file__).parent

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve(folder, port=0):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=folder))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

async def main(tmp):
    site = tmp / "site"
    shutil.copytree(HERE, site, ignore=shutil.ignore_patterns("*.py", "__pycache__"))
    server = serve(site); port = server.server_port; url = f"http://127.0.0.1:{port}/"
    chrome = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--remote-debugging-port=0", f"--user-data-dir={tmp / 'profile'}", "about:blank"], stderr=subprocess.DEVNULL)
    try:
        f = tmp / "profile" / "DevToolsActivePort"
        for _ in range(100):
            if f.exists() and f.read_text().strip(): break
            time.sleep(.1)
        dev = f.read_text().split()[0]
        page = next(t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{dev}/json")) if t["type"] == "page")
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=None) as ws:
            n = 0
            async def call(method, **params):
                nonlocal n; n += 1
                await ws.send(json.dumps({"id": n, "method": method, "params": params}))
                while True:
                    m = json.loads(await asyncio.wait_for(ws.recv(), 15))
                    if m.get("id") == n: return m.get("result", m)
            async def js(code):
                r = await call("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
                return r["result"].get("value", r)
            async def open_page():
                await call("Page.navigate", url=url); await asyncio.sleep(1.5)
            def check(ok, what):
                print("PASS" if ok else "FAIL", what); check.bad |= not ok
            check.bad = False
            await open_page()
            await js("navigator.serviceWorker.ready.then(() => 1)")
            await js("{const b=document.querySelector('#c8'); b.value='2'; b.dispatchEvent(new Event('input',{bubbles:true})); 1}")
            server.shutdown(); server.server_close()
            check(await js("fetch('nope.txt').then(() => 'up', () => 'down')") == "down", "server is really off")
            await open_page()
            check(await js("document.querySelector('#status')?.textContent") == "9 of 19 counted", "opens with no signal and the count is still there")
            check(await js("document.querySelector('header img')?.naturalWidth > 0"), "logo shows with no signal")
            check(await js("document.fonts.load('900 20px Archivo').then(f => f.length > 0 && f[0].status === 'loaded')"), "lettering shows with no signal")
            index = site / "index.html"
            index.write_text(index.read_text(encoding="utf-8").replace("<h1>Night count</h1>", "<h1>Newer</h1>"), encoding="utf-8")
            server = serve(site, port)
            await open_page(); await open_page()
            check(await js("document.querySelector('h1').textContent") == "Newer", "an update shows up by the second open")
            check(await js("document.querySelector('#status').textContent") == "9 of 19 counted", "and the update keeps the count")
            r = await call("Page.getInstallabilityErrors")
            check(not r.get("installabilityErrors"), f"can be installed {r.get('installabilityErrors') or ''}")
            return check.bad
    finally:
        chrome.terminate(); chrome.wait(10); server.shutdown(); server.server_close()

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        sys.exit(asyncio.run(main(pathlib.Path(t))))
