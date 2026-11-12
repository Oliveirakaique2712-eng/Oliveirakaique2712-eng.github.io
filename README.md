# RK Country Shop — loja virtual (HTML + CSS + JavaScript)

Loja estática com catálogo, busca, filtros, página de cada produto, carrinho e pedido pelo WhatsApp.
Sem framework e sem dependências pagas.

## Como visualizar

Abra o arquivo `index.html` no navegador (duplo clique). Funciona direto do computador, inclusive o carrinho.

## Como editar produtos, preços e contatos

Tudo vem de dois arquivos em `data/`:

| Arquivo | O que tem |
|---|---|
| `data/products.json` | produtos: nome, preço de varejo e atacado, cores, textos, fotos, `ativo` |
| `data/site.json` | CNPJ, telefones dos atendentes, categorias e mínimos de atacado |

Depois de editar, gere o site de novo (precisa do Python 3 instalado):

```
python build.py
```

Isso recria todas as páginas e o arquivo `assets/js/products-data.js`. **Não edite os `.html` nem o `products-data.js` à mão**, porque eles são sobrescritos.
Quem não quiser rodar o Python pode mandar o JSON alterado para o Claude regenerar.

Exemplos:
- **Mudar um preço:** altere `precoVarejo` / `precoAtacado` do produto.
- **Promoção real:** preencha `precoPromocional` (o site mostra o preço antigo riscado).
- **Esconder um produto:** `"ativo": false`.
- **"Mais vendidos" / "Novidades":** marque `maisVendido` / `novidade` como `true`. As seções só aparecem quando houver produtos marcados. Marque apenas se for verdade.
- **Regra do atacado:** em `site.json`, `"inclusivo": false` significa "acima de N peças" (N+1 em diante). Use `true` para "a partir de N".
- **Nova foto:** coloque a original em uma pasta, inclua no `tools/optimize_images.py` e rode `python tools/optimize_images.py --src PASTA` (precisa do Pillow).

## Como colocar no ar

1. Escolha uma hospedagem de site estático: Cloudflare Pages, Netlify, GitHub Pages ou a hospedagem do seu domínio.
2. Defina o endereço do site e gere de novo, para ativar canonical, Open Graph, dados estruturados e sitemap:
   `python build.py --site-url https://www.seudominio.com.br`
3. Envie **todo o conteúdo desta pasta** (menos `tests/`, `tools/`, `build.py` e `data/`, que são opcionais).
4. Envie o `sitemap.xml` no Google Search Console.
5. Para o compartilhamento no WhatsApp mostrar a imagem da loja, o site precisa estar publicado (a imagem é `assets/img/brand/og-image.jpg`).

O arquivo `_headers` aplica cabeçalhos de segurança em Netlify e Cloudflare Pages.

## Testes

`bash tests/run_all.sh` gera o site, valida HTML/links, testa a lógica de preços e testa no navegador (Chromium via Playwright) em celular, tablet e desktop. Opcional.

## O que funciona só no navegador e o que precisa de servidor

| Funciona agora (sem servidor) | Precisa de servidor / serviço externo |
|---|---|
| Catálogo, busca, filtros e ordenação | Painel administrativo e login |
| Página de produto e galeria | Estoque real e controle de pedidos |
| Carrinho salvo no navegador | Pagamento online (Pix, cartão) |
| Preço de atacado automático | Cálculo de frete por CEP |
| Mensagem do pedido para o WhatsApp | Relatórios de venda, Analytics, Pixel de anúncios |

O carrinho fica salvo só no aparelho do cliente. Não existe "pedido" registrado em lugar nenhum; o pedido existe na conversa do WhatsApp.
Quando precisar de painel, estoque ou pagamento, o caminho recomendado é migrar o `data/products.json` para um banco de dados ou CMS e integrar um gateway de pagamento. A estrutura de dados já está separada da interface para isso.

## Estrutura

```
index.html, catalogo.html, carrinho.html, atendimento.html, sobre.html, faq.html
politica-de-trocas.html, politica-de-privacidade.html, termos-de-uso.html, 404.html
categorias/   botinas, cintos, moletons, bolsas
produtos/     uma página por produto
assets/       css/, js/ (cart-core.js, app.js, products-data.js), img/
data/         products.json, site.json
build.py      gerador das páginas
tools/        otimização de imagens
tests/        testes automatizados
```

## Pendências (dados que o site ainda não tem)

Razão social, endereço, e-mail e Instagram (aparecem no rodapé quando preenchidos em `site.json`); formas de pagamento; regras de frete e prazo; condições de troca além da lei; numeração e tamanhos disponíveis; fotos da calça de moletom, da bolsa e das cores de moletom/cinto; logo em alta resolução.
