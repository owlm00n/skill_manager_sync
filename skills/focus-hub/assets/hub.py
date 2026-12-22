#!/usr/bin/env python
"""
Focus Hub — 全 config 驱动的「常用文档/目录/服务」聚合看板。

零业务硬编码：库根、主题分组、目录/URL/SSH 卡片、端口、手册路径全部由
--config 传入的 JSON 决定。文档区扫描 <library_root>（junction 库），
每个子目录 = 一个主题，主题下每个子目录/链接 = 一条文档。

Usage:
  python hub.py start --config <path.json> [--port N] [--no-browser]
  python hub.py stop  --config <path.json>
  python hub.py status --config <path.json>
  python hub.py help
"""

import os
import sys
import json
import time
import signal
import socket
import subprocess
import webbrowser
import urllib.parse
import http.server
from pathlib import Path
from threading import Thread

# ── Force UTF-8 on Windows ──────────────────────────────────────────
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HOME = Path(os.environ.get("USERPROFILE", os.path.expanduser("~")))
STATE_DIR = HOME / ".claude" / "focus-hub"
STATE_DIR.mkdir(parents=True, exist_ok=True)

TEXT_EXTS = {".md", ".markdown", ".txt", ".json", ".yaml", ".yml", ".py", ".sh", ".csv", ".log"}

CONFIG = None  # module-level config, set by cmd_start


# ── Config ───────────────────────────────────────────────────────────

def load_config(path):
    p = Path(path)
    if not p.exists():
        print(f"[ERR] config not found: {path}")
        sys.exit(1)
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg.setdefault("title", "Focus Hub")
    cfg.setdefault("port", 8778)
    cfg.setdefault("library_root", "")
    cfg.setdefault("theme_order", [])
    cfg.setdefault("featured", [])
    cfg.setdefault("cards", {"dirs": [], "urls": [], "ssh": []})
    cfg.setdefault("manual_relpath", "")
    cfg["_config_path"] = str(p.resolve())
    return cfg


# ── Port helpers ─────────────────────────────────────────────────────

def is_port_open(port):
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=0.3)
        s.close()
        return True
    except (OSError, ConnectionRefusedError, TimeoutError):
        return False


def get_pid_by_port(port):
    try:
        if sys.platform == "win32":
            r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, timeout=5)
            for line in r.stdout.splitlines():
                if f":{port}" in line and "LISTENING" in line:
                    return int(line.strip().split()[-1])
        else:
            r = subprocess.run(["lsof", "-ti", f":{port}"], capture_output=True, text=True, timeout=5)
            if r.stdout.strip():
                return int(r.stdout.strip().split()[0])
    except Exception:
        pass
    return None


def _kill_pid(pid):
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=10)
        else:
            os.kill(pid, signal.SIGTERM)
        return True
    except Exception:
        return False


def pid_file(port):
    return STATE_DIR / f"focus-hub-{port}.pid"


# ── Library scan ─────────────────────────────────────────────────────

def scan_library(root):
    """Walk <root>: each subdir = theme; each sub-entry = doc; files inside = items."""
    rootp = Path(root)
    themes = []
    if not rootp.exists():
        return themes

    names = sorted([d for d in rootp.iterdir() if d.is_dir()], key=lambda x: x.name)
    for theme_dir in names:
        docs = []
        for entry in sorted(theme_dir.iterdir(), key=lambda x: x.name):
            if not entry.is_dir():
                continue
            files = []
            for f in sorted(entry.iterdir(), key=lambda x: x.name):
                if f.is_file():
                    files.append({
                        "name": f.name,
                        "ext": f.suffix.lower(),
                        "relpath": f.relative_to(rootp).as_posix(),
                    })
            docs.append({
                "name": entry.name,
                "relpath": entry.relative_to(rootp).as_posix(),
                "files": files,
            })
        themes.append({"name": theme_dir.name, "docs": docs})

    order = CONFIG.get("theme_order", []) if CONFIG else []
    if order:
        def rank(t):
            return order.index(t["name"]) if t["name"] in order else len(order)
        themes.sort(key=rank)
    return themes


# ── Open helpers ─────────────────────────────────────────────────────

def open_path(target):
    """Open a local path (dir → explorer, file → default app) or URL in browser."""
    try:
        if sys.platform == "win32":
            os.startfile(str(target))  # noqa
        else:
            if str(target).startswith("http"):
                webbrowser.open(str(target))
            else:
                subprocess.Popen(["xdg-open", str(target)])
        return True
    except Exception as e:
        print(f"[ERR] open failed: {e}")
        return False


# ── HTML Dashboard ───────────────────────────────────────────────────

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Focus Hub</title>
<style>
:root{
  --bg:#0f1420; --panel:#1a2130; --panel2:#1f2838; --border:#2a3346;
  --text:#e6ebf4; --muted:#8b96ab; --accent:#5b8cff; --accent2:#a06bff;
  --green:#3fb950; --code-bg:#0c1119;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:"Segoe UI","Microsoft YaHei",-apple-system,sans-serif;min-height:100vh}
::-webkit-scrollbar{width:9px;height:9px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:#2c3950;border-radius:5px}
::-webkit-scrollbar-thumb:hover{background:#3a4a66}

/* top bar */
.topbar{position:sticky;top:0;z-index:50;display:flex;align-items:center;justify-content:space-between;
  padding:0 24px;height:56px;background:rgba(15,20,32,.9);backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}
.topbar .title{font-size:18px;font-weight:700;display:flex;align-items:center;gap:10px}
.topbar .title .grad{background:linear-gradient(90deg,#5b8cff,#a06bff);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.badge{font-size:11px;font-weight:600;padding:3px 10px;border-radius:20px;background:rgba(63,185,80,.15);color:var(--green);border:1px solid rgba(63,185,80,.35)}
.badge .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);margin-right:5px;animation:ping 1.8s infinite}
@keyframes ping{0%{box-shadow:0 0 0 0 rgba(63,185,80,.5)}70%{box-shadow:0 0 0 6px rgba(63,185,80,0)}100%{box-shadow:0 0 0 0 rgba(63,185,80,0)}}

main{max-width:1080px;margin:0 auto;padding:28px 24px 60px}
section{margin-bottom:34px}
.sec-title{font-size:15px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-bottom:14px;display:flex;align-items:center;gap:8px}
.sec-title::after{content:'';flex:1;height:1px;background:var(--border)}

/* cards */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
.card{background:var(--panel);border:1px solid var(--border);border-radius:14px;padding:18px;cursor:pointer;transition:all .18s ease;position:relative;overflow:hidden}
.card:hover{transform:translateY(-3px);border-color:var(--accent);box-shadow:0 12px 28px -12px rgba(91,140,255,.35)}
.card .icon{font-size:26px;margin-bottom:10px}
.card .name{font-size:15px;font-weight:700;margin-bottom:6px}
.card .desc{font-size:12.5px;color:var(--muted);line-height:1.55}
.card .tag{position:absolute;top:12px;right:12px;font-size:10px;color:var(--muted)}
.card.file .icon{font-size:22px}
.card.file{cursor:pointer}

/* library */
.theme{border:1px solid var(--border);border-radius:14px;margin-bottom:12px;overflow:hidden;background:var(--panel)}
.theme-head{display:flex;align-items:center;gap:10px;padding:14px 18px;cursor:pointer;user-select:none;font-weight:700;font-size:14.5px}
.theme-head:hover{background:var(--panel2)}
.theme-head .count{font-size:11px;color:var(--muted);font-weight:500;background:var(--panel2);padding:2px 9px;border-radius:12px}
.theme-head .arrow{margin-left:auto;transition:transform .2s;color:var(--muted)}
.theme.open .theme-head .arrow{transform:rotate(90deg)}
.theme-body{display:none;padding:0 18px 6px}
.theme.open .theme-body{display:block}
.doc-row{display:flex;align-items:center;gap:8px;padding:9px 10px;border-radius:9px;font-size:13.5px;cursor:default}
.doc-row:hover{background:var(--panel2)}
.doc-row .docname{font-weight:600}
.doc-files{display:flex;flex-wrap:wrap;gap:6px;margin-left:auto}
.doc-file{font-size:12px;color:#9fc1ff;background:rgba(91,140,255,.1);border:1px solid rgba(91,140,255,.25);
  padding:3px 10px;border-radius:8px;cursor:pointer;white-space:nowrap}
.doc-file:hover{background:rgba(91,140,255,.22)}
.doc-file.html{color:#e2a6ff;background:rgba(160,107,255,.12);border-color:rgba(160,107,255,.3)}
.doc-file.html:hover{background:rgba(160,107,255,.24)}
.empty{color:var(--muted);font-size:13px;padding:14px;text-align:center}

/* ssh card copy */
.copy-btn{margin-top:12px;display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;color:var(--text);
  background:var(--panel2);border:1px solid var(--border);border-radius:8px;padding:6px 12px;cursor:pointer;transition:all .15s}
.copy-btn:hover{border-color:var(--accent);color:var(--accent)}
.copy-btn.copied{border-color:var(--green);color:var(--green)}

/* viewer overlay */
#viewer{position:fixed;inset:0;background:rgba(8,11,18,.96);z-index:100;display:none;flex-direction:column}
#viewer.show{display:flex}
#viewer-top{display:flex;align-items:center;gap:12px;padding:0 20px;height:52px;border-bottom:1px solid var(--border);flex-shrink:0}
#backBtn{background:var(--panel2);border:1px solid var(--border);color:var(--text);border-radius:8px;padding:6px 14px;cursor:pointer;font-size:13px}
#backBtn:hover{border-color:var(--accent);color:var(--accent)}
#viewer-title{font-size:14px;font-weight:600;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#viewer-body{flex:1;overflow:auto;padding:26px 34px 60px;max-width:900px;margin:0 auto;width:100%}
#viewer-body h1{font-size:26px;margin:22px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--border)}
#viewer-body h2{font-size:21px;margin:20px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--border)}
#viewer-body h3{font-size:17px;margin:18px 0 10px}
#viewer-body h4{font-size:15px;margin:14px 0 8px}
#viewer-body p{line-height:1.75;margin:10px 0;font-size:14.5px}
#viewer-body ul,#viewer-body ol{margin:10px 0 10px 24px;line-height:1.7;font-size:14.5px}
#viewer-body li{margin:3px 0}
#viewer-body code{background:var(--code-bg);border:1px solid var(--border);border-radius:5px;padding:1px 6px;font-size:13px;font-family:Consolas,Monaco,monospace;color:#e2a6ff}
#viewer-body pre{background:var(--code-bg);border:1px solid var(--border);border-radius:10px;padding:16px;overflow:auto;margin:14px 0;line-height:1.6}
#viewer-body pre code{background:none;border:none;padding:0;color:#c9d5ea;font-size:13px}
#viewer-body blockquote{border-left:3px solid var(--accent);padding:6px 16px;margin:12px 0;background:var(--panel);border-radius:0 8px 8px 0;color:var(--muted)}
#viewer-body a{color:var(--accent);text-decoration:none}
#viewer-body a:hover{text-decoration:underline}
#viewer-body hr{border:none;border-top:1px solid var(--border);margin:20px 0}
#viewer-body table{border-collapse:collapse;margin:14px 0;width:100%;font-size:13.5px}
#viewer-body th,#viewer-body td{border:1px solid var(--border);padding:8px 12px;text-align:left}
#viewer-body th{background:var(--panel2);font-weight:700}
#viewer-body tr:nth-child(even) td{background:rgba(255,255,255,.02)}
#viewer-body img{max-width:100%;border-radius:8px}

/* toast */
#toast{position:fixed;bottom:26px;left:50%;transform:translateX(-50%) translateY(80px);background:var(--panel2);
  border:1px solid var(--border);color:var(--text);padding:10px 20px;border-radius:10px;font-size:13px;
  transition:transform .25s ease;z-index:200;opacity:0}
#toast.show{transform:translateX(-50%) translateY(0);opacity:1}
</style>
</head>
<body>
<div class="topbar">
  <div class="title"><span class="grad" id="hubTitle">Focus Hub</span></div>
  <div class="badge"><span class="dot"></span><span id="portBadge">:8778</span> 在线</div>
</div>
<main>
  <section id="featuredSec" style="display:none">
    <div class="sec-title">⭐ 常用速览</div>
    <div class="grid" id="featuredGrid"></div>
  </section>
  <section id="quickSec" style="display:none">
    <div class="sec-title">🔗 快捷入口</div>
    <div class="grid" id="quickGrid"></div>
  </section>
  <section>
    <div class="sec-title">📚 文档库</div>
    <div id="library"></div>
  </section>
</main>

<div id="viewer">
  <div id="viewer-top">
    <button id="backBtn">← 返回</button>
    <div id="viewer-title"></div>
  </div>
  <div id="viewer-body"></div>
</div>
<div id="toast"></div>

<script>
let CFG = null;
const $ = id => document.getElementById(id);
const esc = s => String(s||'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function toast(msg){
  const t = $('toast'); t.textContent = msg; t.classList.add('show');
  clearTimeout(t._h); t._h = setTimeout(()=>t.classList.remove('show'), 2200);
}

async function api(path, opts){
  const r = await fetch(path, opts||{});
  if(!r.ok) throw new Error('HTTP '+r.status);
  return r.json();
}

// ── markdown renderer (zero-dep) ──
function inline(s){
  s = esc(s);
  s = s.replace(/`([^`]+)`/g, (m,c)=>'<code>'+c+'</code>');
  s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, '<img src="$2" alt="$1">');
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1<em>$2</em>');
  s = s.replace(/~~([^~]+)~~/g, '<del>$1</del>');
  return s;
}
function renderMarkdown(src){
  const lines = src.replace(/\r\n?/g,'\n').split('\n');
  let out = '', i = 0, n = lines.length;
  const isHr = l => /^\s*([-*_])(\s*\1){2,}\s*$/.test(l);
  const isTableSep = l => /^\s*\|?[\s:|-]+\|?\s*$/.test(l) && l.includes('-') && l.includes('|');
  function flushPara(buf){ if(buf.length) out += '<p>'+buf.map(inline).join('<br>')+'</p>'; }
  while(i < n){
    const line = lines[i];
    const t = line.trim();
    if(!t){ i++; continue; }
    // fenced code
    if(t.startsWith('```')){
      const lang = t.slice(3).trim(); i++;
      const buf = [];
      while(i < n && !lines[i].trim().startsWith('```')){ buf.push(lines[i]); i++; }
      i++; // skip closing
      out += '<pre><code>'+esc(buf.join('\n'))+'</code></pre>';
      continue;
    }
    // heading
    const hm = t.match(/^(#{1,6})\s+(.*)$/);
    if(hm){ const lv = hm[1].length; out += `<h${lv}>${inline(hm[2])}</h${lv}>`; i++; continue; }
    // hr
    if(isHr(line)){ out += '<hr>'; i++; continue; }
    // blockquote
    if(t.startsWith('>')){
      const buf = [];
      while(i < n && lines[i].trim().startsWith('>')){ buf.push(lines[i].trim().replace(/^>\s?/,'')); i++; }
      out += '<blockquote>'+buf.map(inline).join('<br>')+'</blockquote>';
      continue;
    }
    // table (line starts with |, next is separator)
    if(t.startsWith('|') && i+1 < n && isTableSep(lines[i+1])){
      const rows = [];
      while(i < n && lines[i].trim().startsWith('|')){ rows.push(lines[i].trim()); i++; }
      const parse = r => r.replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
      const head = parse(rows[0]);
      let html = '<table><thead><tr>'+head.map(c=>'<th>'+inline(c)+'</th>').join('')+'</tr></thead><tbody>';
      for(let r=2; r<rows.length; r++){
        const cells = parse(rows[r]);
        html += '<tr>'+cells.map(c=>'<td>'+inline(c)+'</td>').join('')+'</tr>';
      }
      html += '</tbody></table>';
      out += html;
      continue;
    }
    // list
    const isUl = /^\s*[-*+]\s+/.test(t);
    const isOl = /^\s*\d+[.)]\s+/.test(t);
    if(isUl || isOl){
      const tag = isUl ? 'ul' : 'ol';
      const buf = [];
      while(i < n){
        const tt = lines[i].trim();
        const match = isUl ? /^\s*[-*+]\s+(.*)$/.exec(lines[i]) : /^\s*\d+[.)]\s+(.*)$/.exec(lines[i]);
        if(!match) break;
        buf.push(match[1]); i++;
      }
      out += '<'+tag+'>'+buf.map(x=>'<li>'+inline(x)+'</li>').join('')+'</'+tag+'>';
      continue;
    }
    // paragraph
    const buf = [t];
    i++;
    while(i < n && lines[i].trim() && !/^(#{1,6}\s|```|>|\||\s*[-*+]\s|\s*\d+[.)]\s)/.test(lines[i]) && !isHr(lines[i])){
      buf.push(lines[i].trim()); i++;
    }
    flushPara(buf);
  }
  return out;
}

// ── render featured / quick ──
function renderFeatured(){
  const f = CFG.featured || [];
  if(!f.length){ $('featuredSec').style.display='none'; return; }
  $('featuredSec').style.display='block';
  $('featuredGrid').innerHTML = f.map(doc=>`
    <div class="card file" onclick="openDoc('${doc.relpath}')">
      <div class="icon">📄</div>
      <div class="name">${esc(doc.name)}</div>
      <div class="desc">${esc(doc.desc||'')}</div>
    </div>`).join('');
}

function renderQuick(){
  const c = CFG.cards || {};
  const items = [];
  (c.dirs||[]).forEach((d,i)=>items.push({kind:'dir',id:i,icon:d.icon||'🛠',name:d.name,desc:d.desc||d.path,tag:'目录'}));
  (c.urls||[]).forEach((u,i)=>items.push({kind:'url',id:i,icon:u.icon||'🌐',name:u.name,desc:u.desc||u.url,tag:'服务'}));
  (c.ssh||[]).forEach((s,i)=>items.push({kind:'ssh',id:i,icon:s.icon||'🖥',name:s.name,desc:s.desc||s.command,tag:'SSH'}));
  if(!items.length){ $('quickSec').style.display='none'; return; }
  $('quickSec').style.display='block';
  $('quickGrid').innerHTML = items.map(it=>{
    const sshHtml = it.kind==='ssh'
      ? `<div class="copy-btn" onclick="event.stopPropagation();copySsh(${it.id})" data-id="${it.id}">📋 复制命令</div>`
      : `<span class="tag">${it.tag}</span>`;
    return `<div class="card" onclick="openCard('${it.kind}',${it.id})">
      <div class="icon">${it.icon}</div>
      <div class="name">${esc(it.name)}</div>
      <div class="desc">${esc(it.desc||'')}</div>
      ${sshHtml}
    </div>`;
  }).join('');
}

async function renderLibrary(){
  const data = await api('/api/docs');
  const box = $('library');
  if(!data.themes.length){ box.innerHTML = '<div class="empty">（暂无文档 —— 建 junction 库后自动显示）</div>'; return; }
  box.innerHTML = data.themes.map((t,i)=>`
    <div class="theme ${i===0?'open':''}">
      <div class="theme-head" onclick="this.parentElement.classList.toggle('open')">
        <span>📁 ${esc(t.name)}</span>
        <span class="count">${t.docs.length} 条</span>
        <span class="arrow">▶</span>
      </div>
      <div class="theme-body">
        ${t.docs.map(d=>`
          <div class="doc-row">
            <span class="docname">📄 ${esc(d.name)}</span>
            <div class="doc-files">${d.files.map(f=>`
              <span class="doc-file ${f.ext==='.html'?'html':''}" onclick="openDoc('${f.relpath}')">${esc(f.name)}</span>`).join('')}
            </div>
          </div>`).join('')}
      </div>
    </div>`).join('');
}

// ── actions ──
async function openDoc(relpath){
  const ext = (relpath.split('.').pop()||'').toLowerCase();
  if(ext === 'html' || ext === 'htm'){
    await api('/open?kind=doc&relpath='+encodeURIComponent(relpath));
    return;
  }
  const data = await api('/api/doc?relpath='+encodeURIComponent(relpath));
  $('viewer-title').textContent = relpath;
  $('viewer-body').innerHTML = renderMarkdown(data.content);
  $('viewer').classList.add('show');
}

function openCard(kind, id){
  api('/open?kind='+kind+'&id='+id);
}

async function copySsh(id){
  const cmd = CFG.cards.ssh[id].command;
  try{
    await navigator.clipboard.writeText(cmd);
  }catch(e){
    const ta = document.createElement('textarea'); ta.value = cmd; document.body.appendChild(ta);
    ta.select(); document.execCommand('copy'); ta.remove();
  }
  toast('已复制：'+cmd);
  document.querySelectorAll('.copy-btn[data-id="'+id+'"]').forEach(b=>{ b.textContent='✅ 已复制'; b.classList.add('copied'); });
  setTimeout(()=>document.querySelectorAll('.copy-btn[data-id="'+id+'"]').forEach(b=>{ b.textContent='📋 复制命令'; b.classList.remove('copied'); }), 2000);
}

// ── init ──
$('backBtn').addEventListener('click', ()=>$('viewer').classList.remove('show'));
document.addEventListener('keydown', e=>{ if(e.key==='Escape') $('viewer').classList.remove('show'); });

(async function(){
  CFG = await api('/api/config');
  $('hubTitle').textContent = CFG.title;
  $('portBadge').textContent = ':'+CFG.port;
  document.title = CFG.title + ' · Focus Hub';
  renderFeatured();
  renderQuick();
  await renderLibrary();
})().catch(e=>console.error(e));
</script>
</body>
</html>'''


# ── HTTP Handler ─────────────────────────────────────────────────────

class FocusHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def _html(self, s):
        data = s.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _resolve(self, relpath):
        # Lexical normalization only — do NOT follow junctions/symlinks.
        # _hub_library is a tree of `mklink /J` junctions pointing outside
        # the library root; Path.resolve() would rewrite them to their real
        # targets and fail the confinement check below.
        root = os.path.abspath(CONFIG["library_root"])
        target = os.path.abspath(os.path.join(root, relpath.replace("/", os.sep)))
        # confine to library root (also blocks ../ traversal via abspath collapse)
        if target != root and not target.startswith(root + os.sep):
            return None
        return Path(target)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path.rstrip("/")
        q = urllib.parse.parse_qs(u.query)

        if p in ("", "/"):
            return self._html(HTML)

        if p == "/api/config":
            pub = {
                "title": CONFIG["title"],
                "port": CONFIG["port"],
                "featured": CONFIG.get("featured", []),
                "cards": CONFIG.get("cards", {}),
            }
            return self._json(pub)

        if p == "/api/docs":
            return self._json({"themes": scan_library(CONFIG["library_root"])})

        if p == "/api/health":
            return self._json({"ok": True})

        if p == "/api/doc":
            rel = q.get("relpath", [""])[0]
            target = self._resolve(rel)
            if target is None or not target.exists() or not target.is_file():
                return self._json({"error": "not found"}, 404)
            try:
                content = target.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                return self._json({"error": str(e)}, 500)
            return self._json({"relpath": rel, "ext": target.suffix.lower(), "content": content})

        if p == "/open":
            kind = q.get("kind", [""])[0]
            cards = CONFIG.get("cards", {})
            if kind == "dir":
                idx = int(q.get("id", ["0"])[0])
                lst = cards.get("dirs", [])
                if 0 <= idx < len(lst):
                    open_path(lst[idx]["path"])
                    return self._json({"ok": True})
            elif kind == "url":
                idx = int(q.get("id", ["0"])[0])
                lst = cards.get("urls", [])
                if 0 <= idx < len(lst):
                    open_path(lst[idx]["url"])
                    return self._json({"ok": True})
            elif kind == "doc":
                rel = q.get("relpath", [""])[0]
                target = self._resolve(rel)
                if target and target.exists():
                    # Open the document from its *real* source path (follow the
                    # junction), so the document's own relative links (`../NN_xxx/`)
                    # resolve against its canonical home directory. If we open the
                    # junction path directly, relative links inside the doc resolve
                    # against the junction tree (e.g. `_hub_library/运维部署/../…`),
                    # where sibling reports are not junctioned and the links break.
                    try:
                        real = target.resolve()
                    except Exception:
                        real = target
                    open_path(real)
                    return self._json({"ok": True})
            return self._json({"error": "bad open request"}, 400)

        return self._json({"error": "not found"}, 404)


# ── CLI Commands ─────────────────────────────────────────────────────

def _parse(argv):
    args = {"config": None, "port": None, "no_browser": False}
    i = 0
    n = len(argv)
    while i < n:
        a = argv[i]
        if a.startswith("--config="):
            args["config"] = a.split("=", 1)[1]
        elif a == "--config":
            if i + 1 < n:
                args["config"] = argv[i + 1]
                i += 1
        elif a.startswith("--port="):
            args["port"] = int(a.split("=", 1)[1])
        elif a == "--port":
            if i + 1 < n:
                args["port"] = int(argv[i + 1])
                i += 1
        elif a == "--no-browser":
            args["no_browser"] = True
        i += 1
    return args


def cmd_start(argv):
    global CONFIG
    a = _parse(argv)
    if not a["config"]:
        print("[ERR] --config <path.json> required")
        sys.exit(1)
    CONFIG = load_config(a["config"])
    port = a["port"] or CONFIG["port"]

    if is_port_open(port):
        print(f"Focus Hub already running on http://127.0.0.1:{port}/")
        print(f"  Use 'stop --config <path>' first.")
        return

    print(f"Focus Hub ({CONFIG['title']}) → http://127.0.0.1:{port}/")
    lib = CONFIG.get("library_root", "")
    if lib:
        n = len(scan_library(lib))
        print(f"  library: {lib}  ({n} themes)")

    pid_file(port).write_text(str(os.getpid()))

    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), FocusHandler)
    url = f"http://127.0.0.1:{port}/"
    if not a["no_browser"]:
        Thread(target=lambda: webbrowser.open(url), daemon=True).start()

    def shutdown(signum, frame):
        server.shutdown()
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    print("  Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        pid_file(port).unlink(missing_ok=True)
        print("Focus Hub stopped.")


def cmd_stop(argv):
    a = _parse(argv)
    if not a["config"]:
        print("[ERR] --config <path.json> required")
        sys.exit(1)
    cfg = load_config(a["config"])
    port = a["port"] or cfg["port"]
    pf = pid_file(port)
    if pf.exists():
        try:
            pid = int(pf.read_text().strip())
            _kill_pid(pid)
        except Exception:
            pass
        pf.unlink(missing_ok=True)
    # orphan cleanup by port
    if is_port_open(port):
        pid = get_pid_by_port(port)
        if pid:
            _kill_pid(pid)
    time.sleep(0.3)
    if not is_port_open(port):
        print(f"Focus Hub on :{port} stopped.")
    else:
        print(f"[WARN] port :{port} still in use.")


def cmd_status(argv):
    a = _parse(argv)
    if not a["config"]:
        print("[ERR] --config <path.json> required")
        sys.exit(1)
    cfg = load_config(a["config"])
    port = a["port"] or cfg["port"]
    online = is_port_open(port)
    print()
    print(f"Focus Hub: {cfg['title']}")
    print(f"  port     : {port}  {'✓ online' if online else '✗ offline'}")
    lib = cfg.get("library_root", "")
    if lib:
        print(f"  library  : {lib}")
        print(f"  themes   : {len(scan_library(lib))}")
    print(f"  cards    : dirs={len(cfg['cards'].get('dirs',[]))} urls={len(cfg['cards'].get('urls',[]))} ssh={len(cfg['cards'].get('ssh',[]))}")
    print()


def cmd_help(argv):
    print(__doc__)


COMMANDS = {
    "start": cmd_start,
    "stop": cmd_stop,
    "status": cmd_status,
    "help": cmd_help,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    fn = COMMANDS.get(sys.argv[1])
    if not fn:
        print(f"Unknown command: {sys.argv[1]}")
        print(__doc__)
        sys.exit(1)
    fn(sys.argv[2:])


if __name__ == "__main__":
    main()
