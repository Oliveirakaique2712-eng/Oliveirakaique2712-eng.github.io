"""Páginas institucionais do RK Group: central de acesso (hub), sobre, políticas e 404."""
from .core import (AREAS, ATT_LIST, GROUP, ICONS, STATE, e, load_json, logo_html, logo_meta, page, pretty_name, wa_hello)


def _ctx(prefix, current=None):
    nav = [(a["id"], pretty_name(a["nome"]), f"{prefix}{a['pasta']}/index.html") for a in GROUP["areas"]]
    return {"kind": "group", "area": None, "nav": nav, "current": current, "shop": False, "cta": wa_hello()}


def _cnpjs():
    out = []
    if GROUP.get("cnpj"):
        out.append(("RK Group", GROUP["cnpj"]))
    for pasta in ("rk-drop", "rk-country"):
        b = load_json(f"data/{pasta}/brand.json")
        if b.get("cnpj"):
            out.append((b["nome"], b["cnpj"]))
    return out


def _head(title, intro=""):
    p = f"<p>{e(intro)}</p>" if intro else ""
    return f'<div class="container page-head"><h1>{e(title)}</h1>{p}</div>'


# ------------------------------------------------------------------ central (hub)
def home():
    cards = []
    for a in GROUP["areas"]:
        href = f"{a['pasta']}/index.html"
        ico = ICONS[a["icone"]]
        if a.get("largura") == "total":
            cards.append(f'<a class="hub-card wide" href="{href}"><span class="hub-ico">{ico}</span>'
                         f'<div class="hub-text"><h2>{e(a["nome"])}</h2><p>{e(a["descricao"])}</p></div>'
                         f'<span class="hub-go">{ICONS["arrow"]}</span></a>')
        else:
            tag = f'<span class="hub-tag">{e(a["tag"])}</span>' if a.get("tag") else ""
            cards.append(f'<a class="hub-card" href="{href}"><span class="hub-ico">{ico}</span>'
                         f'<h2>{e(a["nome"])}</h2><p>{e(a["descricao"])}</p>{tag}'
                         f'<span class="hub-go">{ICONS["arrow"]}</span></a>')
    body = f'''<section class="hub">
  <div class="container">
    <div class="hub-wrap">
      <div class="hub-head">
        <div class="hub-logo">{logo_html("", big=True)}</div>
        <h1>{e(GROUP["nome"])}</h1>
        <p class="hub-sub">{e(GROUP["subtitulo"])}</p>
        <p class="hub-call">{e(GROUP["chamada"])}</p>
      </div>
      <nav aria-label="Áreas do RK Group"><div class="hub-grid">{"".join(cards)}</div></nav>
      <div class="hub-about"><p>{e(GROUP["apresentacao"])}</p></div>
    </div>
  </div>
</section>'''
    org = {"@context": "https://schema.org", "@type": "Organization", "name": "RK Group",
           "contactPoint": [{"@type": "ContactPoint", "telephone": "+" + a["telefone"], "contactType": "customer service",
                             "availableLanguage": "Portuguese"} for a in ATT_LIST]}
    if STATE["site_url"]:
        org["url"] = STATE["site_url"] + "/"
        if logo_meta().get("oficial"):
            org["logo"] = STATE["site_url"] + "/assets/img/brand/logo-120.webp"
    return page("index.html", "RK GROUP | Central de negócios",
                "RK Group: central de negócios com RK Drop (atacado e dropshipping), RK Country (moda country), RK Accessory, Grupo VIP e Método RK.",
                body, _ctx(""), "group", jsonld=[org])


def about():
    items = "".join(f'<li><a href="{a["pasta"]}/index.html"><strong>{e(pretty_name(a["nome"]))}</strong></a>: {e(a["descricao"])}</li>' for a in GROUP["areas"])
    cn = "".join(f"<li>{e(n)}: CNPJ {e(c)}</li>" for n, c in _cnpjs())
    dados = f"<h2>Dados da empresa</h2><ul>{cn}</ul>" if cn else ""
    body = _head("Sobre o RK Group") + f'''<div class="container narrow prose">
  <p>{e(GROUP["apresentacao"])}</p>
  <h2>Áreas</h2>
  <ul>{items}</ul>
  <h2>Atendimento</h2>
  <p>O atendimento é feito pelo WhatsApp. Nas lojas RK Drop e RK Country, você monta o pedido no carrinho do site e envia para a equipe, que confirma disponibilidade, valores, entrega e pagamento.</p>
  {dados}
  <p><a class="btn btn-primary" href="index.html">Voltar à central</a></p>
</div>'''
    return page("sobre.html", "Sobre o RK Group", "Conheça o RK Group e as suas áreas: RK Drop, RK Country, RK Accessory, Grupo VIP e Método RK.",
                body, _ctx(""), "group")


def policy_trocas():
    body = _head("Política de trocas e devoluções", "Vale para as lojas RK Drop e RK Country.") + f'''<div class="container narrow prose">
  <p>Esta política segue o Código de Defesa do Consumidor (Lei nº 8.078/1990).</p>
  <h2>Direito de arrependimento</h2>
  <p>Nas compras feitas fora do estabelecimento comercial, como pela internet ou por telefone, o consumidor pode desistir da compra em até 7 dias corridos, contados do recebimento do produto. Os valores pagos são devolvidos conforme a lei.</p>
  <h2>Compras no atacado</h2>
  <p>Compras feitas para revenda podem ter condições específicas, que são informadas pelo atendente antes do fechamento do pedido.</p>
  <h2>Produto com defeito</h2>
  <p>Se o produto apresentar defeito, o consumidor tem os direitos previstos no Código de Defesa do Consumidor. Entre em contato com a equipe o quanto antes.</p>
  <h2>Como solicitar troca ou devolução</h2>
  <ul>
    <li>Chame a equipe pelo WhatsApp e informe a loja, os produtos e a data da compra.</li>
    <li>Prazo, estado do produto e custo de envio da troca por tamanho ou cor são informados pelo atendente.</li>
    <li>Produtos feitos sob encomenda ou personalizados têm as condições informadas no momento do orçamento, respeitados os direitos do consumidor.</li>
  </ul>
  <p><a class="btn btn-wa" href="{wa_hello()}">{ICONS["wa"]} Falar no WhatsApp</a></p>
</div>'''
    return page("politica-de-trocas.html", "Trocas e devoluções | RK Group", "Política de trocas e devoluções das lojas RK Drop e RK Country, conforme o Código de Defesa do Consumidor.",
                body, _ctx(""), "group")


def policy_privacy():
    cn = "".join(f"{e(n)} (CNPJ {e(c)})" for n, c in _cnpjs()[:1])
    who = f" A {cn} é a empresa identificada neste site." if cn else ""
    body = _head("Política de privacidade") + f'''<div class="container narrow prose">
  <p>Esta política explica como o site do RK Group trata dados pessoais, conforme a Lei Geral de Proteção de Dados (Lei nº 13.709/2018).{who}</p>
  <h2>O que o site coleta</h2>
  <ul>
    <li>O site não tem cadastro, login nem formulários que enviem dados para os nossos servidores.</li>
    <li>O carrinho de cada loja (RK Drop e RK Country) fica salvo apenas no seu navegador, de forma separada, e pode ser apagado a qualquer momento limpando os dados do navegador ou usando "Limpar carrinho".</li>
    <li>O site não usa cookies de publicidade nem ferramentas de análise de acesso.</li>
  </ul>
  <h2>Quando você entra em contato</h2>
  <p>Ao clicar para abrir o WhatsApp, a mensagem (pedido ou pedido de informações) é aberta no seu aplicativo e só é enviada se você enviá-la. A partir daí, o tratamento ocorre no WhatsApp, que tem política de privacidade própria, e na nossa conversa de atendimento, para responder ao seu contato.</p>
  <h2>Serviços de terceiros</h2>
  <p>As fontes de texto do site são carregadas do Google Fonts, o que pode expor o seu endereço IP ao Google. Os links de contato abrem o WhatsApp.</p>
  <h2>Seus direitos</h2>
  <p>Você pode solicitar acesso, correção ou eliminação dos dados que tenhamos de você, entre outros direitos previstos no art. 18 da LGPD, falando com a nossa equipe pelo WhatsApp.</p>
  <p><a class="btn btn-wa" href="{wa_hello()}">{ICONS["wa"]} Falar no WhatsApp</a></p>
</div>'''
    return page("politica-de-privacidade.html", "Política de privacidade | RK Group",
                "Como o RK Group trata dados pessoais: sem cadastro, carrinho salvo no navegador e contato pelo WhatsApp.", body, _ctx(""), "group")


def terms():
    body = _head("Termos de uso") + '''<div class="container narrow prose">
  <h2>Sobre o site</h2>
  <p>Este site apresenta as áreas do RK Group: RK Drop, RK Country, RK Accessory, Grupo VIP e Método RK. Nas lojas RK Drop e RK Country, é possível montar um pedido para envio pelo WhatsApp.</p>
  <h2>Pedidos</h2>
  <ul>
    <li>O carrinho gera uma solicitação de pedido. O pedido só é confirmado depois que o atendente conferir disponibilidade, valores, frete e forma de pagamento.</li>
    <li>Os preços mostrados no site podem ser alterados. O valor final é o confirmado na conversa de atendimento.</li>
    <li>O preço de atacado depende da quantidade mínima de cada categoria, informada no site, e é confirmado pelo atendente.</li>
    <li>Cada loja tem o seu próprio catálogo e o seu próprio carrinho.</li>
  </ul>
  <h2>Imagens e informações</h2>
  <p>As fotos são ilustrativas e as cores podem variar conforme a tela do seu aparelho. Quando a foto mostra uma cor específica, isso é indicado na página do produto.</p>
  <h2>Mentoria, Grupo VIP e Método RK</h2>
  <p>As informações dessas áreas serão atualizadas conforme forem divulgadas oficialmente. Fale com a equipe para receber os detalhes atuais.</p>
  <h2>Propriedade intelectual</h2>
  <p>A marca, a logo, os textos e as imagens deste site pertencem ao RK Group e não podem ser copiados sem autorização.</p>
  <h2>Direitos do consumidor</h2>
  <p>Estes termos não limitam os direitos garantidos pelo Código de Defesa do Consumidor. Veja a <a href="politica-de-trocas.html">política de trocas e devoluções</a>.</p>
</div>'''
    return page("termos-de-uso.html", "Termos de uso | RK Group", "Termos de uso do site do RK Group.", body, _ctx(""), "group")


def not_found():
    body = '''<div class="container page-head pb-lg">
  <h1>Página não encontrada</h1>
  <p>O endereço que você acessou não existe ou foi alterado.</p>
  <p><a class="btn btn-primary" href="/index.html">Ir para a central RK Group</a></p>
</div>'''
    return page("404.html", "Página não encontrada | RK Group", "Página não encontrada.", body, _ctx("/"), "group", noindex=True, prefix="/")


def build_all():
    return {"index.html": home(), "sobre.html": about(), "politica-de-trocas.html": policy_trocas(),
            "politica-de-privacidade.html": policy_privacy(), "termos-de-uso.html": terms(), "404.html": not_found()}
