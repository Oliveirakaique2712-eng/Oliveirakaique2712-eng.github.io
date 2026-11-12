#!/usr/bin/env python3
"""Gera o site estático da RK Country Shop a partir de data/site.json e data/products.json.

Uso:
    python build.py                                  # gera o site (sem URLs absolutas de SEO)
    python build.py --site-url https://seudominio.com.br   # inclui canonical, Open Graph, sitemap

Somente biblioteca padrão do Python 3.8+. Edite os JSON em data/ e rode de novo.
"""
import argparse
import datetime
import html
import json
import os
import re
import unicodedata
from urllib.parse import quote

BASE = os.path.dirname(os.path.abspath(__file__))
YEAR = datetime.date.today().year


def e(s):
    return html.escape(str(s), quote=True)


def read_json(name):
    with open(os.path.join(BASE, "data", name), encoding="utf-8") as f:
        return json.load(f)


def write(path, content):
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full) or BASE, exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def strip_accents(s):
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", strip_accents(s).lower()).strip("-")


def cents(v):
    return int(round(float(v) * 100))


def brl(v):
    inteiro, dec = divmod(cents(v), 100)
    return "R$ " + f"{inteiro:,}".replace(",", ".") + f",{dec:02d}"


# ----------------------------------------------------------------- dados
SITE = read_json("site.json")
ALL_PRODUCTS = read_json("products.json")
PRODUCTS = [p for p in ALL_PRODUCTS if p.get("ativo")]
CATS = {c["id"]: c for c in SITE["categorias"]}
BY_ID = {p["id"]: p for p in PRODUCTS}
ATT = SITE["atendentes"]
SITE_URL = ""          # definido em main()
NAME = SITE["nome"]


def wa(phone, text):
    return "https://wa.me/" + phone + "?text=" + quote(text, safe="")


def wa_general(att=None):
    att = att or ATT[0]
    return wa(att["telefone"], f"Olá! Vim pelo site da {NAME} e gostaria de atendimento.")


def wa_product(p, att=None):
    att = att or ATT[0]
    return wa(att["telefone"], f"Olá! Tenho interesse no produto: {p['nome']}. Poderia me ajudar?")


def wh_phrase(cat):
    pref = "a partir de" if SITE["atacado"]["inclusivo"] else "acima de"
    return f"{pref} {cat['atacadoMin']} {cat['unidade']}"


def retail_effective(p):
    promo = p.get("precoPromocional")
    return promo if (promo and promo < p["precoVarejo"]) else p["precoVarejo"]


def color_tokens(nome):
    """'Preto/Marrom' -> ['preto-marrom', 'preto', 'marrom'] (para filtros)."""
    toks = [slug(nome)]
    if "/" in nome:
        toks += [slug(x) for x in nome.split("/")]
    return toks


def color_parts(nome):
    return [x.strip() for x in nome.split("/")]


# ----------------------------------------------------------------- ícones
ICON_WA = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M17.5 14.4c-.3-.1-1.7-.8-2-1-.3-.1-.5-.1-.6.1-.2.3-.7 1-.9 1.2-.1.2-.3.2-.6.1-.3-.1-1.2-.5-2.3-1.5-.9-.8-1.4-1.7-1.6-2-.1-.3 0-.4.1-.6l.4-.5c.1-.1.2-.3.2-.4.1-.2 0-.3 0-.5-.1-.1-.6-1.5-.8-2-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.3-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3 4.8 4.3.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.5-.1 1.7-.7 1.9-1.4.2-.6.2-1.1.2-1.3-.1-.1-.3-.2-.5-.3z"/><path d="M12 2C6.5 2 2 6.5 2 12c0 1.8.5 3.5 1.4 5L2 22l5.2-1.4C8.6 21.5 10.3 22 12 22c5.5 0 10-4.5 10-10S17.5 2 12 2zm0 18c-1.6 0-3.1-.4-4.4-1.2l-.3-.2-3.1.8.8-3-.2-.3C4 15.1 3.6 13.6 3.6 12c0-4.6 3.8-8.4 8.4-8.4s8.4 3.8 8.4 8.4-3.8 8.4-8.4 8.4z"/></svg>'
ICON_CART = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6"/></svg>'
ICON_SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" focusable="false"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'


# ----------------------------------------------------------------- imagens
def first_img(p):
    return p["imagens"][0] if p.get("imagens") else None


def img_path(img, w):
    return f"assets/img/products/{img['arquivo']}-{w}.webp"


def img_html(prefix, img, sizes, eager=False, alt=None, main=False):
    ws = sorted(img["larguras"])
    big = ws[-1]
    src = prefix + img_path(img, big)
    srcset = ""
    if len(ws) > 1:
        srcset = ' srcset="' + ", ".join(f"{prefix}{img_path(img, w)} {w}w" for w in ws) + f'" sizes="{e(sizes)}"'
    load = ' fetchpriority="high"' if eager else ' loading="lazy"'
    mark = " data-main-img" if main else ""
    return (f'<img src="{src}"{srcset} width="{big}" height="{round(big * 5 / 4)}" '
            f'alt="{e(alt if alt is not None else img["alt"])}"{load} decoding="async"{mark}>')


def placeholder(prefix):
    return (f'<div class="ph"><img src="{prefix}assets/img/brand/logo-96.webp" width="64" height="64" alt="" '
            f'loading="lazy" decoding="async"><span>Foto em breve</span></div>')


# ----------------------------------------------------------------- estrutura da página
NAV = [
    ("catalogo", "Catálogo", "catalogo.html"),
    ("botinas", "Botinas", "categorias/botinas.html"),
    ("cintos", "Cintos", "categorias/cintos.html"),
    ("moletons", "Moletons", "categorias/moletons.html"),
    ("bolsas", "Bolsas", "categorias/bolsas.html"),
    ("atendimento", "Atendimento", "atendimento.html"),
]


def header(prefix, current):
    links = []
    for key, label, href in NAV:
        cur = ' aria-current="page"' if key == current else ""
        links.append(f'<a class="nav-link" href="{prefix}{href}"{cur}>{label}</a>')
    return f'''<header class="site-header" id="topo">
  <div class="container header-row">
    <a class="brand" href="{prefix}index.html" aria-label="{e(NAME)} — página inicial">
      <img src="{prefix}assets/img/brand/logo-96.webp" width="48" height="48" alt="" decoding="async">
      <span class="brand-text">{e(NAME)}<small>Cintos · Moletons · Botinas · Bolsas</small></span>
    </a>
    <nav class="main-nav" id="menu" aria-label="Principal">
      <button type="button" class="nav-close" aria-label="Fechar menu">&times;</button>
      {"".join(links)}
      <form class="nav-search" role="search" action="{prefix}catalogo.html" method="get">
        <label class="visually-hidden" for="nav-q">Buscar produtos</label>
        <input id="nav-q" type="search" name="q" placeholder="Buscar produtos" maxlength="80" autocomplete="off">
        <button type="submit" aria-label="Buscar">{ICON_SEARCH}</button>
      </form>
      <a class="btn btn-wa nav-wa" href="{wa_general()}">{ICON_WA} Falar no WhatsApp</a>
    </nav>
    <div class="header-actions">
      <a class="cart-link" data-cart-link href="{prefix}carrinho.html" aria-label="Carrinho, 0 itens">{ICON_CART}<span class="cart-count" data-cart-count hidden>0</span></a>
      <button type="button" class="menu-toggle" aria-expanded="false" aria-controls="menu" aria-label="Abrir menu">{ICON_MENU}</button>
    </div>
  </div>
  <div class="nav-backdrop"></div>
</header>'''


def footer(prefix):
    extras = []
    if SITE.get("razaoSocial"):
        extras.append(f"<span>{e(SITE['razaoSocial'])}</span>")
    if SITE.get("endereco"):
        extras.append(f"<span>{e(SITE['endereco'])}</span>")
    if SITE.get("email"):
        extras.append(f'<span><a href="mailto:{e(SITE["email"])}">{e(SITE["email"])}</a></span>')
    if SITE.get("instagram"):
        extras.append(f'<span><a href="{e(SITE["instagram"])}" rel="noopener">Instagram</a></span>')
    att_links = "".join(
        f'<li><a href="{wa_general(a)}">{e(a["rotulo"])}: {e(a["exibicao"])}</a></li>' for a in ATT)
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="{prefix}assets/img/brand/logo-96.webp" width="52" height="52" alt="Logo {e(NAME)}" loading="lazy" decoding="async">
        <div>
          <strong>{e(NAME)}</strong>
          <p>Cintos, moletons, botinas e bolsas no varejo e no atacado. Pedidos finalizados pelo WhatsApp.</p>
        </div>
      </div>
      <div class="footer-col">
        <h2>Loja</h2>
        <ul>
          <li><a href="{prefix}catalogo.html">Catálogo</a></li>
          <li><a href="{prefix}categorias/botinas.html">Botinas</a></li>
          <li><a href="{prefix}categorias/cintos.html">Cintos</a></li>
          <li><a href="{prefix}categorias/moletons.html">Moletons</a></li>
          <li><a href="{prefix}categorias/bolsas.html">Bolsas</a></li>
          <li><a href="{prefix}carrinho.html">Carrinho</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2>Atendimento</h2>
        <ul>
          <li><a href="{prefix}atendimento.html">Fale com a gente</a></li>
          <li><a href="{prefix}faq.html">Perguntas frequentes</a></li>
          {att_links}
        </ul>
      </div>
      <div class="footer-col">
        <h2>Institucional</h2>
        <ul>
          <li><a href="{prefix}sobre.html">Sobre a {e(NAME)}</a></li>
          <li><a href="{prefix}politica-de-trocas.html">Trocas e devoluções</a></li>
          <li><a href="{prefix}politica-de-privacidade.html">Política de privacidade</a></li>
          <li><a href="{prefix}termos-de-uso.html">Termos de uso</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; {YEAR} {e(NAME)}. Todos os direitos reservados.</span>
      <span>CNPJ {e(SITE["cnpj"])}</span>
      {"".join(extras)}
    </div>
  </div>
</footer>'''


def ld_script(obj):
    txt = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{txt}</script>'


def abs_url(path):
    if not SITE_URL:
        return None
    return SITE_URL + "/" + ("" if path == "index.html" else path)


def short(txt, n=155):
    txt = " ".join(str(txt).split())
    if len(txt) <= n:
        return txt
    cut = txt[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:.-")
    return cut + "…"


def page(path, title, desc, body, current=None, jsonld=None, noindex=False, prefix=None, body_class=""):
    """Monta uma página completa. 'path' é o arquivo de saída relativo (ex.: produtos/x.html)."""
    if prefix is None:
        prefix = "../" * path.count("/")
    desc = short(desc)
    canon = abs_url(path)
    og = []
    if canon:
        og.append(f'<link rel="canonical" href="{e(canon)}">')
        og.append(f'<meta property="og:url" content="{e(canon)}">')
        og.append(f'<meta property="og:image" content="{e(SITE_URL)}/assets/img/brand/og-image.jpg">')
        og.append('<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">')
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    ld = "".join(ld_script(o) for o in (jsonld or []))
    return f'''<!DOCTYPE html>
<html lang="pt-BR" data-root="{prefix}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<meta name="theme-color" content="#22140c">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(NAME)}">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
{chr(10).join(og)}
<link rel="icon" type="image/png" sizes="32x32" href="{prefix}assets/img/brand/favicon-32.png">
<link rel="apple-touch-icon" href="{prefix}assets/img/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=Playfair+Display:wght@700&amp;display=swap">
<link rel="stylesheet" href="{prefix}assets/css/style.css">
<noscript><style>.main-nav{{position:static!important;transform:none!important;visibility:visible!important;height:auto!important;width:auto!important;padding:8px 20px!important;flex-wrap:wrap}}.menu-toggle,.nav-close,.nav-backdrop{{display:none!important}}</style></noscript>
{ld}
</head>
<body{(' class="' + body_class + '"') if body_class else ''}>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
{header(prefix, current)}
<main id="conteudo">
{body}
</main>
{footer(prefix)}
<a class="wa-float" href="{wa_general()}" aria-label="Falar no WhatsApp com a {e(NAME)}">{ICON_WA}</a>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script src="{prefix}assets/js/products-data.js" defer></script>
<script src="{prefix}assets/js/cart-core.js" defer></script>
<script src="{prefix}assets/js/app.js" defer></script>
</body>
</html>
'''


# ----------------------------------------------------------------- componentes
def swatches(p):
    seen, out = set(), []
    for c in p["cores"]:
        s = slug(c)
        if s not in seen:
            seen.add(s)
            out.append(f'<span class="sw sw-{s}" title="{e(c)}"></span>')
    if not out:
        return ""
    names = ", ".join(p["cores"])
    return f'<div class="swatches" role="img" aria-label="Cores: {e(names)}">{"".join(out)}</div>'


def price_block(p, cat):
    eff, ret = retail_effective(p), p["precoVarejo"]
    if eff < ret:
        pr = f'<p class="price">{brl(eff)} <small><s>{brl(ret)}</s> varejo</small></p>'
    else:
        pr = f'<p class="price">{brl(eff)} <small>varejo</small></p>'
    wh = ""
    if p.get("precoAtacado") is not None:
        wh = f'<p class="price-wh">Atacado: {brl(p["precoAtacado"])} {wh_phrase(cat)}</p>'
    return pr + wh


def card(p, prefix, order, eager=False):
    cat = CATS[p["categoria"]]
    im = first_img(p)
    media = img_html(prefix, im, "(max-width:700px) 50vw, (max-width:1000px) 33vw, 280px", eager=eager) if im else placeholder(prefix)
    toks = []
    for c in p["cores"]:
        toks += color_tokens(c)
    flags = [k for k, f in (("destaque", "destaque"), ("maisVendido", "maisVendido"), ("novidade", "novidade")) if p.get(f)]
    busca = strip_accents(" ".join([p["nome"], cat["nome"], p["descricaoCurta"], " ".join(p["cores"])]).lower())
    return f'''<article class="card" data-card data-id="{e(p["id"])}" data-cat="{e(p["categoria"])}" data-price="{cents(retail_effective(p))}" data-order="{order}" data-nome="{e(strip_accents(p["nome"]).lower())}" data-cores="{e(" ".join(dict.fromkeys(toks)))}" data-flags="{" ".join(flags)}" data-busca="{e(busca)}">
  <div class="card-media">{media}</div>
  <div class="card-body">
    <p class="card-cat">{e(cat["nome"])}</p>
    <h3 class="card-title"><a href="{prefix}produtos/{e(p["id"])}.html">{e(p["nome"])}</a></h3>
    <p class="card-desc">{e(p["descricaoCurta"])}</p>
    {price_block(p, cat)}
    {swatches(p)}
  </div>
</article>'''


def grid(prods, prefix, eager_first=0):
    return '<div class="grid" data-grid>' + "\n".join(
        card(p, prefix, i, eager=i < eager_first) for i, p in enumerate(prods)) + "</div>"


def catalog_block(prods, prefix, lock_cat=None):
    colors, seen = [], set()
    for p in prods:
        for c in p["cores"]:
            for part in color_parts(c):
                if slug(part) not in seen:
                    seen.add(slug(part))
                    colors.append(part)
    color_html = "".join(
        f'<label><input type="checkbox" name="f-cor" value="{slug(c)}"><span class="sw sw-{slug(c)}"></span>{e(c)}</label>'
        for c in colors)
    cat_select = ""
    if not lock_cat:
        opts = "".join(f'<option value="{c["id"]}">{e(c["nome"])}</option>' for c in SITE["categorias"])
        cat_select = f'<div class="field"><label for="f-cat">Categoria</label><select id="f-cat"><option value="">Todas</option>{opts}</select></div>'
    flag_defs = [("destaque", "Destaques"), ("maisVendido", "Mais vendidos"), ("novidade", "Novidades")]
    chips = "".join(
        f'<button type="button" class="chip-btn" data-flag="{k.lower() if k == "destaque" else slug(k)}" aria-pressed="false">{lbl}</button>'
        for k, lbl in flag_defs if any(p.get(k) for p in prods))
    chips_html = f'<div class="flag-chips" role="group" aria-label="Atalhos">{chips}</div>' if chips else ""
    lock_attr = f' data-lock-cat="{lock_cat}"' if lock_cat else ""
    return f'''<div data-catalog{lock_attr}>
  <form class="filters" role="search" aria-label="Buscar e filtrar produtos" action="{prefix}catalogo.html" method="get">
    <div class="filter-top">
      <div class="field"><label for="f-q">Buscar produto</label><input id="f-q" type="search" maxlength="80" autocomplete="off" placeholder="Ex.: cinto, moletom, botina"></div>
      {cat_select}
      <div class="field"><label for="f-sort">Ordenar por</label>
        <select id="f-sort"><option value="relevancia">Relevância</option><option value="menor">Menor preço</option><option value="maior">Maior preço</option><option value="nome">Nome (A–Z)</option></select></div>
    </div>
    <details class="filter-panel" open>
      <summary>Mais filtros: preço e cor</summary>
      <div class="filter-body">
        <fieldset class="field"><legend>Preço (R$)</legend>
          <div class="price-range">
            <div><label class="visually-hidden" for="f-pmin">Preço mínimo</label><input id="f-pmin" type="number" inputmode="decimal" min="0" step="0.01" placeholder="Mínimo"></div>
            <div><label class="visually-hidden" for="f-pmax">Preço máximo</label><input id="f-pmax" type="number" inputmode="decimal" min="0" step="0.01" placeholder="Máximo"></div>
          </div>
        </fieldset>
        <fieldset class="field"><legend>Cor</legend><div class="color-list">{color_html}</div></fieldset>
      </div>
    </details>
    {chips_html}
  </form>
  <div class="result-bar">
    <p role="status" aria-live="polite" data-count>{len(prods)} produtos encontrados</p>
    <button type="button" class="link-btn" data-reset>Limpar filtros</button>
  </div>
  <h2 class="visually-hidden">Produtos</h2>
  {grid(prods, prefix)}
  <div class="empty" data-empty hidden><p>Nenhum produto encontrado com esses filtros.</p><button type="button" class="btn btn-outline" data-reset>Limpar filtros</button></div>
</div>'''


def custom_callout():
    link = wa(ATT[0]["telefone"], f"Olá! Vim pelo site da {NAME} e quero um moletom estampado. Posso enviar a estampa?")
    return f'''<div class="callout">
  <div><h3>Moletom estampado</h3><p>Você envia a estampa e nós fazemos. Valores e prazos são informados pelo atendente no WhatsApp.</p></div>
  <a class="btn btn-primary" href="{link}">{ICON_WA} Enviar minha estampa</a>
</div>'''


def page_head(title, intro=""):
    p = f"<p>{intro}</p>" if intro else ""
    return f'<div class="container page-head"><h1 class="page-title">{e(title)}</h1>{p}</div>'


# ----------------------------------------------------------------- páginas
def home():
    feats = [p for p in PRODUCTS if p.get("destaque")][:4]
    by_flag = [(k, lbl) for k, lbl in (("maisVendido", "Mais vendidos"), ("novidade", "Novidades")) if any(p.get(k) for p in PRODUCTS)]
    cat_cards = []
    for c in SITE["categorias"]:
        items = [p for p in PRODUCTS if p["categoria"] == c["id"]]
        im = next((first_img(p) for p in items if first_img(p)), None)
        media = (f'<img class="cat-img" src="{img_path(im, sorted(im["larguras"])[0])}" width="{sorted(im["larguras"])[0]}" '
                 f'height="{round(sorted(im["larguras"])[0] * 5 / 4)}" alt="" loading="lazy" decoding="async">') if im else \
            '<img class="cat-img" src="assets/img/brand/logo-240.webp" width="240" height="240" alt="" loading="lazy" decoding="async">'
        n = len(items)
        cat_cards.append(f'''<a class="cat-card" href="categorias/{c["id"]}.html">{media}
  <div class="cat-label"><h3>{e(c["nome"])}</h3><span>{n} {"produto" if n == 1 else "produtos"}</span></div></a>''')

    collage_ids = ["botina-couro", "cinto-muladeiro", "moletom-careca"]
    collage = ""
    for n, pid in enumerate(collage_ids):
        p = BY_ID.get(pid)
        if p and first_img(p):
            collage += (f'<a class="collage-item" href="produtos/{pid}.html" aria-label="{e(p["nome"])}">'
                        f'{img_html("", first_img(p), "(max-width:980px) 33vw, 260px", eager=(n == 0))}</a>')
    collage += (f'<div class="collage-logo"><img src="assets/img/brand/logo-240.webp" width="240" height="240" '
                f'alt="Logo {e(NAME)}" loading="lazy" decoding="async"></div>')

    rows = "".join(
        f'<tr><th scope="row">{e(c["nome"])}</th><td>{wh_phrase(c)}</td></tr>' for c in SITE["categorias"])
    extra_sections = ""
    for k, lbl in by_flag:
        ps = [p for p in PRODUCTS if p.get(k)][:4]
        extra_sections += f'<section class="section"><div class="container"><div class="section-head"><h2>{lbl}</h2></div>{grid(ps, "")}</div></section>'

    att_btns = "".join(
        f'<a class="btn {"btn-primary" if i == 0 else "btn-light"}" href="{wa_general(a)}">{ICON_WA} {e(a["rotulo"])}: {e(a["exibicao"])}</a>'
        for i, a in enumerate(ATT))

    body = f'''<section class="hero">
  <div class="container hero-grid">
    <div>
      <p class="eyebrow">Varejo e atacado · Atendimento pelo WhatsApp</p>
      <h1>Cintos, moletons, botinas e bolsas com estilo country.</h1>
      <p class="lead">Escolha seus produtos, monte o pedido no carrinho e envie pelo WhatsApp direto para a nossa equipe, que confirma disponibilidade, valores e entrega.</p>
      <div class="hero-ctas">
        <a class="btn btn-primary" href="catalogo.html">Ver catálogo</a>
        <a class="btn btn-light" href="{wa_general()}">{ICON_WA} Falar no WhatsApp</a>
      </div>
      <ul class="hero-facts"><li>Varejo e atacado</li><li>Carrinho com pedido pronto para o WhatsApp</li><li>Atendimento direto com a equipe</li></ul>
    </div>
    <div class="hero-collage">{collage}</div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head"><h2>Compre por categoria</h2><p>Botinas, cintos, moletons e bolsas em um só lugar.</p></div>
    <div class="cat-grid">{"".join(cat_cards)}</div>
  </div>
</section>

<section class="section alt">
  <div class="container">
    <div class="section-head"><h2>Produtos em destaque</h2><a class="btn btn-outline" href="catalogo.html">Ver todos os produtos</a></div>
    {grid(feats, "")}
  </div>
</section>
{extra_sections}
<section class="section">
  <div class="container">
    <div class="section-head"><h2>Como comprar</h2><p>Do carrinho ao WhatsApp em poucos passos.</p></div>
    <ol class="steps">
      <li><h3>Escolha os produtos</h3><p>Navegue pelo catálogo e veja cores, preços e detalhes.</p></li>
      <li><h3>Adicione ao carrinho</h3><p>Selecione cor, tamanho e quantidade de cada item.</p></li>
      <li><h3>Revise o pedido</h3><p>Confira itens, valores e a mensagem antes de enviar.</p></li>
      <li><h3>Envie pelo WhatsApp</h3><p>A equipe confirma disponibilidade, entrega e pagamento.</p></li>
    </ol>
  </div>
</section>

<section class="section alt">
  <div class="container">
    <div class="section-head"><h2>Varejo e atacado</h2><p>O carrinho aplica o preço de atacado quando a quantidade da categoria passa do mínimo. O atendente confirma na conversa.</p></div>
    <table class="wh-table"><thead><tr><th scope="col">Categoria</th><th scope="col">Preço de atacado</th></tr></thead><tbody>{rows}</tbody></table>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="callout">
      <div><h3>Fale com a nossa equipe</h3><p>Tire dúvidas, confirme disponibilidade, combine entrega e pagamento ou peça um orçamento no atacado.</p></div>
      <div class="hero-ctas">{att_btns}</div>
    </div>
  </div>
</section>'''
    org = {"@context": "https://schema.org", "@type": "Organization", "name": NAME, "taxID": SITE["cnpj"],
           "contactPoint": [{"@type": "ContactPoint", "telephone": "+" + a["telefone"], "contactType": "customer service",
                             "availableLanguage": "Portuguese"} for a in ATT]}
    if SITE_URL:
        org["url"] = SITE_URL + "/"
        org["logo"] = SITE_URL + "/assets/img/brand/logo-240.webp"
    return page("index.html", f"{NAME} | Cintos, moletons, botinas e bolsas",
                "Cintos, moletons, botinas em couro legítimo e bolsas no varejo e atacado. Monte o pedido no carrinho e finalize pelo WhatsApp.",
                body, jsonld=[org])


def catalog():
    body = (page_head("Catálogo", "Todos os produtos da loja. Busque, filtre por categoria, preço ou cor e adicione ao carrinho.")
            + '<div class="container section pt-sm">' + catalog_block(PRODUCTS, "") + "</div>")
    return page("catalogo.html", f"Catálogo de produtos | {NAME}",
                "Catálogo completo: botinas, cintos, moletons e bolsas. Filtre por categoria, preço e cor e finalize o pedido pelo WhatsApp.",
                body, current="catalogo")


def category(c):
    prods = [p for p in PRODUCTS if p["categoria"] == c["id"]]
    note = f'Atacado {wh_phrase(c)}. O carrinho aplica o preço de atacado automaticamente e o atendente confirma na conversa.'
    extra = f'<div class="container section pt-0">{custom_callout()}</div>' if c["id"] == "moletons" else ""
    bc = f'<div class="container"><nav class="breadcrumb" aria-label="Você está em"><ol><li><a href="../index.html">Início</a></li><li><a href="../catalogo.html">Catálogo</a></li><li aria-current="page">{e(c["nome"])}</li></ol></nav></div>'
    body = (bc + page_head(c["nome"], f'{e(c["intro"])} {e(note)}')
            + '<div class="container section pt-sm">' + catalog_block(prods, "../", lock_cat=c["id"]) + "</div>" + extra)
    return page(f"categorias/{c['id']}.html", f"{c['nome']} | {NAME}",
                f"{c['intro']} Varejo e atacado. Monte o pedido e finalize pelo WhatsApp.", body, current=c["id"])


def product(p):
    cat = CATS[p["categoria"]]
    imgs = p.get("imagens") or []
    if imgs:
        main = img_html("../", imgs[0], "(max-width:800px) 92vw, 540px", eager=True, main=True)
        note = f'<p class="gallery-note">{e(imgs[0]["nota"])}</p>' if imgs[0].get("nota") else ""
        thumbs = ""
        if len(imgs) > 1:
            tl = ""
            for i, im in enumerate(imgs):
                ws = sorted(im["larguras"])
                srcset = ", ".join(f"../{img_path(im, w)} {w}w" for w in ws) if len(ws) > 1 else ""
                tl += (f'<button type="button" data-thumb data-src="../{img_path(im, ws[-1])}" data-srcset="{e(srcset)}" '
                       f'data-alt="{e(im["alt"])}" aria-current="{"true" if i == 0 else "false"}" aria-label="Ver foto {i + 1}">'
                       f'<img src="../{img_path(im, ws[0])}" alt="" width="{ws[0]}" height="{round(ws[0] * 5 / 4)}" loading="lazy"></button>')
            thumbs = f'<div class="thumbs">{tl}</div>'
        gallery = f'<div class="gallery-main">{main}</div>{note}{thumbs}'
    else:
        gallery = f'<div class="gallery-main">{placeholder("../")}</div><p class="gallery-note">Foto em breve. Peça mais detalhes pelo WhatsApp.</p>'

    chips = ""
    if p["cores"]:
        multi = len(p["cores"]) > 1
        items = "".join(
            f'<label class="chip"><input type="radio" name="cor" value="{e(c)}"{" required" if multi else " checked"}>'
            f'<span class="chip-ui"><span class="sw sw-{slug(c)}"></span>{e(c)}</span></label>' for c in p["cores"])
        chips = f'<fieldset class="opt-group"><legend>Cor</legend><div class="chips">{items}</div></fieldset>'
    size = ""
    if p["pedeTamanho"]:
        size = (f'<div class="opt-group"><label class="opt-label" for="tam">{e(p["rotuloTamanho"])} '
                f'<span class="opt-hint">(opcional; o atendente confirma pelo WhatsApp)</span></label>'
                f'<input class="input-text" id="tam" name="tam" type="text" maxlength="20" autocomplete="off"></div>')

    info = []
    if p.get("material"):
        info.append(f"Material: {p['material']}")
    info += [x for x in p.get("caracteristicas", []) if not (p.get("material") and x.lower().startswith("material"))]
    info_html = "".join(f"<li>{e(x)}</li>" for x in info)

    wh = ""
    if p.get("precoAtacado") is not None:
        wh = f'<p class="wh">Atacado: {brl(p["precoAtacado"])} por unidade, {wh_phrase(cat)} (soma da categoria).</p>'
    eff, ret = retail_effective(p), p["precoVarejo"]
    price = (f'<p class="price-big">{brl(eff)} <small><s>{brl(ret)}</s> varejo</small></p>' if eff < ret
             else f'<p class="price-big">{brl(eff)} <small>varejo, por unidade</small></p>')

    related_ids = [i for i in p.get("combinaCom", []) if i in BY_ID]
    same = [x["id"] for x in PRODUCTS if x["categoria"] == p["categoria"] and x["id"] != p["id"] and x["id"] not in related_ids]
    sections = ""
    if related_ids:
        sections += f'<section class="section alt"><div class="container"><div class="section-head"><h2>Combine com</h2><p>Sugestões para completar o pedido.</p></div>{grid([BY_ID[i] for i in related_ids], "../")}</div></section>'
    if same:
        sections += f'<section class="section"><div class="container"><div class="section-head"><h2>Mais em {e(cat["nome"])}</h2></div>{grid([BY_ID[i] for i in same[:4]], "../")}</div></section>'

    desc = "".join(f"<p>{e(x)}</p>" for x in p["descricao"])
    body = f'''<div class="container">
  <nav class="breadcrumb" aria-label="Você está em"><ol><li><a href="../index.html">Início</a></li><li><a href="../catalogo.html">Catálogo</a></li><li><a href="../categorias/{cat["id"]}.html">{e(cat["nome"])}</a></li><li aria-current="page">{e(p["nome"])}</li></ol></nav>
  <article class="product" data-product data-id="{e(p["id"])}">
    <div class="gallery">{gallery}</div>
    <div class="buy">
      <p class="card-cat">{e(cat["nome"])}</p>
      <h1>{e(p["nome"])}</h1>
      <p class="lead">{e(p["descricaoCurta"])}</p>
      <div class="price-box">{price}{wh}</div>
      <form data-buy-form action="../carrinho.html" method="get" novalidate>
        {chips}{size}
        <div class="opt-group"><span class="opt-label" id="qtd-l">Quantidade</span>
          <div class="qty" role="group" aria-labelledby="qtd-l">
            <button type="button" data-dec aria-label="Diminuir quantidade">&minus;</button>
            <input id="qtd" name="qtd" type="number" min="1" max="999" value="1" inputmode="numeric" aria-label="Quantidade">
            <button type="button" data-inc aria-label="Aumentar quantidade">+</button>
          </div>
        </div>
        <p class="form-msg" role="alert" data-msg></p>
        <div class="actions">
          <button type="submit" class="btn btn-primary" data-add>Adicionar ao carrinho</button>
          <a class="btn btn-wa" href="{wa_product(p)}">{ICON_WA} Perguntar no WhatsApp</a>
        </div>
        <noscript><p class="note">Para usar o carrinho é preciso ativar o JavaScript. Você também pode pedir direto pelo botão do WhatsApp.</p></noscript>
      </form>
      <ul class="info-list">{info_html}</ul>
      <p class="note">Frete, prazo de entrega e forma de pagamento são combinados com o atendente pelo WhatsApp. Valores e disponibilidade são confirmados na conversa.</p>
    </div>
  </article>
  <section class="desc" aria-labelledby="desc-h"><h2 id="desc-h">Sobre o produto</h2>{desc}</section>
</div>
{sections}'''

    ld = {"@context": "https://schema.org", "@type": "Product", "name": p["nome"], "description": p["descricao"][0],
          "category": cat["nome"],
          "offers": {"@type": "Offer", "priceCurrency": "BRL", "price": f"{retail_effective(p):.2f}"}}
    if p["cores"]:
        ld["color"] = ", ".join(p["cores"])
    if p.get("material"):
        ld["material"] = p["material"]
    lds = [ld]
    if SITE_URL:
        ld["url"] = abs_url(f"produtos/{p['id']}.html")
        ld["offers"]["url"] = ld["url"]
        if imgs:
            ld["image"] = [f"{SITE_URL}/{img_path(im, sorted(im['larguras'])[-1])}" for im in imgs]
        lds.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": cat["nome"], "item": abs_url(f"categorias/{cat['id']}.html")},
            {"@type": "ListItem", "position": 3, "name": p["nome"], "item": ld["url"]}]})
    return page(f"produtos/{p['id']}.html", f"{p['nome']} | {NAME}",
                f"{p['nome']}: {p['descricaoCurta']} {brl(retail_effective(p))} no varejo. Adicione ao carrinho e finalize pelo WhatsApp.",
                body, current=p["categoria"], jsonld=lds)


def cart():
    att_radios = "".join(
        f'<label class="chip"><input type="radio" name="atendente" value="{a["id"]}"{" checked" if i == 0 else ""}>'
        f'<span class="chip-ui">{e(a["rotulo"])} · {e(a["exibicao"])}</span></label>' for i, a in enumerate(ATT))
    fallback = wa_general()
    body = f'''{page_head("Carrinho", "Revise os itens, escolha com quem quer falar e envie o pedido pelo WhatsApp.")}
<div class="container section pt-sm" data-cart>
  <noscript><div class="note">O carrinho precisa de JavaScript. Você pode fazer seu pedido diretamente pelo <a href="{fallback}">WhatsApp</a>.</div></noscript>
  <div class="empty-cart" data-cart-empty hidden>
    <p><strong>Seu carrinho está vazio.</strong></p>
    <p>Escolha produtos no catálogo para montar o seu pedido.</p>
    <a class="btn btn-primary" href="catalogo.html">Ver catálogo</a>
  </div>
  <div class="cart-layout" data-cart-filled hidden>
    <section aria-labelledby="itens-h">
      <h2 class="visually-hidden" id="itens-h">Itens do pedido</h2>
      <ul class="cart-list" data-cart-list></ul>
      <p><button type="button" class="link-btn" data-clear>Limpar carrinho</button></p>
    </section>
    <aside class="cart-summary" aria-labelledby="sum-h">
      <h2 id="sum-h">Resumo do pedido</h2>
      <dl class="sum">
        <div><dt>Subtotal</dt><dd data-subtotal>R$ 0,00</dd></div>
        <div class="sum-total"><dt>Total</dt><dd data-total>R$ 0,00</dd></div>
      </dl>
      <ul class="wh-status" data-wh></ul>
      <p class="note">Frete e prazo de entrega são combinados com o atendente. Valores e disponibilidade são confirmados no WhatsApp.</p>
      <div class="field"><label for="c-nome">Seu nome (opcional)</label><input id="c-nome" type="text" maxlength="60" autocomplete="name"></div>
      <div class="field"><label for="c-obs">Observações (opcional)</label><textarea id="c-obs" rows="3" maxlength="300"></textarea></div>
      <fieldset class="field"><legend>Enviar o pedido para</legend><div class="chips">{att_radios}</div></fieldset>
      <button type="button" class="btn btn-primary btn-block" data-review>Revisar pedido</button>
    </aside>
  </div>
  <section class="review" data-review-panel hidden aria-labelledby="rev-h">
    <h2 id="rev-h" tabindex="-1">Revise seu pedido</h2>
    <p>Confira a mensagem abaixo. Ela será aberta no WhatsApp para você enviar, e o atendente confirma os valores.</p>
    <pre class="msg" data-preview></pre>
    <p class="warn" data-warn hidden>A mensagem ficou longa e pode não abrir direto no WhatsApp. Use "Copiar mensagem" e cole na conversa.</p>
    <div class="actions">
      <a class="btn btn-wa" data-send href="{fallback}">{ICON_WA} Abrir WhatsApp e enviar</a>
      <button type="button" class="btn btn-outline" data-copy>Copiar mensagem</button>
      <button type="button" class="btn btn-outline" data-edit>Voltar e editar</button>
    </div>
  </section>
</div>'''
    return page("carrinho.html", f"Carrinho | {NAME}", "Revise seu pedido e envie pelo WhatsApp.", body, noindex=True, body_class="no-float")


def about():
    body = page_head("Sobre a " + NAME) + f'''<div class="container prose">
  <p>A {e(NAME)} é uma loja de cintos, moletons, botinas e bolsas, com vendas no varejo e no atacado.</p>
  <p>O atendimento é feito diretamente pelo WhatsApp: você monta o pedido no carrinho do site e envia para a nossa equipe, que confirma disponibilidade, valores, entrega e forma de pagamento.</p>
  <h2>Dados da empresa</h2>
  <ul><li>Nome comercial: {e(NAME)}</li><li>CNPJ: {e(SITE["cnpj"])}</li></ul>
  <h2>Quer comprar?</h2>
  <p><a class="btn btn-primary" href="catalogo.html">Ver catálogo</a> <a class="btn btn-outline" href="atendimento.html">Falar com a equipe</a></p>
</div>'''
    return page("sobre.html", f"Sobre a {NAME}",
                f"Conheça a {NAME}: cintos, moletons, botinas e bolsas no varejo e no atacado, com atendimento direto pelo WhatsApp.", body)


def service():
    cards = "".join(f'''<div class="contact-card"><h3>{e(a["rotulo"])}</h3><p>WhatsApp {e(a["exibicao"])}</p>
  <a class="btn {"btn-wa" if i == 0 else "btn-outline"}" href="{wa_general(a)}">{ICON_WA} Chamar no WhatsApp</a></div>''' for i, a in enumerate(ATT))
    body = page_head("Atendimento", "Fale com a nossa equipe pelo WhatsApp para tirar dúvidas, confirmar disponibilidade, combinar entrega e pagamento ou pedir orçamento no atacado.") + f'''<div class="container section pt-sm">
  <h2 class="visually-hidden">Canais de atendimento</h2>
  <div class="contact-cards">{cards}</div>
</div>
<div class="container section pt-0">{custom_callout()}</div>
<div class="container prose">
  <h2>Antes de pedir</h2>
  <ul><li><a href="faq.html">Perguntas frequentes</a></li><li><a href="politica-de-trocas.html">Trocas e devoluções</a></li><li><a href="catalogo.html">Catálogo de produtos</a></li></ul>
</div>'''
    return page("atendimento.html", f"Atendimento | {NAME}",
                "Fale com a equipe da RK Country Shop pelo WhatsApp: dúvidas, disponibilidade, entrega, pagamento e atacado.", body, current="atendimento")


def faq():
    wh_items = "; ".join(f"{c['nome'].lower()} {wh_phrase(c)}" for c in SITE["categorias"])
    qa = [
        ("Como faço um pedido?", "Escolha os produtos, selecione cor e tamanho, adicione ao carrinho, revise o resumo e clique para abrir o WhatsApp com a mensagem do pedido pronta."),
        ("O pedido é finalizado no site?", "Não. O site monta a mensagem do pedido e abre o WhatsApp. O pedido só é confirmado depois que o atendente conferir disponibilidade, valores, frete e forma de pagamento."),
        ("Vocês vendem no atacado?", f"Sim. O preço de atacado vale por categoria: {wh_items}. O carrinho aplica o preço de atacado quando a quantidade da categoria passa do mínimo, e o atendente confirma na conversa."),
        ("Como funcionam frete, entrega e pagamento?", "Esses detalhes são combinados com o atendente pelo WhatsApp antes de fechar o pedido."),
        ("Preciso informar tamanho e cor?", "Sim, quando o produto tiver essas opções. Se tiver dúvida sobre tamanho ou numeração, pergunte ao atendente no WhatsApp."),
        ("Vocês fazem moletom estampado?", "Sim. Você envia a estampa pelo WhatsApp e nós fazemos. Valores e prazos são informados pelo atendente."),
        ("Posso trocar ou devolver?", 'Sim, conforme a lei. Veja os detalhes na <a href="politica-de-trocas.html">política de trocas e devoluções</a>.'),
        ("O carrinho fica salvo?", "Sim, no seu navegador, neste aparelho. Se você limpar os dados do navegador, o carrinho é apagado."),
    ]
    items = "".join(
        f'<details><summary>{e(q)}</summary><div class="answer"><p>{a if "<a" in a else e(a)}</p></div></details>' for q, a in qa)
    body = page_head("Perguntas frequentes") + f'<div class="container faq prose">{items}</div>'
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in qa]}
    return page("faq.html", f"Perguntas frequentes | {NAME}",
                "Dúvidas sobre pedidos, atacado, entrega, pagamento, trocas e moletom estampado na RK Country Shop.", body, jsonld=[ld])


def policy_trocas():
    body = page_head("Política de trocas e devoluções") + f'''<div class="container prose">
  <p>Esta política segue o Código de Defesa do Consumidor (Lei nº 8.078/1990).</p>
  <h2>Direito de arrependimento</h2>
  <p>Nas compras feitas fora do estabelecimento comercial, como pela internet ou por telefone, você pode desistir da compra em até 7 dias corridos, contados do recebimento do produto. Os valores pagos são devolvidos conforme a lei.</p>
  <h2>Produto com defeito</h2>
  <p>Se o produto apresentar defeito, você tem os direitos previstos no Código de Defesa do Consumidor. Entre em contato com a nossa equipe o quanto antes.</p>
  <h2>Como solicitar troca ou devolução</h2>
  <ul>
    <li>Chame a equipe pelo WhatsApp e informe os produtos e a data da compra.</li>
    <li>Prazo, estado do produto e custo de envio da troca por tamanho ou cor são informados pelo atendente.</li>
    <li>Produtos feitos sob encomenda ou personalizados têm as condições informadas no momento do orçamento, respeitados os direitos do consumidor.</li>
  </ul>
  <p><a class="btn btn-wa" href="{wa_general()}">{ICON_WA} Falar no WhatsApp</a></p>
</div>'''
    return page("politica-de-trocas.html", f"Trocas e devoluções | {NAME}",
                "Política de trocas e devoluções da RK Country Shop, conforme o Código de Defesa do Consumidor.", body)


def policy_privacy():
    body = page_head("Política de privacidade") + f'''<div class="container prose">
  <p>Esta política explica como o site da {e(NAME)} (CNPJ {e(SITE["cnpj"])}) trata dados pessoais, conforme a Lei Geral de Proteção de Dados (Lei nº 13.709/2018).</p>
  <h2>O que o site coleta</h2>
  <ul>
    <li>O site não tem cadastro, login nem formulários que enviem dados para os nossos servidores.</li>
    <li>O carrinho fica salvo apenas no seu navegador (armazenamento local) e pode ser apagado a qualquer momento limpando os dados do navegador ou usando "Limpar carrinho".</li>
    <li>O site não usa cookies de publicidade nem ferramentas de análise de acesso.</li>
  </ul>
  <h2>Quando você envia um pedido</h2>
  <p>Ao clicar para abrir o WhatsApp, a mensagem do pedido (produtos, quantidades e, se você informar, nome e observações) é aberta no seu aplicativo e só é enviada se você enviá-la. A partir daí, o tratamento ocorre no WhatsApp, que tem política de privacidade própria, e na nossa conversa de atendimento, para atender o seu pedido.</p>
  <h2>Serviços de terceiros</h2>
  <p>As fontes de texto do site são carregadas do Google Fonts, o que pode expor o seu endereço IP ao Google. Os links de contato abrem o WhatsApp.</p>
  <h2>Seus direitos</h2>
  <p>Você pode solicitar acesso, correção ou eliminação dos dados que tenhamos de você, entre outros direitos previstos no art. 18 da LGPD, falando com a nossa equipe pelo WhatsApp.</p>
  <p><a class="btn btn-wa" href="{wa_general()}">{ICON_WA} Falar no WhatsApp</a></p>
</div>'''
    return page("politica-de-privacidade.html", f"Política de privacidade | {NAME}",
                "Como a RK Country Shop trata dados pessoais: sem cadastro, carrinho salvo no navegador e pedidos enviados pelo WhatsApp.", body)


def terms():
    body = page_head("Termos de uso") + f'''<div class="container prose">
  <h2>Sobre o site</h2>
  <p>Este site apresenta os produtos da {e(NAME)} (CNPJ {e(SITE["cnpj"])}) e permite montar um pedido para envio pelo WhatsApp.</p>
  <h2>Pedidos</h2>
  <ul>
    <li>O carrinho gera uma solicitação de pedido. O pedido só é confirmado depois que o atendente conferir disponibilidade, valores, frete e forma de pagamento.</li>
    <li>Os preços mostrados no site podem ser alterados. O valor final é o confirmado na conversa de atendimento.</li>
    <li>O preço de atacado depende da quantidade mínima de cada categoria, informada no site, e é confirmado pelo atendente.</li>
  </ul>
  <h2>Imagens e informações</h2>
  <p>As fotos são ilustrativas e as cores podem variar conforme a tela do seu aparelho. Quando a foto mostra uma cor específica, isso é indicado na página do produto.</p>
  <h2>Propriedade intelectual</h2>
  <p>A marca, a logo, os textos e as imagens deste site pertencem à {e(NAME)} e não podem ser copiados sem autorização.</p>
  <h2>Direitos do consumidor</h2>
  <p>Estes termos não limitam os direitos garantidos pelo Código de Defesa do Consumidor. Veja a <a href="politica-de-trocas.html">política de trocas e devoluções</a>.</p>
</div>'''
    return page("termos-de-uso.html", f"Termos de uso | {NAME}", "Termos de uso do site da RK Country Shop.", body)


def not_found():
    body = '''<div class="container page-head pb-lg">
  <h1 class="page-title">Página não encontrada</h1>
  <p>O endereço que você acessou não existe ou foi alterado.</p>
  <p><a class="btn btn-primary" href="/index.html">Ir para o início</a> <a class="btn btn-outline" href="/catalogo.html">Ver catálogo</a></p>
</div>'''
    return page("404.html", f"Página não encontrada | {NAME}", "Página não encontrada.", body, noindex=True, prefix="/")


# ----------------------------------------------------------------- dados para o JavaScript
def js_data():
    prods = {}
    for p in PRODUCTS:
        im = first_img(p)
        prods[p["id"]] = {
            "id": p["id"], "nome": p["nome"], "categoria": p["categoria"],
            "precoVarejo": cents(p["precoVarejo"]),
            "precoAtacado": cents(p["precoAtacado"]) if p.get("precoAtacado") is not None else None,
            "precoPromocional": cents(p["precoPromocional"]) if p.get("precoPromocional") else None,
            "cores": p["cores"], "pedeTamanho": bool(p["pedeTamanho"]), "rotuloTamanho": p.get("rotuloTamanho", ""),
            "img": img_path(im, sorted(im["larguras"])[0]) if im else None,
            "url": f"produtos/{p['id']}.html",
        }
    data = {
        "site": {"nome": NAME, "atacado": {"inclusivo": bool(SITE["atacado"]["inclusivo"])},
                 "atendentes": [{"id": a["id"], "rotulo": a["rotulo"], "telefone": a["telefone"], "exibicao": a["exibicao"]} for a in ATT]},
        "categorias": {c["id"]: {"nome": c["nome"], "min": c["atacadoMin"], "unidade": c["unidade"]} for c in SITE["categorias"]},
        "produtos": prods,
        "ordem": [p["id"] for p in PRODUCTS],
    }
    txt = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return "/* Gerado por build.py a partir de data/*.json. Não edite este arquivo à mão. */\nwindow.RK_DATA=" + txt + ";\n"


def main():
    global SITE_URL
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default=SITE.get("siteUrl", ""), help="ex.: https://www.seudominio.com.br (sem barra no final)")
    a = ap.parse_args()
    SITE_URL = a.site_url.rstrip("/")

    pages = {"index.html": home(), "catalogo.html": catalog(), "carrinho.html": cart(), "sobre.html": about(),
             "atendimento.html": service(), "faq.html": faq(), "politica-de-trocas.html": policy_trocas(),
             "politica-de-privacidade.html": policy_privacy(), "termos-de-uso.html": terms(), "404.html": not_found()}
    for c in SITE["categorias"]:
        pages[f"categorias/{c['id']}.html"] = category(c)
    for p in PRODUCTS:
        pages[f"produtos/{p['id']}.html"] = product(p)
    for path, content in pages.items():
        write(path, content)
    write("assets/js/products-data.js", js_data())

    # robots, sitemap e cabeçalhos de segurança
    indexable = [p for p in pages if p not in ("404.html", "carrinho.html")]
    if SITE_URL:
        today = datetime.date.today().isoformat()
        urls = "".join(f"  <url><loc>{e(abs_url(p))}</loc><lastmod>{today}</lastmod></url>\n" for p in sorted(indexable))
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
        write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /carrinho.html\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    else:
        sm = os.path.join(BASE, "sitemap.xml")
        if os.path.exists(sm):
            os.remove(sm)
        write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /carrinho.html\n")
    write("_headers", "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
                      "  X-Frame-Options: DENY\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
                      "/assets/*\n  Cache-Control: public, max-age=604800\n")
    print(f"OK: {len(pages)} páginas geradas. SITE_URL={'(não definido)' if not SITE_URL else SITE_URL}")


if __name__ == "__main__":
    main()
