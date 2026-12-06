"""Lojas do RK Group (RK Drop e RK Country).

Um único motor, duas experiências: o tema (drop/country) escolhe o layout, os cards e a ênfase de
preço. Cada loja tem catálogo, carrinho, imagens e dados próprios — nada é compartilhado entre elas.
"""
import json

from .core import (ATT, ATT_LIST, AREAS, GROUP, ICONS, STATE, abs_url, brl, cents, e, exists, load_json,
                   page, slug, strip_accents, wa_to, write)


class Store:
    def __init__(self, brand_id):
        self.id = brand_id
        self.brand = load_json(f"data/{brand_id}/brand.json")
        self.theme = self.brand["tema"]
        self.name = self.brand["nome"]
        self.area = AREAS[brand_id]
        self.att = self.brand.get("atendente", "principal")
        self.cats = {c["id"]: c for c in self.brand["categorias"]}
        self.inclusive = bool(self.brand["atacado"]["inclusivo"])
        raw = load_json(f"data/{brand_id}/products.json")
        self.products = [p for p in raw if p.get("ativo")]
        self.by_id = {p["id"]: p for p in self.products}
        self.validate()

    # ------------------------------------------------------------ validação
    def validate(self):
        for p in self.products:
            if p["categoria"] not in self.cats:
                raise SystemExit(f"[{self.id}] produto '{p['id']}' usa categoria inexistente '{p['categoria']}'")
            for other in p.get("combinaCom", []):
                if other not in self.by_id:
                    raise SystemExit(f"[{self.id}] '{p['id']}' sugere '{other}', que não pertence a esta marca")
            for im in p.get("imagens", []):
                for w in im["larguras"]:
                    if not exists(self.img_rel(im, w)):
                        raise SystemExit(f"[{self.id}] imagem ausente: {self.img_rel(im, w)}")

    # ------------------------------------------------------------ caminhos
    def img_rel(self, im, w):
        return f"assets/img/{self.id}/{im['arquivo']}-{w}.webp"

    def wh_phrase(self, cat):
        pref = "a partir de" if self.inclusive else "acima de"
        return f"{pref} {cat['atacadoMin']} {cat['unidade']}"

    def eff(self, p):
        promo = p.get("precoPromocional")
        return promo if (promo and promo < p["precoVarejo"]) else p["precoVarejo"]

    def sort_price(self, p):
        """Preço usado nos filtros/ordenação: atacado na RK Drop, varejo na RK Country."""
        if self.theme == "drop" and p.get("precoAtacado") is not None:
            return p["precoAtacado"]
        return self.eff(p)

    def hello(self, text=None):
        return wa_to(self.att, text or f"Olá! Vim pelo site do RK Group e gostaria de atendimento na {self.name}.")

    def out(self, rel):
        return f"{self.id}/{rel}"

    def ctx(self, L, current):
        nav = [("catalogo", "Catálogo", L + "catalogo.html")]
        nav += [(c["id"], c["nome"], f"{L}categorias/{c['id']}.html") for c in self.brand["categorias"]]
        nav += [("contato", "Contato", L + "index.html#contato")]
        return {"kind": "area", "area": self.area, "nav": nav, "current": current, "shop": True,
                "cart_href": L + "carrinho.html", "search_action": L + "catalogo.html", "cta": self.hello()}

    def page(self, rel, title, desc, body, current=None, jsonld=None, noindex=False, body_class=""):
        L = "../" * rel.count("/")
        return page(self.out(rel), title, desc, body, self.ctx(L, current), self.theme, jsonld=jsonld,
                    noindex=noindex, body_class=body_class, data_js=f"assets/js/data-{self.id}.js")

    # ------------------------------------------------------------ peças reutilizáveis
    def img(self, im, R, sizes, eager=False, alt=None, main=False, cls=""):
        ws = sorted(im["larguras"])
        big = ws[-1]
        src = R + self.img_rel(im, big)
        srcset = ""
        if len(ws) > 1:
            srcset = ' srcset="' + ", ".join(f"{R}{self.img_rel(im, w)} {w}w" for w in ws) + f'" sizes="{e(sizes)}"'
        load = ' fetchpriority="high"' if eager else ' loading="lazy"'
        mark = (" data-main-img" if main else "") + (f' class="{cls}"' if cls else "")
        return (f'<img src="{src}"{srcset} width="{big}" height="{round(big * 5 / 4)}" '
                f'alt="{e(alt if alt is not None else im["alt"])}"{load} decoding="async"{mark}>')

    def placeholder(self):
        return '<div class="ph"><span class="rk-mark" aria-hidden="true">RK</span><span>Foto em breve</span></div>'

    def swatches(self, p):
        seen, out = set(), []
        for c in p["cores"]:
            s = slug(c)
            if s not in seen:
                seen.add(s)
                out.append(f'<span class="sw sw-{s}" title="{e(c)}"></span>')
        if not out:
            return ""
        return f'<div class="swatches" role="img" aria-label="Cores: {e(", ".join(p["cores"]))}">{"".join(out)}</div>'

    @staticmethod
    def color_tokens(nome):
        toks = [slug(nome)]
        if "/" in nome:
            toks += [slug(x) for x in nome.split("/")]
        return toks

    def card(self, p, L, R, order, eager=False):
        cat = self.cats[p["categoria"]]
        im = p["imagens"][0] if p.get("imagens") else None
        media = self.img(im, R, "(max-width:700px) 50vw, (max-width:1000px) 33vw, 270px", eager=eager) if im else self.placeholder()
        toks = []
        for c in p["cores"]:
            toks += self.color_tokens(c)
        flags = [k for k in ("destaque", "maisVendido", "novidade") if p.get(k)]
        busca = strip_accents(" ".join([p["nome"], cat["nome"], p["descricaoCurta"], " ".join(p["cores"])]).lower())
        href = f"{L}produtos/{p['id']}.html"
        wh = self.wh_phrase(cat)
        if self.theme == "drop" and p.get("precoAtacado") is not None:
            badge = f'<span class="drop-badge">{e(wh)}</span>'
            prices = (f'<div class="tier main"><span>Atacado<small>por unidade</small></span><strong>{brl(p["precoAtacado"])}</strong></div>'
                      f'<div class="tier"><span>Varejo</span><strong>{brl(self.eff(p))}</strong></div>')
            cls = "card supply-card"
        else:
            badge = ""
            prices = f'<p class="price">{brl(self.eff(p))} <small>varejo</small></p>'
            if p.get("precoAtacado") is not None:
                prices += f'<p class="price-note">Atacado: {brl(p["precoAtacado"])} {e(wh)}</p>'
            cls = "card"
        return f'''<article class="{cls}" data-card data-id="{e(p["id"])}" data-cat="{e(p["categoria"])}" data-price="{cents(self.sort_price(p))}" data-order="{order}" data-nome="{e(strip_accents(p["nome"]).lower())}" data-cores="{e(" ".join(dict.fromkeys(toks)))}" data-flags="{" ".join(flags)}" data-busca="{e(busca)}">
  <div class="card-media">{badge}{media}</div>
  <div class="card-body">
    <p class="card-cat">{e(cat["nome"])}</p>
    <h3 class="card-title"><a href="{href}">{e(p["nome"])}</a></h3>
    <p class="card-desc">{e(p["descricaoCurta"])}</p>
    {prices}
    {self.swatches(p)}
  </div>
</article>'''

    def grid(self, prods, L, R, eager_first=0, cols=""):
        cards = "\n".join(self.card(p, L, R, i, eager=i < eager_first) for i, p in enumerate(prods))
        return f'<div class="grid {cols}" data-grid>{cards}</div>'

    def catalog_block(self, prods, L, R, lock_cat=None):
        colors, seen = [], set()
        for p in prods:
            for c in p["cores"]:
                for part in [x.strip() for x in c.split("/")]:
                    if slug(part) not in seen:
                        seen.add(slug(part))
                        colors.append(part)
        color_html = "".join(
            f'<label><input type="checkbox" name="f-cor" value="{slug(c)}"><span class="sw sw-{slug(c)}"></span>{e(c)}</label>'
            for c in colors)
        cat_select = ""
        if not lock_cat:
            opts = "".join(f'<option value="{c["id"]}">{e(c["nome"])}</option>' for c in self.brand["categorias"])
            cat_select = f'<div class="field"><label for="f-cat">Categoria</label><select id="f-cat"><option value="">Todas</option>{opts}</select></div>'
        flag_defs = [("destaque", "Destaques"), ("maisVendido", "Mais vendidos"), ("novidade", "Novidades")]
        chips = "".join(f'<button type="button" class="chip-btn" data-flag="{k}" aria-pressed="false">{lbl}</button>'
                        for k, lbl in flag_defs if any(p.get(k) for p in prods))
        chips_html = f'<div class="flag-chips" role="group" aria-label="Atalhos">{chips}</div>' if chips else ""
        lock_attr = f' data-lock-cat="{lock_cat}"' if lock_cat else ""
        price_label = "Preço de atacado (R$)" if self.theme == "drop" else "Preço (R$)"
        return f'''<div data-catalog{lock_attr}>
  <form class="filters" role="search" aria-label="Buscar e filtrar produtos" action="{L}catalogo.html" method="get">
    <div class="filter-top">
      <div class="field"><label for="f-q">Buscar produto</label><input id="f-q" type="search" maxlength="80" autocomplete="off" placeholder="Ex.: cinto, moletom, botina"></div>
      {cat_select}
      <div class="field"><label for="f-sort">Ordenar por</label>
        <select id="f-sort"><option value="relevancia">Relevância</option><option value="menor">Menor preço</option><option value="maior">Maior preço</option><option value="nome">Nome (A–Z)</option></select></div>
    </div>
    <details class="filter-panel" open>
      <summary>Mais filtros: preço e cor</summary>
      <div class="filter-body">
        <fieldset class="field"><legend>{price_label}</legend>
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
  {self.grid(prods, L, R)}
  <div class="empty" data-empty hidden><p>Nenhum produto encontrado com esses filtros.</p><button type="button" class="btn btn-outline" data-reset>Limpar filtros</button></div>
</div>'''

    def contact_panel(self, title="Fale com a nossa equipe", text=None):
        text = text or "Tire dúvidas, confirme disponibilidade, combine entrega e pagamento ou peça um orçamento."
        btns = "".join(
            f'<a class="btn btn-contact {"btn-wa" if i == 0 else "btn-outline"}" href="{self.hello_for(a["id"])}">{ICONS["wa"]}<span><small>{e(a["rotulo"])}</small><strong>{e(a["exibicao"])}</strong></span></a>'
            for i, a in enumerate(ATT_LIST))
        return (f'<section class="section" id="contato"><div class="container"><div class="cta-panel">'
                f'<div><h2>{e(title)}</h2><p>{e(text)}</p></div><div class="btn-row">{btns}</div></div></div></section>')

    def hello_for(self, att_id):
        return wa_to(att_id, f"Olá! Vim pelo site do RK Group e gostaria de atendimento na {self.name}.")

    def faq_section(self, title="Perguntas frequentes"):
        items = "".join(f'<details><summary>{e(f["q"])}</summary><div class="answer"><p>{e(f["a"])}</p></div></details>'
                        for f in self.brand.get("faq", []))
        if not items:
            return ""
        return (f'<section class="section band" id="faq"><div class="container narrow"><div class="section-head"><div><p class="eyebrow">Dúvidas</p>'
                f'<h2>{e(title)}</h2></div></div><div class="faq">{items}</div></div></section>')

    def steps_section(self, steps, title="Como comprar", sub="Do carrinho ao WhatsApp em poucos passos."):
        li = "".join(f"<li><h3>{e(t)}</h3><p>{e(d)}</p></li>" for t, d in steps)
        return (f'<section class="section"><div class="container"><div class="section-head"><div><p class="eyebrow">Passo a passo</p>'
                f'<h2>{e(title)}</h2><p>{e(sub)}</p></div></div><ol class="steps">{li}</ol></div></section>')

    # ------------------------------------------------------------ páginas
    def home(self):
        return self.home_drop() if self.theme == "drop" else self.home_country()

    def home_drop(self):
        L, R = "", "../"
        b = self.brand
        feats = [p for p in self.products if p.get("destaque")][:4]
        lowest = min(p["precoAtacado"] for p in self.products if p.get("precoAtacado") is not None)
        spec = "".join(f'<li><span>{e(c["nome"])}</span><span>{e(self.wh_phrase(c))}</span></li>' for c in b["categorias"])
        kpis = [(str(len(self.products)), "produtos no catálogo"), (str(len(self.cats)), "categorias"),
                (brl(lowest), "menor preço de atacado, por unidade"), ("WhatsApp", "pedido finalizado com a equipe")]
        kpi_html = "".join(f"<div><strong>{e(v)}</strong><span>{e(t)}</span></div>" for v, t in kpis)
        cat_cards = []
        for c in b["categorias"]:
            items = [p for p in self.products if p["categoria"] == c["id"]]
            im = next((p["imagens"][0] for p in items if p.get("imagens")), None)
            media = (f'<img src="{R}{self.img_rel(im, sorted(im["larguras"])[0])}" width="{sorted(im["larguras"])[0]}" '
                     f'height="{round(sorted(im["larguras"])[0] * 5 / 4)}" alt="" loading="lazy" decoding="async">') if im else self.placeholder()
            n = len(items)
            cat_cards.append(f'<a class="cat-card" href="categorias/{c["id"]}.html"><div class="cat-media">{media}</div>'
                             f'<div class="cat-body"><h3>{e(c["nome"])}</h3><p>{n} {"produto" if n == 1 else "produtos"} · atacado {e(self.wh_phrase(c))}</p></div></a>')
        ds = b.get("dropshipping", {})
        if ds.get("texto"):
            drop_html = f'<div class="panel"><h3>{e(ds["titulo"])}</h3><p>{e(ds["texto"])}</p></div>'
        else:
            drop_html = (f'<div class="soon dropship"><span class="rk-mark" aria-hidden="true">RK</span><div><span class="badge">Em breve</span>'
                         f'<h3>{e(ds.get("titulo", "Dropshipping"))}</h3><p>As informações sobre dropshipping serão divulgadas em breve. '
                         f'Fale com a equipe pelo WhatsApp para saber como funciona.</p></div></div>')
        steps = [("Escolha os produtos", "Veja cores, preços de atacado e de varejo e as condições de cada categoria."),
                 ("Monte o pedido", "Adicione ao carrinho com cor, tamanho e quantidade. O atacado é aplicado ao passar do mínimo."),
                 ("Revise a mensagem", "Confira os itens e o total antes de abrir o WhatsApp."),
                 ("Envie pelo WhatsApp", "A equipe confirma disponibilidade, frete, prazo e pagamento.")]
        body = f'''<section class="drop-hero">
  <div class="container">
    <div>
      <p class="eyebrow">{e(b["hero"]["eyebrow"])}</p>
      <h1>{e(b["hero"]["titulo"])}</h1>
      <p class="lead">{e(b["hero"]["texto"])}</p>
      <div class="btn-row"><a class="btn btn-primary" href="catalogo.html">Ver catálogo</a><a class="btn btn-outline" href="{self.hello()}">{ICONS["wa"]} Falar no WhatsApp</a></div>
    </div>
    <aside class="spec-panel" aria-label="Condições de atacado">
      <h2>Condições de atacado</h2>
      <p>Preço de atacado quando a quantidade da categoria passa do mínimo.</p>
      <ul>{spec}</ul>
    </aside>
  </div>
</section>
<section class="section tight"><div class="container"><div class="kpis">{kpi_html}</div></div></section>
<section class="section tight">
  <div class="container">
    <div class="section-head"><div><p class="eyebrow">Categorias</p><h2>Fornecimento por categoria</h2></div><a class="btn btn-outline btn-sm" href="catalogo.html">Ver todo o catálogo</a></div>
    <div class="cat-grid">{"".join(cat_cards)}</div>
  </div>
</section>
<section class="section band">
  <div class="container">
    <div class="section-head"><div><p class="eyebrow">Oportunidades</p><h2>Destaques de fornecimento</h2><p>Os preços de atacado aparecem em destaque, com o varejo ao lado.</p></div></div>
    {self.grid(feats, L, R, eager_first=0)}
  </div>
</section>
{self.steps_section(steps, "Como pedir", "Pedido de atacado em quatro passos.")}
<section class="section tight"><div class="container"><div class="section-head"><div><p class="eyebrow">Dropshipping</p><h2>Informações sobre dropshipping</h2></div></div>{drop_html}</div></section>
{self.faq_section()}
{self.contact_panel("Fale com a equipe RK Drop", "Peça orçamento no atacado, confirme disponibilidade e combine entrega e pagamento.")}'''
        return self.page("index.html", f"{self.name} | {b['tagline']}", b["descricao"], body, current=None)

    def home_country(self):
        L, R = "", "../"
        b = self.brand
        feats = self.products
        features = []
        for i, p in enumerate(feats):
            cat = self.cats[p["categoria"]]
            im = p["imagens"][0] if p.get("imagens") else None
            media = self.img(im, R, "(max-width:900px) 92vw, 520px", eager=(i == 0)) if im else self.placeholder()
            tags = ""
            if p.get("material"):
                tags += f'<span class="tag">{e(p["material"])}</span>'
            tags += "".join(f'<span class="tag">{e(c)}</span>' for c in p["cores"])
            wh = f'<p class="price-note">Atacado: {brl(p["precoAtacado"])} por unidade, {e(self.wh_phrase(cat))}.</p>' if p.get("precoAtacado") is not None else ""
            ask = wa_to(self.att, f"Olá! Tenho interesse no produto: {p['nome']}. Poderia me ajudar?")
            features.append(f'''<article class="feature">
  <a class="feature-media" href="produtos/{e(p["id"])}.html" aria-label="{e(p["nome"])}">{media}</a>
  <div class="feature-body">
    <div class="tag-row">{tags}</div>
    <h3><a href="produtos/{e(p["id"])}.html">{e(p["nome"])}</a></h3>
    <p>{e(p["descricao"][0])}</p>
    <p class="price">{brl(self.eff(p))} <small>varejo, por unidade</small></p>
    {wh}
    <div class="btn-row"><a class="btn btn-primary" href="produtos/{e(p["id"])}.html">Ver produto</a><a class="btn btn-outline" href="{ask}">{ICONS["wa"]} Perguntar no WhatsApp</a></div>
  </div>
</article>''')
        hero_im = next((p["imagens"][0] for p in self.products if p.get("imagens")), None)
        hero_img = self.img(hero_im, R, "(max-width:900px) 80vw, 480px", eager=True, alt="", cls="main") if hero_im else ""
        seal = ""
        if exists("assets/img/rk-country/badge-96.webp"):
            seal = f'<div class="seal"><img src="{R}assets/img/rk-country/badge-96.webp" width="92" height="92" alt="Selo RK Country" loading="lazy" decoding="async"></div>'
        facts = []
        for p in self.products:
            if p.get("material"):
                facts.append(f'{p["nome"].split(" em ")[0]}: {p["material"].lower()}')
        facts.append("Atacado e varejo")
        facts.append("Pedido finalizado pelo WhatsApp")
        facts_html = "".join(f"<li>{e(f)}</li>" for f in facts)
        star = ICONS["star"]
        steps = [("Escolha o produto", "Veja material, cores e preços na página de cada produto."),
                 ("Adicione ao carrinho", "Informe cor e numeração ou tamanho, e a quantidade."),
                 ("Revise o pedido", "Confira os itens e o total antes de abrir o WhatsApp."),
                 ("Envie pelo WhatsApp", "A equipe confirma disponibilidade, frete e pagamento.")]
        cat_chips = "".join(f'<a class="tag" href="categorias/{c["id"]}.html">{e(c["nome"])}</a>' for c in b["categorias"])
        soon = (f'<div class="soon soon-tile stitch"><span class="badge">Em breve</span><h3>Novos produtos country</h3>'
                f'<p>Novos produtos serão adicionados ao catálogo. Pergunte à equipe pelas novidades.</p>'
                f'<a class="btn btn-outline btn-sm" href="{self.hello(f"Olá! Vim pelo site da {self.name} e quero saber das novidades.")}">{ICONS["wa"]} Perguntar pelas novidades</a></div>')
        body = f'''<section class="country-hero">
  <div class="container">
    <div>
      <p class="eyebrow">{e(b["hero"]["eyebrow"])}</p>
      <h1>{e(b["hero"]["titulo"])}</h1>
      <p class="lead">{e(b["hero"]["texto"])}</p>
      <div class="btn-row"><a class="btn btn-primary" href="catalogo.html">Ver catálogo</a><a class="btn btn-outline" href="{self.hello()}">{ICONS["wa"]} Falar no WhatsApp</a></div>
      <ul class="facts">{facts_html}</ul>
    </div>
    <div class="hero-frame"><div class="frame-img">{hero_img}</div>{seal}</div>
  </div>
</section>
<section class="section">
  <div class="container">
    <div class="section-head"><div><p class="eyebrow">Coleção</p><h2>Nossos produtos</h2><p>Material, cores e preços informados com transparência.</p></div><div class="tag-row">{cat_chips}</div></div>
    {"".join(features)}
    <div class="gap-top">{soon}</div>
  </div>
</section>
<div class="container"><div class="star-divider">{star}</div></div>
{self.steps_section(steps)}
{self.faq_section()}
{self.contact_panel("Fale com a equipe RK Country", "Tire dúvidas sobre numeração e tamanho, confirme disponibilidade e combine entrega e pagamento.")}'''
        return self.page("index.html", f"{self.name} | {b['tagline']}", b["descricao"], body)

    def catalog(self):
        L, R = "", "../"
        extra = ""
        if self.theme == "drop":
            rows = ""
            for p in self.products:
                cat = self.cats[p["categoria"]]
                rows += (f'<tr><th scope="row"><a href="produtos/{e(p["id"])}.html">{e(p["nome"])}</a></th><td>{e(cat["nome"])}</td>'
                         f'<td>{brl(p["precoAtacado"]) if p.get("precoAtacado") is not None else "—"}</td><td>{e(self.wh_phrase(cat))}</td><td>{brl(self.eff(p))}</td></tr>')
            extra = (f'<section class="section tight"><div class="container"><div class="section-head"><div><p class="eyebrow">Tabela</p><h2>Preços de atacado e varejo</h2>'
                     f'<p>Valores por unidade. O atendente confirma na conversa.</p></div></div><div class="table-wrap"><table class="spec-table"><thead><tr>'
                     f'<th scope="col">Produto</th><th scope="col">Categoria</th><th scope="col">Atacado</th><th scope="col">Mínimo para atacado</th><th scope="col">Varejo</th>'
                     f'</tr></thead><tbody>{rows}</tbody></table></div></div></section>')
        intro = ("Todos os produtos de fornecimento. Busque, filtre por categoria, preço ou cor e monte o pedido."
                 if self.theme == "drop" else "Todos os produtos da RK Country. Busque, filtre e adicione ao carrinho.")
        body = (f'<div class="container page-head"><h1>Catálogo {e(self.name)}</h1><p>{e(intro)}</p></div>'
                f'<section class="section tight"><div class="container">{self.catalog_block(self.products, L, R)}</div></section>{extra}')
        return self.page("catalogo.html", f"Catálogo {self.name} | RK Group",
                         f"Catálogo {self.name}: {', '.join(c['nome'].lower() for c in self.brand['categorias'])}. Busque, filtre e finalize o pedido pelo WhatsApp.",
                         body, current="catalogo")

    def category(self, c):
        L, R = "../", "../../"
        prods = [p for p in self.products if p["categoria"] == c["id"]]
        note = f'Atacado {self.wh_phrase(c)}. O carrinho aplica o preço de atacado automaticamente e o atendente confirma na conversa.'
        bc = (f'<div class="container"><nav class="breadcrumb" aria-label="Você está em"><ol><li><a href="{L}index.html">{e(self.name)}</a></li>'
              f'<li><a href="{L}catalogo.html">Catálogo</a></li><li aria-current="page">{e(c["nome"])}</li></ol></nav></div>')
        extra = ""
        if self.id == "rk-drop" and c["id"] == "moletons":
            link = wa_to(self.att, "Olá! Vim pelo site do RK Group e quero um moletom estampado. Posso enviar a estampa?")
            extra = (f'<section class="section tight"><div class="container"><div class="cta-panel"><div><h3>Moletom estampado</h3>'
                     f'<p>Você envia a estampa e nós fazemos. Valores e prazos são informados pelo atendente no WhatsApp.</p></div>'
                     f'<a class="btn btn-primary" href="{link}">{ICONS["wa"]} Enviar minha estampa</a></div></div></section>')
        body = (bc + f'<div class="container page-head"><h1>{e(c["nome"])}</h1><p>{e(c["intro"])} {e(note)}</p></div>'
                f'<section class="section tight"><div class="container">{self.catalog_block(prods, L, R, lock_cat=c["id"])}</div></section>{extra}')
        return self.page(f"categorias/{c['id']}.html", f"{c['nome']} | {self.name}",
                         f"{c['intro']} {self.name}: atacado e varejo. Monte o pedido e finalize pelo WhatsApp.", body, current=c["id"])

    def product(self, p):
        L, R = "../", "../../"
        cat = self.cats[p["categoria"]]
        imgs = p.get("imagens") or []
        if imgs:
            main = self.img(imgs[0], R, "(max-width:900px) 92vw, 540px", eager=True, main=True)
            note = f'<p class="gallery-note">{e(imgs[0]["nota"])}</p>' if imgs[0].get("nota") else ""
            thumbs = ""
            if len(imgs) > 1:
                tl = ""
                for i, im in enumerate(imgs):
                    ws = sorted(im["larguras"])
                    srcset = ", ".join(f"{R}{self.img_rel(im, w)} {w}w" for w in ws) if len(ws) > 1 else ""
                    tl += (f'<button type="button" data-thumb data-src="{R}{self.img_rel(im, ws[-1])}" data-srcset="{e(srcset)}" data-alt="{e(im["alt"])}" '
                           f'aria-current="{"true" if i == 0 else "false"}" aria-label="Ver foto {i + 1}"><img src="{R}{self.img_rel(im, ws[0])}" alt="" '
                           f'width="{ws[0]}" height="{round(ws[0] * 5 / 4)}" loading="lazy"></button>')
                thumbs = f'<div class="thumbs">{tl}</div>'
            gallery = f'<div class="gallery-main">{main}</div>{note}{thumbs}'
        else:
            gallery = f'<div class="gallery-main">{self.placeholder()}</div><p class="gallery-note">Foto em breve. Peça mais detalhes pelo WhatsApp.</p>'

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

        eff, ret = self.eff(p), p["precoVarejo"]
        wh_txt = self.wh_phrase(cat)
        if self.theme == "drop" and p.get("precoAtacado") is not None:
            price = (f'<div class="tier main"><span>Atacado<small>{e(wh_txt)} (soma da categoria)</small></span><strong>{brl(p["precoAtacado"])}</strong></div>'
                     f'<div class="tier"><span>Varejo<small>por unidade</small></span><strong>{brl(eff)}</strong></div>')
        else:
            old = f"<s>{brl(ret)}</s> " if eff < ret else ""
            price = f'<p class="price-big">{brl(eff)} <small>{old}varejo, por unidade</small></p>'
            if p.get("precoAtacado") is not None:
                price += f'<p class="wh">Atacado: {brl(p["precoAtacado"])} por unidade, {e(wh_txt)} (soma da categoria).</p>'

        related_ids = list(p.get("combinaCom", []))
        same = [x["id"] for x in self.products if x["categoria"] == p["categoria"] and x["id"] != p["id"] and x["id"] not in related_ids]
        sections = ""
        if related_ids:
            sections += (f'<section class="section band"><div class="container"><div class="section-head"><div><h2>Combine com</h2><p>Sugestões para completar o pedido.</p></div></div>'
                         f'{self.grid([self.by_id[i] for i in related_ids], L, R)}</div></section>')
        if same:
            sections += (f'<section class="section"><div class="container"><div class="section-head"><div><h2>Mais em {e(cat["nome"])}</h2></div></div>'
                         f'{self.grid([self.by_id[i] for i in same[:4]], L, R)}</div></section>')

        desc = "".join(f"<p>{e(x)}</p>" for x in p["descricao"])
        ask = wa_to(self.att, f"Olá! Tenho interesse no produto: {p['nome']}. Poderia me ajudar?")
        body = f'''<div class="container">
  <nav class="breadcrumb" aria-label="Você está em"><ol><li><a href="{L}index.html">{e(self.name)}</a></li><li><a href="{L}catalogo.html">Catálogo</a></li><li><a href="{L}categorias/{cat["id"]}.html">{e(cat["nome"])}</a></li><li aria-current="page">{e(p["nome"])}</li></ol></nav>
  <article class="product" data-product data-id="{e(p["id"])}">
    <div class="gallery">{gallery}</div>
    <div class="buy">
      <p class="card-cat">{e(cat["nome"])}</p>
      <h1>{e(p["nome"])}</h1>
      <p class="lead">{e(p["descricaoCurta"])}</p>
      <div class="price-box">{price}</div>
      <form data-buy-form action="{L}carrinho.html" method="get" novalidate>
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
          <a class="btn btn-wa" href="{ask}">{ICONS["wa"]} Perguntar no WhatsApp</a>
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
              "category": cat["nome"], "offers": {"@type": "Offer", "priceCurrency": "BRL", "price": f"{eff:.2f}"}}
        if p["cores"]:
            ld["color"] = ", ".join(p["cores"])
        if p.get("material"):
            ld["material"] = p["material"]
        lds = [ld]
        base = STATE["site_url"]
        if base:
            url = abs_url(self.out(f"produtos/{p['id']}.html"))
            ld["url"] = url
            ld["offers"]["url"] = url
            if imgs:
                ld["image"] = [f"{base}/{self.img_rel(im, sorted(im['larguras'])[-1])}" for im in imgs]
            lds.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": self.name, "item": abs_url(self.out("index.html"))},
                {"@type": "ListItem", "position": 2, "name": cat["nome"], "item": abs_url(self.out(f"categorias/{cat['id']}.html"))},
                {"@type": "ListItem", "position": 3, "name": p["nome"], "item": url}]})
        return self.page(f"produtos/{p['id']}.html", f"{p['nome']} | {self.name}",
                         f"{p['nome']}: {p['descricaoCurta']} {brl(eff)} no varejo. Adicione ao carrinho e finalize pelo WhatsApp.",
                         body, current=p["categoria"], jsonld=lds)

    def cart(self):
        att_radios = "".join(
            f'<label class="chip"><input type="radio" name="atendente" value="{a["id"]}"{" checked" if i == 0 else ""}>'
            f'<span class="chip-ui">{e(a["rotulo"])} · {e(a["exibicao"])}</span></label>' for i, a in enumerate(ATT_LIST))
        fallback = self.hello()
        body = f'''<div class="container page-head"><h1>Carrinho {e(self.name)}</h1><p>Revise os itens, escolha com quem quer falar e envie o pedido pelo WhatsApp. Este carrinho é só da {e(self.name)}.</p></div>
<section class="section tight"><div class="container" data-cart>
  <noscript><div class="note">O carrinho precisa de JavaScript. Você pode fazer seu pedido diretamente pelo <a href="{fallback}">WhatsApp</a>.</div></noscript>
  <div class="empty-cart" data-cart-empty hidden>
    <p><strong>Seu carrinho está vazio.</strong></p>
    <p class="muted">Escolha produtos no catálogo para montar o seu pedido.</p>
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
      <a class="btn btn-wa" data-send href="{fallback}">{ICONS["wa"]} Abrir WhatsApp e enviar</a>
      <button type="button" class="btn btn-outline" data-copy>Copiar mensagem</button>
      <button type="button" class="btn btn-outline" data-edit>Voltar e editar</button>
    </div>
  </section>
</div></section>'''
        return self.page("carrinho.html", f"Carrinho {self.name} | RK Group", f"Revise seu pedido da {self.name} e envie pelo WhatsApp.",
                         body, noindex=True, body_class="no-float")

    # ------------------------------------------------------------ saída
    def js_data(self):
        prods = {}
        for p in self.products:
            im = p["imagens"][0] if p.get("imagens") else None
            prods[p["id"]] = {
                "id": p["id"], "nome": p["nome"], "categoria": p["categoria"],
                "precoVarejo": cents(p["precoVarejo"]),
                "precoAtacado": cents(p["precoAtacado"]) if p.get("precoAtacado") is not None else None,
                "precoPromocional": cents(p["precoPromocional"]) if p.get("precoPromocional") else None,
                "cores": p["cores"], "pedeTamanho": bool(p["pedeTamanho"]), "rotuloTamanho": p.get("rotuloTamanho", ""),
                "img": self.img_rel(im, sorted(im["larguras"])[0]) if im else None,
                "url": self.out(f"produtos/{p['id']}.html"),
            }
        data = {
            "cartKey": self.brand["cartKey"], "cartUrl": self.out("carrinho.html"),
            "site": {"nome": self.name, "atacado": {"inclusivo": self.inclusive},
                     "atendentes": [{"id": a["id"], "rotulo": a["rotulo"], "telefone": a["telefone"], "exibicao": a["exibicao"]} for a in ATT_LIST]},
            "categorias": {c["id"]: {"nome": c["nome"], "min": c["atacadoMin"], "unidade": c["unidade"]} for c in self.brand["categorias"]},
            "produtos": prods, "ordem": [p["id"] for p in self.products],
        }
        return ("/* Gerado por build.py a partir de data/" + self.id + "/*.json. Não edite este arquivo à mão. */\nwindow.RK_DATA="
                + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")

    def build(self):
        pages = {self.out("index.html"): self.home(), self.out("catalogo.html"): self.catalog(), self.out("carrinho.html"): self.cart()}
        for c in self.brand["categorias"]:
            pages[self.out(f"categorias/{c['id']}.html")] = self.category(c)
        for p in self.products:
            pages[self.out(f"produtos/{p['id']}.html")] = self.product(p)
        write(f"assets/js/data-{self.id}.js", self.js_data())
        return pages
