# RK GROUP — ecossistema digital

Central institucional + 5 áreas independentes, em HTML, CSS e JavaScript, sem framework e sem dependências pagas.

| Área | Pasta | O que é |
|---|---|---|
| **RK GROUP** | `index.html` | central de acesso (estilo "link na bio" premium) |
| **RK Drop** | `rk-drop/` | loja de atacado e fornecimento (catálogo, carrinho e produtos próprios) |
| **RK Country** | `rk-country/` | loja de moda country (catálogo, carrinho e produtos próprios) |
| **RK Accessory** | `rk-accessory/` | apresentação da mentoria e assessoria |
| **Grupo VIP** | `grupo-vip/` | apresentação da comunidade exclusiva |
| **Método RK** | `metodo-rk/` | apresentação do método |

RK Drop e RK Country **não se misturam**: cada uma tem seus produtos, preços, categorias, imagens, carrinho salvo no navegador (chaves separadas) e mensagem de pedido própria. O gerador se recusa a rodar se um produto aparecer nas duas lojas, e o carrinho de uma loja rejeita produtos da outra.

## Como visualizar
Abra `index.html` no navegador (duplo clique).

## ⚠️ Logo oficial do RK Group (pendente)
O arquivo da logo RK **não chegou**. Enquanto isso, o site usa uma marca provisória em texto ("RK"). Para aplicar a logo oficial em todas as páginas (cabeçalho, rodapé, central, favicon e imagem de compartilhamento):

```
python tools/optimize_images.py --src tools/originais --group-logo CAMINHO/DA/LOGO.png
python build.py
```
PNG com fundo transparente é o ideal. A logo é usada sem alterar o desenho nem a proporção (qualquer formato: quadrado, largo ou alto).
Se a logo já traz o nome "RK GROUP" escrito, mude `"logoIncluiNome"` para `true` em `data/group.json`: o texto ao lado da logo deixa de aparecer (continua disponível para leitores de tela).

## Como alimentar cada área (sem reconstruir o site)
Tudo vem de arquivos em `data/`. Depois de editar, rode `python build.py` (Python 3). Quem não quiser rodar o Python pode mandar o arquivo alterado para o Claude regenerar.

| Para mudar... | Edite |
|---|---|
| contatos, textos da central, lista de áreas, CNPJ/e-mail/endereço do grupo | `data/group.json` |
| produtos, preços, cores e fotos da RK Drop | `data/rk-drop/products.json` |
| categorias, mínimos de atacado, textos e FAQ da RK Drop | `data/rk-drop/brand.json` |
| idem, RK Country | `data/rk-country/products.json` e `brand.json` |
| mentoria (RK Accessory) | `data/rk-accessory/content.json` |
| Grupo VIP e link de acesso | `data/grupo-vip/content.json` (campo `linkAcesso`) |
| Método RK | `data/metodo-rk/content.json` |

**Páginas de mentoria, Grupo VIP e Método RK:** cada seção sem conteúdo aparece como "Em breve", agrupada em um painel. Preencha o campo no JSON e ela vira uma seção completa automaticamente (posicionamento, proposta, benefícios, depoimentos, etapas, diferenciais, materiais...). Depoimentos só entram quando forem reais.

**Dropshipping (RK Drop):** preencha `dropshipping.texto` em `data/rk-drop/brand.json`.
**Botão do Grupo VIP:** coloque o link do grupo em `linkAcesso`; sem ele, o botão abre o WhatsApp.

## Regras de atacado
`"inclusivo": false` (em `brand.json`) = atacado "acima de N" (N+1 em diante). `true` = "a partir de N". O mínimo vale pela **soma da categoria dentro da loja**. Como as lojas são separadas, cintos da RK Drop e cintos da RK Country não somam entre si.

## Como colocar no ar
1. Escolha uma hospedagem de site estático (Cloudflare Pages, Netlify, GitHub Pages ou a do seu domínio).
2. `python build.py --site-url https://www.seudominio.com.br` (ativa canonical, Open Graph, dados estruturados e sitemap).
3. Envie a pasta inteira (`tests/`, `tools/`, `src/`, `data/` e `build.py` são opcionais no servidor).
4. Envie o `sitemap.xml` ao Google Search Console.

## Testes
`bash tests/run_all.sh` gera o site, valida HTML/links/separação das marcas, testa a lógica de preços e testa em Chromium (celular, tablet e desktop). Opcional (precisa de Node e Playwright).

## O que funciona só no navegador e o que precisa de servidor
| Funciona agora | Precisa de servidor/serviço externo |
|---|---|
| Catálogos, busca, filtros e ordenação | Painel administrativo e login |
| Páginas de produto | Estoque real e gestão de pedidos |
| Carrinho por loja (salvo no aparelho) | Pagamento online |
| Preço de atacado automático | Cálculo de frete por CEP |
| Mensagem do pedido para o WhatsApp | Analytics, Pixel e relatórios |

## Pendências (dados que o site ainda não tem)
Logo oficial; CNPJ/razão social/endereço/e-mail do RK Group e da RK Drop; Instagram; tudo da RK Accessory, Grupo VIP e Método RK; informações de dropshipping; formas de pagamento, frete e prazo; fotos da bolsa, da calça de moletom e das demais cores.
