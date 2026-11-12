"""Verificação estática do site gerado: links, ids, imagens, títulos, SEO e JSON-LD."""
import glob, json, os, re, sys
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOID = {"meta", "link", "img", "input", "br", "hr", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
erros, avisos = [], []

class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.stack = []; s.ids = []; s.refs = []; s.imgs = []
        s.h = []; s.title = ""; s.in_title = False; s.meta = {}; s.ld = []; s.in_ld = False; s.buf = ""
        s.inl_style = 0; s.labels_for = set(); s.inputs = []; s.btn_stack = []; s.empty_links = []
        s.cur_a = None; s.cur_btn = None; s.text_in_h = None
    def handle_starttag(s, t, a):
        a = dict(a)
        if t not in VOID: s.stack.append(t)
        if "id" in a: s.ids.append(a["id"])
        if "style" in a: s.inl_style += 1
        if t == "title": s.in_title = True
        if t == "meta" and "name" in a: s.meta[a["name"]] = a.get("content", "")
        if t == "meta" and "property" in a: s.meta[a["property"]] = a.get("content", "")
        if t == "link" and a.get("rel") == "canonical": s.meta["canonical"] = a.get("href")
        if t in ("a",) and "href" in a: s.refs.append(("href", a["href"]))
        if t in ("img", "script") and "src" in a: s.refs.append(("src", a["src"]))
        if t == "link" and "href" in a and a.get("rel") in ("stylesheet", "icon", "apple-touch-icon"): s.refs.append(("href", a["href"]))
        if t == "img":
            s.imgs.append(a)
            for k in ("srcset",):
                if k in a:
                    for part in a[k].split(","):
                        s.refs.append(("src", part.strip().split(" ")[0]))
        if t in ("h1","h2","h3","h4","h5","h6"): s.h.append(int(t[1])); s.text_in_h = t
        if t == "label" and "for" in a: s.labels_for.add(a["for"])
        if t in ("input","select","textarea") and a.get("type") not in ("hidden","submit","button"): s.inputs.append(a)
        if t == "script" and a.get("type") == "application/ld+json": s.in_ld = True; s.buf = ""
        if t == "a" and "href" in a: s.cur_a = {"href": a["href"], "aria": a.get("aria-label"), "text": ""}
        if t == "button": s.cur_btn = {"aria": a.get("aria-label"), "text": ""}
    def handle_endtag(s, t):
        if t in VOID: return
        if not s.stack or s.stack[-1] != t:
            erros.append(f"tag mal fechada: </{t}> (topo da pilha: {s.stack[-1] if s.stack else None})")
            if t in s.stack:
                while s.stack and s.stack.pop() != t: pass
            return
        s.stack.pop()
        if t == "title": s.in_title = False
        if t == "script" and s.in_ld: s.in_ld = False; s.ld.append(s.buf)
        if t == "a" and s.cur_a is not None:
            if not (s.cur_a["text"].strip() or s.cur_a["aria"]): s.empty_links.append(s.cur_a["href"])
            s.cur_a = None
        if t == "button" and s.cur_btn is not None:
            if not (s.cur_btn["text"].strip() or s.cur_btn["aria"]): erros.append("botão sem nome acessível")
            s.cur_btn = None
    def handle_data(s, d):
        if s.in_title: s.title += d
        if s.in_ld: s.buf += d
        if s.cur_a is not None: s.cur_a["text"] += d
        if s.cur_btn is not None: s.cur_btn["text"] += d

all_ids = {}
pages = sorted(glob.glob(ROOT + "/**/*.html", recursive=True))
pages = [p for p in pages if "/tests/" not in p and "/backup" not in p]
titles = {}
for path in pages:
    rel = os.path.relpath(path, ROOT)
    src = open(path, encoding="utf-8").read()
    p = P(); p.feed(src)
    if p.stack: erros.append(f"{rel}: tags não fechadas {p.stack}")
    all_ids[rel] = set(p.ids)
    # ids únicos
    dup = {i for i in p.ids if p.ids.count(i) > 1}
    if dup: erros.append(f"{rel}: ids duplicados {dup}")
    # título/descrição
    if not p.title.strip(): erros.append(f"{rel}: sem <title>")
    if len(p.title) > 70: avisos.append(f"{rel}: title longo ({len(p.title)})")
    if not p.meta.get("description"): erros.append(f"{rel}: sem meta description")
    elif len(p.meta["description"]) > 170: avisos.append(f"{rel}: description longa ({len(p.meta['description'])})")
    if p.title in titles: erros.append(f"{rel}: title repetido de {titles[p.title]}")
    titles[p.title] = rel
    # títulos
    if p.h.count(1) != 1: erros.append(f"{rel}: deveria ter 1 <h1>, tem {p.h.count(1)}")
    for a, b in zip(p.h, p.h[1:]):
        if b - a > 1: avisos.append(f"{rel}: salto de títulos h{a} -> h{b}")
    # imagens
    for im in p.imgs:
        if "alt" not in im: erros.append(f"{rel}: <img> sem alt ({im.get('src','')[:40]})")
        if "width" not in im or "height" not in im: avisos.append(f"{rel}: <img> sem width/height")
    # inputs com rótulo
    for i in p.inputs:
        if i.get("aria-label") or i.get("id") in p.labels_for: continue
        if i.get("type") in ("radio", "checkbox"): continue   # rotulados pelo <label> que os envolve
        erros.append(f"{rel}: campo sem rótulo {i}")
    for h in p.empty_links: erros.append(f"{rel}: link sem texto acessível -> {h}")
    if p.inl_style: avisos.append(f"{rel}: {p.inl_style} atributos style inline")
    # JSON-LD
    for blob in p.ld:
        try: json.loads(blob)
        except Exception as ex: erros.append(f"{rel}: JSON-LD inválido ({ex})")
    # links
    here = os.path.dirname(path)
    for kind, ref in p.refs:
        if not ref or ref.startswith(("mailto:", "tel:", "javascript:", "data:")): erros.append(f"{rel}: referência vazia/inválida {ref!r}") if not ref else None; continue
        u = urlparse(ref)
        if u.scheme in ("http", "https"):
            if u.netloc not in ("wa.me", "fonts.googleapis.com", "fonts.gstatic.com"): avisos.append(f"{rel}: link externo {ref}")
            continue
        if ref == "#": erros.append(f"{rel}: link vazio '#'"); continue
        target = unquote(u.path)
        if target.startswith("/"): tpath = os.path.join(ROOT, target.lstrip("/"))
        elif target == "": tpath = path
        else: tpath = os.path.normpath(os.path.join(here, target))
        if rel == "404.html": pass
        if not os.path.exists(tpath): erros.append(f"{rel}: {kind} quebrado -> {ref}"); continue
        if u.fragment and tpath.endswith(".html"):
            ids = all_ids.get(os.path.relpath(tpath, ROOT))
            if ids is None:
                q = P(); q.feed(open(tpath, encoding="utf-8").read()); ids = set(q.ids)
            if u.fragment not in ids: erros.append(f"{rel}: âncora inexistente {ref}")

# arquivos referenciados em products-data.js existem?
data = open(ROOT + "/assets/js/products-data.js", encoding="utf-8").read()
for m in re.findall(r'"img":"([^"]+)"', data):
    if not os.path.exists(os.path.join(ROOT, m)): erros.append(f"products-data.js: imagem inexistente {m}")

print(f"{len(pages)} páginas verificadas")
print("\nAVISOS:", *(["  - " + a for a in sorted(set(avisos))] or ["  (nenhum)"]), sep="\n")
print("\nERROS:", *(["  - " + a for a in sorted(set(erros))] or ["  (nenhum)"]), sep="\n")
sys.exit(1 if erros else 0)
