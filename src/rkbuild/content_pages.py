"""Páginas de apresentação e conversão: RK Accessory (mentoria), Grupo VIP e Método RK.

Cada página lê o seu próprio data/<área>/content.json. Seção preenchida vira seção completa;
seção vazia vira um cartão "Em breve", agrupado em um único painel. Nenhum texto é inventado.
"""
from .core import AREAS, ATT, ICONS, e, load_json, page, pretty_name, wa_to

SOON_TEXT = "Estas seções serão preenchidas com as informações oficiais assim que forem divulgadas."


def _cta_href(c):
    if c.get("linkAcesso"):
        return c["linkAcesso"]
    return wa_to(c.get("atendente", "principal"), c["mensagemWhatsapp"])


def _hero(c, secondary):
    h = c["hero"]
    sec = f'<a class="btn btn-outline" href="{secondary[1]}">{e(secondary[0])}</a>' if secondary else ""
    return f'''<section class="landing-hero">
  <div class="container">
    <span class="pill">{e(c["etiqueta"])}</span>
    <h1>{e(h["titulo"])}</h1>
    <p class="lead">{e(h["texto"])}</p>
    <div class="btn-row"><a class="btn btn-primary" href="{_cta_href(c)}">{ICONS["wa"]} {e(h["cta"])}</a>{sec}</div>
  </div>
</section>'''


def _section(sid, eyebrow, title, inner, sub=None, band=False):
    subtxt = f"<p>{e(sub)}</p>" if sub else ""
    cls = "section band" if band else "section"
    return (f'<section class="{cls}" id="{sid}"><div class="container"><div class="section-head"><div><p class="eyebrow">{e(eyebrow)}</p>'
            f'<h2>{e(title)}</h2>{subtxt}</div></div>{inner}</div></section>')


def _panel_big(titulo, paragrafos):
    ps = "".join(f"<p>{e(x)}</p>" for x in paragrafos)
    return f'<div class="panel feature-lg"><h2>{e(titulo)}</h2>{ps}</div>'


def _cards(items, icon="check"):
    cards = "".join(f'<div class="panel"><span class="ico">{ICONS[icon]}</span><h3>{e(i["titulo"])}</h3><p>{e(i["texto"])}</p></div>' for i in items)
    return f'<div class="panel-grid">{cards}</div>'


def _numbered(items):
    li = "".join(f'<li><h3>{e(i["titulo"])}</h3><p>{e(i["texto"])}</p></li>' for i in items)
    return f'<ol class="num-steps">{li}</ol>'


def _quotes(items):
    q = "".join(f'<figure class="quote-card"><blockquote><p>“{e(i["texto"])}”</p></blockquote><figcaption><cite>{e(i["nome"])}</cite></figcaption></figure>' for i in items)
    return f'<div class="panel-grid">{q}</div>'


def _faq(items):
    d = "".join(f'<details><summary>{e(f["q"])}</summary><div class="answer"><p>{e(f["a"])}</p></div></details>' for f in items)
    return f'<div class="faq">{d}</div>'


def _soon_grid(titles):
    """Um único painel com todas as seções ainda sem conteúdo (em vez de várias caixas vazias)."""
    cards = "".join(f'<div class="soon"><span class="badge">Em breve</span><h3>{e(t)}</h3></div>' for t in titles)
    return (f'<section class="section tight" id="em-breve"><div class="container"><div class="section-head"><div><p class="eyebrow">Em preparação</p>'
            f'<h2>O que vem por aí nesta página</h2><p>{SOON_TEXT}</p></div></div>'
            f'<div class="soon-grid">{cards}</div></div></section>')


def _cta_final(c):
    f = c["ctaFinal"]
    return (f'<section class="section" id="contato"><div class="container"><div class="cta-panel"><div><h2>{e(f["titulo"])}</h2><p>{e(f["texto"])}</p></div>'
            f'<a class="btn btn-primary" href="{_cta_href(c)}">{ICONS["wa"]} {e(f["botao"])}</a></div></div></section>')


def _also(current_id, ids):
    links = "".join(f'<a href="../{AREAS[i]["pasta"]}/index.html"><strong>{e(pretty_name(AREAS[i]["nome"]))}</strong><span>{e(AREAS[i]["descricao"])}</span></a>'
                    for i in ids if i != current_id)
    return (f'<section class="section tight"><div class="container"><div class="section-head"><div><p class="eyebrow">RK Group</p><h2>Conheça também</h2></div></div>'
            f'<div class="also">{links}</div></div></section>')


def _ctx(area_id, c, nav):
    return {"kind": "area", "area": AREAS[area_id], "nav": nav, "current": None, "shop": False, "cta": _cta_href(c)}


def _page(area_id, c, body, nav, title, desc):
    return page(f"{area_id}/index.html", title, desc, body, _ctx(area_id, c, nav), "accessory")


# ------------------------------------------------------------------ RK Accessory
def accessory():
    c = load_json("data/rk-accessory/content.json")
    parts, soon = [_hero(c, ("Como funciona", "#como-funciona"))], []
    nav = []
    if c.get("posicionamento"):
        p = c["posicionamento"]
        parts.append(f'<section class="section" id="posicionamento"><div class="container">{_panel_big(p["titulo"], p.get("paragrafos", []))}</div></section>')
        nav.append(("posicionamento", "Posicionamento", "#posicionamento"))
    else:
        soon.append("Posicionamento")
    if c.get("proposta"):
        p = c["proposta"]
        parts.append(f'<section class="section band" id="proposta"><div class="container">{_panel_big(p["titulo"], p.get("paragrafos", []))}</div></section>')
        nav.append(("proposta", "Proposta", "#proposta"))
    else:
        soon.append("Proposta da mentoria")
    if c.get("beneficios"):
        parts.append(_section("beneficios", "Benefícios", "Benefícios da mentoria", _cards(c["beneficios"])))
        nav.append(("beneficios", "Benefícios", "#beneficios"))
    else:
        soon.append("Benefícios")
    if c.get("depoimentos"):
        parts.append(_section("depoimentos", "Depoimentos", "Quem já participou", _quotes(c["depoimentos"]), band=True))
        nav.append(("depoimentos", "Depoimentos", "#depoimentos"))
    else:
        soon.append("Depoimentos")
    if soon:
        parts.insert(1, _soon_grid(soon))
    parts.append(_section("como-funciona", "Passo a passo", "Como funciona", _numbered(c["comoFunciona"]), "Do primeiro contato à decisão.", band=True))
    nav.append(("como-funciona", "Como funciona", "#como-funciona"))
    if c.get("faq"):
        parts.append(f'<section class="section" id="faq"><div class="container narrow"><div class="section-head"><div><p class="eyebrow">Dúvidas</p><h2>Perguntas frequentes</h2></div></div>{_faq(c["faq"])}</div></section>')
        nav.append(("faq", "Perguntas", "#faq"))
    parts.append(_cta_final(c))
    parts.append(_also("rk-accessory", ["grupo-vip", "metodo-rk", "rk-country", "rk-drop"]))
    return _page("rk-accessory", c, "\n".join(parts), nav, "RK Accessory | Mentoria e assessoria",
                 "Conheça a proposta de mentoria e assessoria da RK Accessory e fale com a equipe pelo WhatsApp.")


# ------------------------------------------------------------------ Grupo VIP
def vip():
    c = load_json("data/grupo-vip/content.json")
    parts, soon, nav = [_hero(c, ("Conhecer a comunidade", "#apresentacao"))], [], []
    if c.get("apresentacao"):
        a = c["apresentacao"]
        parts.append(f'<section class="section" id="apresentacao"><div class="container">{_panel_big(a["titulo"], a.get("paragrafos", []))}</div></section>')
        nav.append(("apresentacao", "Apresentação", "#apresentacao"))
    if c.get("beneficios"):
        parts.append(_section("beneficios", "Benefícios", "Benefícios do Grupo VIP", _cards(c["beneficios"], "star")))
        nav.append(("beneficios", "Benefícios", "#beneficios"))
    else:
        soon.append("Benefícios")
    if c.get("oQueEncontrara"):
        parts.append(_section("conteudo", "Dentro do grupo", "O que você encontrará", _cards(c["oQueEncontrara"], "users"), band=True))
        nav.append(("conteudo", "O que encontrará", "#conteudo"))
    else:
        soon.append("O que você encontrará")
    if c.get("exclusividade"):
        x = c["exclusividade"]
        parts.append(f'<section class="section band" id="exclusividade"><div class="container">{_panel_big(x["titulo"], [x["texto"]])}</div></section>')
        nav.append(("exclusividade", "Exclusividade", "#exclusividade"))
    if soon:
        parts.insert(2 if c.get("apresentacao") else 1, _soon_grid(soon))
    parts.append(_cta_final(c))
    parts.append(_also("grupo-vip", ["rk-accessory", "metodo-rk", "rk-country", "rk-drop"]))
    return _page("grupo-vip", c, "\n".join(parts), nav, "Grupo VIP | RK Accessory",
                 "Grupo VIP da RK Accessory: uma comunidade exclusiva. Saiba como participar.")


# ------------------------------------------------------------------ Método RK
def metodo():
    c = load_json("data/metodo-rk/content.json")
    parts, soon, nav = [_hero(c, ("Falar com a equipe", "#contato"))], [], []

    def block(key, sid, eyebrow, title, label, renderer, band=False):
        data = c.get(key)
        if data:
            parts.append(renderer(sid, eyebrow, title, data, band))
            nav.append((sid, label, f"#{sid}"))
        else:
            soon.append(title)

    block("introducao", "introducao", "Introdução", "Introdução", "Introdução",
          lambda sid, ey, t, d, b: f'<section class="section" id="{sid}"><div class="container">{_panel_big(d["titulo"], d.get("paragrafos", []))}</div></section>')
    block("conceito", "conceito", "Conceito", "Conceito do método", "Conceito",
          lambda sid, ey, t, d, b: f'<section class="section band" id="{sid}"><div class="container">{_panel_big(d["titulo"], d.get("paragrafos", []))}</div></section>')
    block("etapas", "etapas", "Etapas", "Etapas do método", "Etapas", lambda sid, ey, t, d, b: _section(sid, ey, t, _numbered(d), band=b))
    block("diferenciais", "diferenciais", "Diferenciais", "Diferenciais", "Diferenciais", lambda sid, ey, t, d, b: _section(sid, ey, t, _cards(d, "star"), band=b), True)
    block("beneficios", "beneficios", "Benefícios", "Benefícios", "Benefícios", lambda sid, ey, t, d, b: _section(sid, ey, t, _cards(d), band=b))
    block("materiais", "materiais", "Materiais", "Materiais visuais", "Materiais", lambda sid, ey, t, d, b: _section(sid, ey, t, _cards(d, "target"), band=b), True)
    if soon:
        parts.insert(1, _soon_grid(soon))
    parts.append(_cta_final(c))
    parts.append(_also("metodo-rk", ["rk-accessory", "grupo-vip", "rk-country", "rk-drop"]))
    return _page("metodo-rk", c, "\n".join(parts), nav, "Método RK | RK Group",
                 "Conheça o Método RK e a sua proposta. Fale com a equipe pelo WhatsApp.")


def build_all():
    return {"rk-accessory/index.html": accessory(), "grupo-vip/index.html": vip(), "metodo-rk/index.html": metodo()}
