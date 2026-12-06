"""Verificação estática do site gerado: links, âncoras, ids, imagens, títulos, SEO, JSON-LD,
separação entre marcas, tema escuro e paleta oficial."""
import glob, json, os, re, sys
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOID = {"meta", "link", "img", "input", "br", "hr", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
NUMEROS = {"5516993367909", "5516993932642"}
erros, avisos = [], []

class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.stack = []; s.ids = []; s.refs = []; s.imgs = []; s.h = []; s.title = ""; s.in_title = False
        s.meta = {}; s.ld = []; s.in_ld = False; s.buf = ""; s.inl_style = 0; s.labels_for = set(); s.inputs = []
        s.cur_a = None; s.cur_btn = None; s.empty_links = []; s.text = []; s.skip = 0; s.targets = 0; s.cards = []
    def handle_starttag(s, t, a):
        a = dict(a)
        if t not in VOID: s.stack.append(t)
        if t in ("script", "style"): s.skip += 1
        if "id" in a: s.ids.append(a["id"])
        if "style" in a: s.inl_style += 1
        if a.get("target") == "_blank": s.targets += 1
        if t == "title": s.in_title = True
        if t == "meta" and "name" in a: s.meta[a["name"]] = a.get("content", "")
        if t == "meta" and "property" in a: s.meta[a["property"]] = a.get("content", "")
        if t == "link" and a.get("rel") == "canonical": s.meta["canonical"] = a.get("href")
        if t == "a" and "href" in a: s.refs.append(("href", a["href"]))
        if t in ("img", "script") and "src" in a: s.refs.append(("src", a["src"]))
        if t == "link" and "href" in a and a.get("rel") in ("stylesheet", "icon", "apple-touch-icon"): s.refs.append(("href", a["href"]))
        if t == "img":
            s.imgs.append(a)
            if "srcset" in a:
                for part in a["srcset"].split(","): s.refs.append(("src", part.strip().split(" ")[0]))
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"): s.h.append(int(t[1]))
        if t == "label" and "for" in a: s.labels_for.add(a["for"])
        if t in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button"): s.inputs.append(a)
        if t == "script" and a.get("type") == "application/ld+json": s.in_ld = True; s.buf = ""
        if t == "a" and "href" in a: s.cur_a = {"href": a["href"], "aria": a.get("aria-label"), "text": ""}
        if t == "button": s.cur_btn = {"aria": a.get("aria-label"), "text": ""}
        if t == "article" and "data-id" in a: s.cards.append(a["data-id"])
    def handle_endtag(s, t):
        if t in VOID: return
        if not s.stack or s.stack[-1] != t:
            erros.append(f"tag mal fechada: </{t}> (topo: {s.stack[-1] if s.stack else None})")
            if t in s.stack:
                while s.stack and s.stack.pop() != t: pass
            return
        s.stack.pop()
        if t in ("script", "style"): s.skip -= 1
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
        if not s.skip: s.text.append(d)

def products(brand):
    return json.load(open(f"{ROOT}/data/{brand}/products.json", encoding="utf-8"))

DROP = {p["id"]: p for p in products("rk-drop") if p.get("ativo")}
COUNTRY = {p["id"]: p for p in products("rk-country") if p.get("ativo")}

all_ids, titles = {}, {}
pages = sorted(p for p in glob.glob(ROOT + "/**/*.html", recursive=True) if "/tests/" not in p and "/node_modules/" not in p)
for path in pages:
    rel = os.path.relpath(path, ROOT)
    src = open(path, encoding="utf-8").read()
    p = P(); p.feed(src)
    if p.stack: erros.append(f"{rel}: tags não fechadas {p.stack}")
    all_ids[rel] = set(p.ids)
    dup = {i for i in p.ids if p.ids.count(i) > 1}
    if dup: erros.append(f"{rel}: ids duplicados {dup}")
    if not p.title.strip(): erros.append(f"{rel}: sem <title>")
    if len(p.title) > 70: avisos.append(f"{rel}: title longo ({len(p.title)})")
    if not p.meta.get("description"): erros.append(f"{rel}: sem meta description")
    elif len(p.meta["description"]) > 170: avisos.append(f"{rel}: description longa")
    if p.title in titles: erros.append(f"{rel}: title repetido de {titles[p.title]}")
    titles[p.title] = rel
    if p.meta.get("color-scheme") != "dark": erros.append(f"{rel}: falta <meta name=color-scheme content=dark>")
    if p.meta.get("theme-color") != "#050914": erros.append(f"{rel}: theme-color diferente de #050914")
    if p.h.count(1) != 1: erros.append(f"{rel}: deveria ter 1 <h1>, tem {p.h.count(1)}")
    for a, b in zip(p.h, p.h[1:]):
        if b - a > 1: avisos.append(f"{rel}: salto de títulos h{a} -> h{b}")
    for im in p.imgs:
        if "alt" not in im: erros.append(f"{rel}: <img> sem alt ({im.get('src','')[:40]})")
        if "width" not in im or "height" not in im: avisos.append(f"{rel}: <img> sem width/height")
    for i in p.inputs:
        if i.get("aria-label") or i.get("id") in p.labels_for: continue
        if i.get("type") in ("radio", "checkbox"): continue
        erros.append(f"{rel}: campo sem rótulo {i}")
    for h in p.empty_links: erros.append(f"{rel}: link sem texto acessível -> {h}")
    if p.inl_style: erros.append(f"{rel}: {p.inl_style} atributos style inline")
    if p.targets: erros.append(f"{rel}: {p.targets} links com target=_blank (use a mesma aba)")
    for blob in p.ld:
        try: json.loads(blob)
        except Exception as ex: erros.append(f"{rel}: JSON-LD inválido ({ex})")

    # ---- separação entre as marcas ----
    text = " ".join(p.text)
    folder = rel.split("/")[0] if "/" in rel else ""
    if folder == "rk-drop":
        for pid, pr in COUNTRY.items():
            if pid in p.cards or f"/rk-country/produtos/{pid}" in src or pr["nome"] in text: erros.append(f"{rel}: mostra produto da RK Country ({pid})")
        if "rk-country/carrinho" in src or "data-rk-country" in src: erros.append(f"{rel}: carrega dados/carrinho da RK Country")
    if folder == "rk-country":
        for pid, pr in DROP.items():
            if pid in p.cards or pr["nome"] in text: erros.append(f"{rel}: mostra produto da RK Drop ({pid})")
        if "rk-drop/carrinho" in src or "data-rk-drop" in src: erros.append(f"{rel}: carrega dados/carrinho da RK Drop")
    if folder in ("rk-accessory", "grupo-vip", "metodo-rk") or rel in ("index.html", "sobre.html"):
        if p.cards: erros.append(f"{rel}: página institucional/conteúdo não deveria listar produtos")
        if "cart-core.js" in src and folder != "": erros.append(f"{rel}: página de conteúdo carrega o carrinho")

    here = os.path.dirname(path)
    for kind, ref in p.refs:
        if not ref: erros.append(f"{rel}: referência vazia"); continue
        if ref.startswith(("mailto:", "tel:", "javascript:", "data:")): continue
        u = urlparse(ref)
        if u.scheme in ("http", "https"):
            if u.netloc == "wa.me":
                num = u.path.strip("/")
                if num not in NUMEROS: erros.append(f"{rel}: número de WhatsApp desconhecido {num}")
                if not u.query.startswith("text="): avisos.append(f"{rel}: link wa.me sem mensagem")
            elif u.netloc not in ("fonts.googleapis.com", "fonts.gstatic.com"): avisos.append(f"{rel}: link externo {ref}")
            continue
        if ref == "#": erros.append(f"{rel}: link vazio '#'"); continue
        target = unquote(u.path)
        if target.startswith("/"): tpath = os.path.join(ROOT, target.lstrip("/"))
        elif target == "": tpath = path
        else: tpath = os.path.normpath(os.path.join(here, target))
        if not os.path.exists(tpath): erros.append(f"{rel}: {kind} quebrado -> {ref}"); continue
        if u.fragment and tpath.endswith(".html"):
            ids = all_ids.get(os.path.relpath(tpath, ROOT))
            if ids is None:
                q = P(); q.feed(open(tpath, encoding="utf-8").read()); ids = set(q.ids)
            if u.fragment not in ids: erros.append(f"{rel}: âncora inexistente {ref}")

# arquivos de dados das lojas
for f in glob.glob(ROOT + "/assets/js/data-*.js"):
    data = open(f, encoding="utf-8").read()
    brand = os.path.basename(f)[5:-3]
    for m in re.findall(r'"img":"([^"]+)"', data):
        if not os.path.exists(os.path.join(ROOT, m)): erros.append(f"{os.path.basename(f)}: imagem inexistente {m}")
        if f"assets/img/{brand}/" not in m: erros.append(f"{os.path.basename(f)}: imagem de outra marca {m}")
    for m in re.findall(r'"url":"([^"]+)"', data):
        if not m.startswith(brand + "/") or not os.path.exists(os.path.join(ROOT, m)): erros.append(f"{os.path.basename(f)}: url de produto inválida {m}")

# CSS: tema escuro obrigatório e paleta oficial
for css in glob.glob(ROOT + "/assets/css/*.css"):
    t = open(css, encoding="utf-8").read(); n = os.path.basename(css)
    if "prefers-color-scheme" in t: erros.append(f"{n}: usa prefers-color-scheme (o site deve ser sempre escuro)")
    if "color-scheme: dark" not in t: erros.append(f"{n}: falta color-scheme: dark")
    for cor in ("#050914", "#080b10", "#101d2b", "#123d60", "#1675b9", "#69b9ed", "#ffffff"):
        if cor not in t.lower(): erros.append(f"{n}: cor oficial {cor} não encontrada")

print(f"{len(pages)} páginas verificadas")
print("\nAVISOS:", *(["  - " + a for a in sorted(set(avisos))] or ["  (nenhum)"]), sep="\n")
print("\nERROS:", *(["  - " + a for a in sorted(set(erros))] or ["  (nenhum)"]), sep="\n")
sys.exit(1 if erros else 0)
