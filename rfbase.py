#!/usr/bin/env python3
"""RF Base: a web front end for rtl_433 + URH. Standard library only."""
import argparse, json, re, shutil, struct, subprocess, sys, threading, time
from collections import deque
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote

HOME = Path.home() / "rfbase"
CAPS = HOME / "captures"
CAPS.mkdir(parents=True, exist_ok=True)
LOG = HOME / "log.jsonl"
TAGS = HOME / "tags.json"
tags = json.loads(TAGS.read_text()) if TAGS.exists() else {}
BANDS = {"315": ["315M"], "433": ["433.92M"], "915": ["915M"], "hop": ["315M", "433.92M"]}
PORT = 8433

lock = threading.Lock()
proc = None
devices, messages = {}, deque(maxlen=15)
current_savemode = "off"

def link_capture(key, when):
    """rtl_433 doesn't say which file holds a decode, so match them by time."""
    near = [(abs(f.stat().st_mtime - when), f.name) for f in CAPS.glob("*.cu8")]
    if near and min(near)[0] < 1.5:
        with lock:
            devices[key]["file"] = names_file = min(near)[1]
            tags[names_file] = key.strip()
            TAGS.write_text(json.dumps(tags))

def readings(key):
    """All logged decodes for one device, as JSON lines."""
    out = []
    if LOG.exists():
        for line in LOG.read_text().splitlines():
            try:
                d = json.loads(line)
                if f"{d['model']} {d.get('id', '')} {d.get('channel', '')}" == key:
                    out.append(line + "\n")
            except (ValueError, KeyError, TypeError):
                pass
    return "".join(out)

def name_to_freq_rate(name):
    freq = rate = None
    m = re.search(r"(\d+(?:\.\d+)?)M", name)
    if m:
        freq = int(float(m.group(1)) * 1_000_000)
    m = re.search(r"(\d+)k", name)
    if m:
        rate = int(m.group(1)) * 1000
    return freq, rate

def cu8_to_sub(path):
    """Convert an OOK/ASK .cu8 capture to Flipper .sub RAW text. Raises ValueError
    if it can't find a frequency/rate or there isn't a clean enough on/off pattern
    (this won't work for FSK signals, such as most TPMS sensors)."""
    freq, rate = name_to_freq_rate(path.name)
    if not freq or not rate:
        raise ValueError("couldn't tell the frequency/sample rate from the filename")
    data = path.read_bytes()
    if len(data) % 2:
        data = data[:-1]
    mags = [((data[i] - 127.5) ** 2 + (data[i + 1] - 127.5) ** 2) for i in range(0, len(data), 2)]
    if not mags:
        raise ValueError("empty capture")
    lo, hi = min(mags), max(mags)
    if hi <= lo:
        raise ValueError("no variation in the signal")
    thresh = lo + (hi - lo) * 0.15
    period_us = 1_000_000 / rate
    state, run, pulses = mags[0] > thresh, 0, []
    for m in mags:
        on = m > thresh
        if on == state:
            run += 1
        else:
            pulses.append(round(run * period_us * (1 if state else -1)))
            state, run = on, 1
    pulses.append(round(run * period_us * (1 if state else -1)))
    if pulses and pulses[0] < 0:
        pulses = pulses[1:]
    if pulses and pulses[-1] < 0:
        pulses = pulses[:-1]
    if len(pulses) < 4:
        raise ValueError("almost no on/off transitions -- likely FSK, noise, or silence")
    lines = ["Filetype: Flipper SubGhz RAW File", "Version: 1", f"Frequency: {freq}",
             "Preset: FuriHalSubGhzPresetOok650Async", "Protocol: RAW"]
    for i in range(0, len(pulses), 512):
        lines.append("RAW_Data: " + " ".join(str(x) for x in pulses[i:i + 512]) + " ")
    return "\n".join(lines) + "\n"

def read_data(p):
    for line in p.stdout:
        try:
            d = json.loads(line)
            key = f"{d['model']} {d.get('id', '')} {d.get('channel', '')}"
        except (ValueError, KeyError, TypeError):
            continue
        with lock:
            n = devices.get(key, {}).get("count", 0) + 1
            old = devices.get(key, {}).get("file")
            now = time.time()
            devices[key] = {"count": n, "seen": now, "data": d, "file": old}
            threading.Timer(2, link_capture, (key, now)).start()
            with LOG.open("a") as f:
                f.write(line)

def read_errors(p):
    for line in p.stderr:
        messages.append(line.rstrip())

def stop():
    global proc
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
    proc = None

def start(band, savemode):
    global proc, current_savemode
    stop()
    current_savemode = savemode
    cmd = ["rtl_433", "-F", "json", "-M", "level", "-M", "time:iso"]
    for f in BANDS[band]:
        cmd += ["-f", f]
    if band == "hop":
        cmd += ["-H", "30"]
    if savemode == "all":
        cmd += ["-S", "all"]  # every signal, decoded or not -- fills disk fastest
    elif savemode == "known":
        cmd += ["-S", "known"]  # only signals tied to a successful decode
    messages.clear()
    proc = subprocess.Popen(cmd, cwd=CAPS, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, errors="replace")
    for target in (read_data, read_errors):
        threading.Thread(target=target, args=(proc,), daemon=True).start()

# URH has no "open this file" argument, so load it after the window is created.
URH_LOADER = """
import sys
from urh.controller.MainController import MainController
from urh import main
try:
    from PyQt6.QtCore import QTimer
except ImportError:
    from PyQt5.QtCore import QTimer
path = sys.argv.pop(1)
init = MainController.__init__
def patched(self, *a, **k):
    init(self, *a, **k)
    QTimer.singleShot(500, lambda: self.add_files([path]))
MainController.__init__ = patched
main.main()
"""

def open_urh(path):
    python = sys.executable
    exe = shutil.which("urh")
    if exe:
        with open(exe, "rb") as f:
            first = f.readline().decode(errors="ignore")
        if first.startswith("#!") and "python" in first:
            python = first[2:].split()[0]
    with open(HOME / "urh.log", "w") as log:
        p = subprocess.Popen([python, "-c", URH_LOADER, str(path)], stdout=log, stderr=log)
    time.sleep(2)
    if p.poll() is not None:
        raise RuntimeError("URH did not start. See ~/rfbase/urh.log")

PAGE = """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>RF Base</title>
<style>
:root{color-scheme:light dark;--bg:#e8edf0;--card:#fff;--ink:#14283d;--dim:#5b6d7e;--dial:#e59a16}
@media(prefers-color-scheme:dark){:root{--bg:#101c29;--card:#192a3c;--ink:#e6eef4;--dim:#95a9ba}}
body{margin:0 auto;max-width:900px;padding:16px;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button,a.b{font:inherit;padding:8px 14px;border:1px solid var(--dim);border-radius:4px;background:var(--card);color:var(--ink);cursor:pointer;text-decoration:none}
button.on{background:var(--dial);border-color:var(--dial);color:#14283d;font-weight:700}
.row{background:var(--card);padding:10px 12px;margin:6px 0;border-left:4px solid var(--dial);overflow-wrap:anywhere}
small{color:var(--dim)}
</style>
<h1>RF Base</h1>
<div class="bar" id="bands"></div>
<p class="bar">Capture mode:
<select id="savemode">
<option value="off">Don't save files (just watch)</option>
<option value="known" selected>Save named signals only</option>
<option value="all">Save everything, incl. unidentified</option>
</select>
<button id="stop">Stop listening</button><a class="b" href="/log">Download log</a></p>
<p id="status"></p><pre id="err" style="white-space:pre-wrap"></pre>
<h2>Devices heard</h2><div id="devs"></div>
<h2>Captured signals</h2><div id="caps"></div>
<script>
const $=i=>document.getElementById(i);
const el=(tag,text,cls)=>{const e=document.createElement(tag);e.textContent=text||'';if(cls)e.className=cls;return e};
const post=async(url,body)=>{const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
 if(!r.ok)alert(await r.text());tick()};
let band='433';
$('savemode').onchange=()=>{if(s_running)post('/start',{band,savemode:$('savemode').value})};
let s_running=false;
function dl(file,name,text){const a=el('a',text,'b');a.href='/capture/'+encodeURIComponent(file);
 a.download=(name?name.trim().replace(/[^\\w-]+/g,'_')+'_':'')+file;a.style.marginLeft='8px';return a}
function dlsub(file,name){if(!file)return null;const a=el('a','Download .sub','b');
 a.href='/sub/'+encodeURIComponent(file);a.download=(name?name.trim().replace(/[^\\w-]+/g,'_')+'_':'')+file.replace(/\\.cu8$/,'.sub');
 a.style.marginLeft='8px';a.onclick=async e=>{e.preventDefault();const r=await fetch(a.href);
 if(!r.ok){alert(await r.text());return}const blob=await r.blob();const u=URL.createObjectURL(blob);
 const t=document.createElement('a');t.href=u;t.download=a.download;t.click();URL.revokeObjectURL(u)};return a}
for(const [k,n] of [['315','315 MHz'],['433','433.92 MHz'],['915','915 MHz'],['hop','Hop 315 + 433']]){
 const b=el('button',n);b.dataset.k=k;b.onclick=()=>{band=k;post('/start',{band,savemode:$('savemode').value})};$('bands').append(b)}
$('stop').onclick=()=>post('/stop');
async function tick(){
 let s;try{s=await(await fetch('/state')).json()}catch{$('status').textContent='Can’t reach RF Base. Is it still running?';return}
 s_running=s.running;
 for(const b of $('bands').children)b.className=s.running&&b.dataset.k===band?'on':'';
 if(s.running&&document.activeElement!==$('savemode'))$('savemode').value=s.savemode;
 $('status').textContent=s.running?'Listening':'Stopped. Pick a band to start listening.';
 $('err').textContent=s.running?'':s.messages.join('\\n');
 $('devs').replaceChildren(...s.devices.map(([name,d])=>{const r=el('div','','row');
  const info=Object.entries(d.data).filter(([k])=>!['time','model','id','channel','mic'].includes(k)).map(([k,v])=>k+': '+v).join(', ');
  const data=el('a','Download data','b');data.href='/data/'+encodeURIComponent(name);
  data.download=name.trim().replace(/[^\\w-]+/g,'_')+'.json.txt';data.style.marginLeft='8px';
  const sub=dlsub(d.file,name);
  r.append(el('b',name),data,...(sub?[sub]:[]),...(d.file&&s.tags[d.file]===name.trim()?[dl(d.file,name,'Download signal')]:[]),el('small','  heard '+d.count+'×, last at '+new Date(d.seen*1000).toLocaleTimeString()),el('div',info));return r}));
 if(!s.devices.length)$('devs').append(el('small','Nothing decoded yet.'));
 $('caps').replaceChildren(...s.captures.map(n=>{const r=el('div','','row bar'),o=el('button','Open in URH'),a=dl(n,s.tags[n],'Download');const sub2=dlsub(n,s.tags[n]);
  o.onclick=()=>post('/urh',{name:n});r.append(el('span',(s.tags[n]||'Unidentified')+': '+n),o,a,...(sub2?[sub2]:[]));return r}));
 if(!s.captures.length)$('caps').append(el('small','No captures yet.'));
}
tick();setInterval(tick,2000);
</script>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind="text/plain", code=200):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def capture(self, name):
        p = CAPS / Path(name).name
        return p if p.suffix == ".cu8" and p.is_file() else None

    def do_GET(self):
        if self.path == "/":
            self.send(PAGE, "text/html")
        elif self.path == "/state":
            with lock:
                devs = sorted(devices.items(), key=lambda x: -x[1]["seen"])[:100]
            caps = sorted(CAPS.glob("*.cu8"), key=lambda p: -p.stat().st_mtime)[:30]
            self.send(json.dumps({"running": bool(proc and proc.poll() is None),
                "devices": devs, "captures": [p.name for p in caps],
                "messages": list(messages), "tags": tags, "savemode": current_savemode}), "application/json")
        elif self.path == "/log":
            self.send(LOG.read_bytes() if LOG.exists() else b"", "application/x-ndjson")
        elif self.path.startswith("/data/"):
            self.send(readings(unquote(self.path[6:])), "application/x-ndjson")
        elif self.path.startswith("/sub/") and (p := self.capture(unquote(self.path[5:]))):
            try:
                self.send(cu8_to_sub(p), "text/plain")
            except ValueError as e:
                self.send(f"Can't make a .sub from this capture: {e}", code=422)
        elif self.path.startswith("/capture/") and (p := self.capture(unquote(self.path[9:]))):
            self.send(p.read_bytes(), "application/octet-stream")
        else:
            self.send("Not found", code=404)

    def do_POST(self):
        # Requiring JSON blocks other websites from silently posting here.
        if self.headers.get("Content-Type") != "application/json":
            return self.send("Bad request", code=400)
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/start":
                start(body["band"], body.get("savemode", "known"))
            elif self.path == "/stop":
                stop()
            elif self.path == "/urh" and (p := self.capture(body["name"])):
                open_urh(p)
            else:
                return self.send("Not found", code=404)
            self.send("ok")
        except Exception as e:
            self.send(str(e), code=500)

if __name__ == "__main__":
    host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
    print(f"RF Base on http://{'<pi-address>' if '--lan' in sys.argv else host}:{PORT}")
    try:
        ThreadingHTTPServer((host, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop()
