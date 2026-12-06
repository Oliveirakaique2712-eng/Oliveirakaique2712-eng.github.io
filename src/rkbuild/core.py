"""Núcleo do gerador do RK Group: dados, utilitários, estrutura de página, cabeçalho e rodapé."""
import datetime
import html
import json
import os
import re
import unicodedata
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
YEAR = datetime.date.today().year
STATE = {"site_url": ""}

THEME_CSS = {                      # tema -> arquivos de src/css agrupados em um único CSS por página
    "group": ["base", "components", "theme-group"],
    "drop": ["base", "components", "theme-drop"],
    "country": ["base", "components", "theme-country"],
    "accessory": ["base", "components", "theme-accessory"],
}


# ------------------------------------------------------------------ utilitários
def e(s):
    return html.escape(str(s), quote=True)


def load_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def write(rel, content):
    full = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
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


def short(txt, n=155):
    txt = " ".join(str(txt).split())
    if len(txt) <= n:
        return txt
    return txt[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:.-") + "…"


def abs_url(path):
    base = STATE["site_url"]
    if not base:
        return None
    return base + "/" + ("" if path == "index.html" else path)


def pretty_name(nome):
    """'RK DROP' -> 'RK Drop'; 'GRUPO VIP' -> 'Grupo VIP'; 'MÉTODO RK' -> 'Método RK'."""
    return " ".join(w if w in ("RK", "VIP") else w.capitalize() for w in nome.split())


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


# ------------------------------------------------------------------ dados do grupo
GROUP = load_json("data/group.json")
AREAS = {a["id"]: a for a in GROUP["areas"]}
ATT = {a["id"]: a for a in GROUP["atendentes"]}
ATT_LIST = GROUP["atendentes"]


def wa_url(phone, text):
    return "https://wa.me/" + phone + "?text=" + quote(text, safe="")


def wa_to(att_id, text):
    return wa_url(ATT[att_id]["telefone"], text)


def wa_hello(att_id="principal", area=None):
    suffix = f" na área {area}" if area else ""
    return wa_to(att_id, f"Olá! Vim pelo site do {GROUP['nome'].title().replace('Rk', 'RK')}{suffix} e gostaria de atendimento.")


# ------------------------------------------------------------------ ícones
def _svg(inner, fill="none", stroke=True):
    s = ' stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"' if stroke else ""
    return f'<svg viewBox="0 0 24 24" fill="{fill}"{s} aria-hidden="true" focusable="false">{inner}</svg>'


ICONS = {
    "cube": _svg('<path d="M12 3 4 7.5v9L12 21l8-4.5v-9L12 3Z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/>'),
    "star": _svg('<path d="m12 3 2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.5 6.6 19.5l1.2-6L3.3 9.3l6.1-.7L12 3Z"/>'),
    "cap": _svg('<path d="M2 9.5 12 5l10 4.5-10 4.5L2 9.5Z"/><path d="M6 11.5V16c0 1.2 2.7 2.5 6 2.5s6-1.3 6-2.5v-4.5"/>'),
    "users": _svg('<circle cx="9" cy="8" r="3.2"/><path d="M3 19c0-3 2.7-5 6-5s6 2 6 5"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.5 0 4.5 1.6 4.5 4"/>'),
    "target": _svg('<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r=".8" fill="currentColor"/>'),
    "arrow": _svg('<path d="M7 17 17 7M9 7h8v8"/>'),
    "check": _svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),
    "cart": _svg('<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6"/>'),
    "search": _svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>'),
    "menu": _svg('<path d="M4 7h16M4 12h16M4 17h16"/>'),
    "wa": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M17.5 14.4c-.3-.1-1.7-.8-2-1-.3-.1-.5-.1-.6.1-.2.3-.7 1-.9 1.2-.1.2-.3.2-.6.1-.3-.1-1.2-.5-2.3-1.5-.9-.8-1.4-1.7-1.6-2-.1-.3 0-.4.1-.6l.4-.5c.1-.1.2-.3.2-.4.1-.2 0-.3 0-.5-.1-.1-.6-1.5-.8-2-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.3-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3 4.8 4.3.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.5-.1 1.7-.7 1.9-1.4.2-.6.2-1.1.2-1.3-.1-.1-.3-.2-.5-.3z"/><path d="M12 2C6.5 2 2 6.5 2 12c0 1.8.5 3.5 1.4 5L2 22l5.2-1.4C8.6 21.5 10.3 22 12 22c5.5 0 10-4.5 10-10S17.5 2 12 2zm0 18c-1.6 0-3.1-.4-4.4-1.2l-.3-.2-3.1.8.8-3-.2-.3C4 15.1 3.6 13.6 3.6 12c0-4.6 3.8-8.4 8.4-8.4s8.4 3.8 8.4 8.4-3.8 8.4-8.4 8.4z"/></svg>',
}


# ------------------------------------------------------------------ logo
def logo_meta():
    try:
        return load_json("assets/img/brand/logo-meta.json")
    except (OSError, ValueError):
        return {"oficial": False}


def logo_html(prefix, big=False):
    """Logo oficial do RK Group, se já foi enviada; senão, marca PROVISÓRIA em texto."""
    m = logo_meta()
    if m.get("oficial"):
        h = 120 if big else 56
        w = round(h * m.get("ratio", 1))
        shown = 72 if big else 36
        return (f'<img src="{prefix}assets/img/brand/logo-{h}.webp" width="{round(shown * m.get("ratio", 1))}" '
                f'height="{shown}" alt="" decoding="async">')
    return '<span class="rk-mark" aria-hidden="true">RK</span>'


# ------------------------------------------------------------------ cabeçalho e rodapé
def brand_name_html():
    """Nome ao lado da logo. Se a logo oficial já traz o nome escrito (logoIncluiNome), fica só para leitores de tela."""
    cls = "brand-name"
    if logo_meta().get("oficial") and GROUP.get("logoIncluiNome"):
        cls += " visually-hidden"
    return f'<span class="{cls}">{e(GROUP["nome"])}</span>'


def area_links(prefix, only_other=None):
    return [(a, f"{prefix}{a['pasta']}/index.html") for a in GROUP["areas"] if a["id"] != only_other]


def header(prefix, ctx):
    """ctx: kind ('group'|'area'), area (dict|None), nav [(key,label,href)], current, shop, cart_href, search_action, cta (url|None)."""
    kind = ctx.get("kind", "area")
    area = ctx.get("area")
    nav = ctx.get("nav", [])
    links = []
    for key, label, href in nav:
        cur = ' aria-current="page"' if key == ctx.get("current") else ""
        links.append(f'<a class="nav-link" href="{href}"{cur}>{e(label)}</a>')

    areas_desktop = areas_mobile = ""
    if kind == "area":
        items = "".join(
            f'<a href="{href}">{e(pretty_name(a["nome"]))}<small>{e(a["descricao"])}</small></a>'
            for a, href in area_links(prefix, only_other=area["id"] if area else None))
        areas_desktop = f'<details class="nav-areas"><summary>Áreas RK</summary><div class="areas-menu">{items}</div></details>'
        mob = "".join(f'<li><a href="{href}">{e(pretty_name(a["nome"]))}</a></li>' for a, href in area_links(prefix, only_other=area["id"] if area else None))
        areas_mobile = f'<div class="nav-areas-m"><h2>Outras áreas do RK Group</h2><ul>{mob}</ul></div>'

    search = ""
    if ctx.get("shop"):
        search = (f'<form class="nav-search" role="search" action="{ctx["search_action"]}" method="get">'
                  f'<label class="visually-hidden" for="nav-q">Buscar produtos</label>'
                  f'<input id="nav-q" type="search" name="q" placeholder="Buscar produtos" maxlength="80" autocomplete="off">'
                  f'<button type="submit" aria-label="Buscar">{ICONS["search"]}</button></form>')

    cta = ""
    if ctx.get("cta"):
        cta = f'<a class="btn btn-wa nav-wa" href="{ctx["cta"]}">{ICONS["wa"]} Falar no WhatsApp</a>'

    cart = ""
    if ctx.get("shop"):
        cart = (f'<a class="cart-link" data-cart-link href="{ctx["cart_href"]}" aria-label="Carrinho, 0 itens">{ICONS["cart"]}'
                f'<span class="cart-count" data-cart-count hidden>0</span></a>')

    area_label = f'<span class="area-name">{e(area["nome"])}</span>' if area else ""
    return f'''<header class="site-header" id="topo">
  <div class="container header-row{" has-area" if area else ""}">
    <a class="brand" href="{prefix}index.html" aria-label="{e(GROUP["nome"])} — central de negócios">{logo_html(prefix)}{brand_name_html()}</a>
    {area_label}
    <nav class="main-nav" id="menu" aria-label="Principal">
      <button type="button" class="nav-close" aria-label="Fechar menu">&times;</button>
      {"".join(links)}
      {areas_desktop}
      {search}
      {areas_mobile}
      {cta}
    </nav>
    <div class="header-actions">
      {cart}
      <button type="button" class="menu-toggle" aria-expanded="false" aria-controls="menu" aria-label="Abrir menu">{ICONS["menu"]}</button>
    </div>
  </div>
  <div class="nav-backdrop"></div>
</header>'''


def footer(prefix, area_id=None):
    areas = "".join(f'<li><a href="{href}">{e(pretty_name(a["nome"]))}</a></li>' for a, href in area_links(prefix))
    att = "".join(f'<li><a href="{wa_hello(a["id"])}">{e(a["rotulo"])}: {e(a["exibicao"])}</a></li>' for a in ATT_LIST)
    extra = []
    for key in ("razaoSocial", "endereco"):
        if GROUP.get(key):
            extra.append(f"<span>{e(GROUP[key])}</span>")
    if GROUP.get("email"):
        extra.append(f'<span><a href="mailto:{e(GROUP["email"])}">{e(GROUP["email"])}</a></span>')
    if GROUP.get("instagram"):
        extra.append(f'<span><a href="{e(GROUP["instagram"])}" rel="noopener">Instagram</a></span>')
    # CNPJ: cada loja mostra só o seu. As páginas do grupo mostram todos, com o nome da loja.
    cnpjs = []
    if area_id in ("rk-drop", "rk-country"):
        b = load_json(f"data/{area_id}/brand.json")
        if b.get("cnpj"):
            cnpjs.append(f"CNPJ {b['cnpj']}")
    elif area_id is None:
        if GROUP.get("cnpj"):
            cnpjs.append(f"CNPJ {GROUP['cnpj']}")
        for pasta in ("rk-drop", "rk-country"):
            b = load_json(f"data/{pasta}/brand.json")
            if b.get("cnpj"):
                cnpjs.append(f"{b['nome']}: CNPJ {b['cnpj']}")
    cnpj_html = "".join(f"<span>{e(c)}</span>" for c in cnpjs)
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="{prefix}index.html" aria-label="{e(GROUP["nome"])}">{logo_html(prefix)}{brand_name_html()}</a>
        <p>{e(GROUP["apresentacao"])}</p>
      </div>
      <div class="footer-col"><h2>Áreas</h2><ul>{areas}</ul></div>
      <div class="footer-col"><h2>Atendimento</h2><ul>{att}</ul></div>
      <div class="footer-col"><h2>Institucional</h2><ul>
        <li><a href="{prefix}sobre.html">Sobre o RK Group</a></li>
        <li><a href="{prefix}politica-de-trocas.html">Trocas e devoluções</a></li>
        <li><a href="{prefix}politica-de-privacidade.html">Política de privacidade</a></li>
        <li><a href="{prefix}termos-de-uso.html">Termos de uso</a></li>
      </ul></div>
    </div>
    <div class="footer-bottom">
      <span>&copy; {YEAR} {e(GROUP["nome"])}. Todos os direitos reservados.</span>
      {cnpj_html}{"".join(extra)}
    </div>
  </div>
</footer>'''


def ld_script(obj):
    txt = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{txt}</script>'


def page(path, title, desc, body, ctx, theme, jsonld=None, noindex=False, prefix=None, body_class="", data_js=None):
    """Monta uma página completa. 'path' é o arquivo de saída relativo à raiz do site."""
    if prefix is None:
        prefix = "../" * path.count("/")
    desc = short(desc)
    canon = abs_url(path)
    og = []
    if canon:
        og += [f'<link rel="canonical" href="{e(canon)}">', f'<meta property="og:url" content="{e(canon)}">',
               f'<meta property="og:image" content="{e(STATE["site_url"])}/assets/img/brand/og-image.jpg">',
               '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">']
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    ld = "".join(ld_script(o) for o in (jsonld or []))
    fams = "family=Inter:wght@400;500;600;700&amp;family=Sora:wght@600;700"
    if theme == "country":
        fams += "&amp;family=Playfair+Display:wght@700"
    data = ""
    if data_js:
        data = (f'<script src="{prefix}{data_js}" defer></script>\n<script src="{prefix}assets/js/cart-core.js" defer></script>\n')
    cls = f"theme-{theme}" + (f" {body_class}" if body_class else "")
    return f'''<!DOCTYPE html>
<html lang="pt-BR" data-root="{prefix}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#050914">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(GROUP["nome"])}">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
{chr(10).join(og)}
<link rel="icon" type="image/png" sizes="32x32" href="{prefix}assets/img/brand/favicon-32.png">
<link rel="apple-touch-icon" href="{prefix}assets/img/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fams}&amp;display=swap">
<link rel="stylesheet" href="{prefix}assets/css/{theme}.css">
<noscript><style>.main-nav{{position:static!important;transform:none!important;visibility:visible!important;height:auto!important;width:auto!important;padding:8px 20px!important;flex-wrap:wrap;box-shadow:none!important}}.menu-toggle,.nav-close,.nav-backdrop{{display:none!important}}</style></noscript>
{ld}
</head>
<body class="{cls}">
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
{header(prefix, ctx)}
<main id="conteudo">
{body}
</main>
{footer(prefix, ctx["area"]["id"] if ctx.get("area") else None)}
<a class="wa-float" href="{wa_hello()}" aria-label="Falar no WhatsApp com o {e(GROUP["nome"])}">{ICONS["wa"]}</a>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
{data}<script src="{prefix}assets/js/app.js" defer></script>
</body>
</html>
'''
