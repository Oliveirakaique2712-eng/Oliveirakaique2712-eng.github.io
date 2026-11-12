const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const BASE = 'http://localhost:8765/';
const results = []; let fails = 0;
function check(name, ok, extra) { results.push((ok ? 'ok    ' : 'FALHA ') + name + (extra && !ok ? '  -> ' + extra : '')); if (!ok) fails++; }

(async () => {
  const browser = await chromium.launch();
  const pagesToCheck = ['index.html','catalogo.html','categorias/botinas.html','categorias/cintos.html','categorias/moletons.html','categorias/bolsas.html',
    'produtos/botina-couro.html','produtos/cinto-dupla-face.html','produtos/calca-moletom.html','produtos/bolsa-feminina-regulavel.html','carrinho.html','atendimento.html','faq.html','sobre.html','politica-de-trocas.html','politica-de-privacidade.html','termos-de-uso.html'];
  const viewports = [
    ['Android 360x740', { width: 360, height: 740 }, true],
    ['iPhone SE 320x568', { width: 320, height: 568 }, true],
    ['iPhone 375x667', { width: 375, height: 667 }, true],
    ['Tablet 768x1024', { width: 768, height: 1024 }, true],
    ['Notebook 1280x800', { width: 1280, height: 800 }, false],
    ['Monitor 1920x1080', { width: 1920, height: 1080 }, false],
  ];

  // 1) overflow horizontal, erros de console e requisições locais falhas
  for (const [vname, vp, mobile] of viewports) {
    const ctx = await browser.newContext({ viewport: vp, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: mobile ? 2 : 1 });
    await ctx.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    let overflow = [], consoleErr = [], failed = [];
    for (const p of pagesToCheck) {
      const page = await ctx.newPage();
      page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) consoleErr.push(p + ': ' + m.text()); });
      page.on('pageerror', e => consoleErr.push(p + ': ' + e.message));
      page.on('response', r => { if (r.url().startsWith('http://localhost') && r.status() >= 400) failed.push(p + ' -> ' + r.url() + ' ' + r.status()); });
      await page.goto(BASE + p, { waitUntil: 'load' });
      const m = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, bw: document.body.scrollWidth }));
      if (m.sw > m.cw + 1 || m.bw > m.cw + 1) overflow.push(`${p} (scrollWidth ${m.sw} > ${m.cw})`);
      await page.close();
    }
    check(`[${vname}] sem rolagem horizontal em ${pagesToCheck.length} páginas`, overflow.length === 0, overflow.join('; '));
    check(`[${vname}] sem erros de JS no console`, consoleErr.length === 0, consoleErr.join('; '));
    check(`[${vname}] nenhum recurso local 404`, failed.length === 0, failed.join('; '));
    await ctx.close();
  }

  // 2) cabeçalho fixo + menu mobile
  {
    const ctx = await browser.newContext({ viewport: { width: 360, height: 740 }, isMobile: true, hasTouch: true });
    await ctx.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    const page = await ctx.newPage();
    await page.goto(BASE + 'index.html');
    await page.evaluate(() => window.scrollTo(0, 1200));
    await page.waitForTimeout(200);
    const top = await page.evaluate(() => Math.round(document.querySelector('.site-header').getBoundingClientRect().top));
    check('[mobile] cabeçalho continua fixo ao rolar (sticky)', top === 0, 'top=' + top);
    const navHidden = await page.evaluate(() => getComputedStyle(document.querySelector('#menu')).visibility);
    check('[mobile] menu fechado fica oculto (visibility:hidden)', navHidden === 'hidden', navHidden);
    await page.click('.menu-toggle');
    await page.waitForTimeout(350);
    check('[mobile] menu abre e aria-expanded=true', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'true');
    const box = await page.evaluate(() => { const r = document.querySelector('#menu').getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: innerWidth }; });
    check('[mobile] painel do menu cabe na tela', box.r <= box.w + 1 && box.l >= 0, JSON.stringify(box));
    check('[mobile] foco vai para o botão fechar', await page.evaluate(() => document.activeElement.classList.contains('nav-close')));
    await page.keyboard.press('Escape');
    await page.waitForTimeout(350);
    check('[mobile] Esc fecha o menu', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'false');
    await page.click('.menu-toggle'); await page.waitForTimeout(350);
    await page.click('.nav-backdrop', { position: { x: 10, y: 300 } }); await page.waitForTimeout(350);
    check('[mobile] clicar no fundo fecha o menu', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'false');
    await page.click('.menu-toggle'); await page.waitForTimeout(350);
    await page.click('#menu a.nav-link[href$="cintos.html"]');
    await page.waitForLoadState('load');
    check('[mobile] link do menu navega para Cintos', page.url().endsWith('categorias/cintos.html'), page.url());
    await ctx.close();
  }

  // 3) menu desktop: links em linha, sem sobreposição
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await ctx.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    const page = await ctx.newPage();
    await page.goto(BASE + 'index.html');
    const boxes = await page.evaluate(() => [...document.querySelectorAll('#menu a.nav-link')].map(a => { const r = a.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top)]; }));
    let ok = boxes.length === 6;
    for (let i = 1; i < boxes.length; i++) if (boxes[i][0] < boxes[i - 1][1] + 8 || Math.abs(boxes[i][2] - boxes[0][2]) > 4) ok = false;
    check('[desktop] 6 links do menu em uma linha, com espaçamento', ok, JSON.stringify(boxes));
    check('[desktop] botão de menu mobile escondido', await page.evaluate(() => getComputedStyle(document.querySelector('.menu-toggle')).display === 'none'));
    check('[desktop] busca visível no cabeçalho', await page.isVisible('.nav-search input'));
    await ctx.close();
  }

  // 4) produto -> carrinho -> revisão (mobile)
  {
    const ctx = await browser.newContext({ viewport: { width: 360, height: 740 }, isMobile: true, hasTouch: true });
    await ctx.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    const page = await ctx.newPage();
    await page.goto(BASE + 'produtos/cinto-muladeiro.html');
    await page.click('[data-add]');
    check('[produto] sem cor escolhida mostra aviso', (await page.textContent('[data-msg]')).includes('Escolha uma cor'));
    check('[produto] carrinho continua vazio', (await page.evaluate(() => localStorage.getItem('rk_cart_v1'))) === null);
    await page.check('input[name="cor"][value="Café"]', { force: true });
    await page.fill('#tam', '110');
    await page.click('[data-inc]'); await page.click('[data-inc]');
    check('[produto] quantidade sobe para 3', (await page.inputValue('#qtd')) === '3');
    await page.click('[data-add]');
    await page.waitForTimeout(150);
    check('[produto] badge do carrinho mostra 3', (await page.textContent('[data-cart-count]')) === '3');
    check('[produto] aviso "Adicionado ao carrinho"', (await page.textContent('#toast')).includes('Adicionado'));
    const stored = JSON.parse(await page.evaluate(() => localStorage.getItem('rk_cart_v1')));
    check('[produto] salvo no navegador só com id/cor/tam/qtd', JSON.stringify(stored) === JSON.stringify([{ id: 'cinto-muladeiro', cor: 'Café', tam: '110', qtd: 3 }]), JSON.stringify(stored));

    await page.goto(BASE + 'produtos/botina-couro.html');
    await page.fill('#tam', '40');
    await page.click('[data-add]');   // cor única já vem marcada
    check('[produto] cor única vem pré-selecionada e adiciona', (await page.textContent('[data-cart-count]')) === '4');

    await page.goto(BASE + 'carrinho.html');
    check('[carrinho] mostra 2 linhas', (await page.locator('.cart-item').count()) === 2);
    const tot = await page.textContent('[data-total]');
    check('[carrinho] total = 3 x 17,90 + 95,90 = R$ 149,60', tot.trim() === 'R$ 149,60', tot);
    await page.click('.cart-item:first-child [aria-label^="Aumentar"]');
    check('[carrinho] + aumenta quantidade e total (R$ 167,50)', (await page.textContent('[data-total]')).trim() === 'R$ 167,50');
    await page.fill('#c-nome', 'Cliente Teste');
    await page.click('[data-review]');
    const preview = await page.textContent('[data-preview]');
    check('[revisão] mensagem lista os produtos, cor e numeração', preview.includes('Cinto Muladeiro') && preview.includes('Cor: Café | Tamanho: 110') && preview.includes('Numeração: 40'), preview);
    check('[revisão] mensagem tem nome e total', preview.includes('Nome: Cliente Teste') && preview.includes('*Total do pedido:* R$ 167,50'));
    const href = await page.getAttribute('[data-send]', 'href');
    check('[revisão] botão abre wa.me do número principal', href.startsWith('https://wa.me/5516993367909?text='), href.slice(0, 60));
    await page.check('input[name="atendente"][value="segundo"]', { force: true });
    check('[revisão] trocar atendente muda o número', (await page.getAttribute('[data-send]', 'href')).startsWith('https://wa.me/5516993932642?text='));
    check('[revisão] link do WhatsApp abre na mesma aba (sem target=_blank)', (await page.getAttribute('[data-send]', 'target')) === null);
    // remover
    await page.click('.cart-item:last-child [aria-label^="Remover"]');
    check('[carrinho] remover tira o item', (await page.locator('.cart-item').count()) === 1);
    // atacado: 101 cintos
    await page.fill('.cart-item .qty-input', '101'); await page.dispatchEvent('.cart-item .qty-input', 'change');
    const unit = await page.textContent('.ci-price');
    check('[carrinho] 101 cintos aplica preço de atacado (R$ 15,90)', unit.includes('R$ 15,90') && unit.includes('atacado'), unit);
    check('[carrinho] total atacado = R$ 1.605,90', (await page.textContent('[data-total]')).trim() === 'R$ 1.605,90', await page.textContent('[data-total]'));
    await page.fill('.cart-item .qty-input', '100'); await page.dispatchEvent('.cart-item .qty-input', 'change');
    check('[carrinho] 100 cintos NÃO é atacado (acima de 100)', (await page.textContent('.ci-price')).includes('R$ 17,90'));
    // limpar (2 cliques)
    await page.click('[data-clear]'); await page.click('[data-clear]');
    check('[carrinho] limpar (confirmação em 2 cliques) esvazia', await page.isVisible('[data-cart-empty]'));
    await page.reload();
    check('[carrinho] continua vazio após recarregar', await page.isVisible('[data-cart-empty]'));
    await ctx.close();
  }

  // 5) catálogo: busca, filtros e ordenação
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    await ctx.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
    const page = await ctx.newPage();
    await page.goto(BASE + 'catalogo.html');
    const visible = () => page.evaluate(() => [...document.querySelectorAll('[data-card]')].filter(c => !c.hidden).map(c => c.dataset.id));
    check('[catálogo] mostra os 8 produtos', (await visible()).length === 8);
    await page.fill('#f-q', 'moletom');
    check('[catálogo] busca "moletom" -> 3 produtos', JSON.stringify((await visible()).sort()) === JSON.stringify(['calca-moletom', 'moletom-canguru', 'moletom-careca']), JSON.stringify(await visible()));
    await page.fill('#f-q', 'cafe');
    check('[catálogo] busca sem acento "cafe" acha cinto muladeiro/feminino/bolsa', (await visible()).length === 3, JSON.stringify(await visible()));
    await page.fill('#f-q', '');
    await page.selectOption('#f-cat', 'cintos');
    check('[catálogo] categoria cintos -> 3', (await visible()).length === 3);
    await page.fill('#f-pmin', '10');
    check('[catálogo] preço mínimo 10 em cintos -> só muladeiro', JSON.stringify(await visible()) === '["cinto-muladeiro"]', JSON.stringify(await visible()));
    check('[catálogo] contador atualiza', (await page.textContent('[data-count]')).trim() === '1 produto encontrado');
    check('[catálogo] URL guarda a categoria', page.url().includes('cat=cintos'));
    await page.click('.result-bar [data-reset]');
    check('[catálogo] limpar filtros volta a 8', (await visible()).length === 8);
    await page.check('input[name="f-cor"][value="branco"]', { force: true });
    check('[catálogo] cor branco -> 5 produtos', (await visible()).length === 5, JSON.stringify(await visible()));
    await page.uncheck('input[name="f-cor"][value="branco"]', { force: true });
    await page.check('input[name="f-cor"][value="marrom"]', { force: true });
    check('[catálogo] cor marrom inclui botina e cinto dupla-face', JSON.stringify((await visible()).sort()) === '["botina-couro","cinto-dupla-face"]', JSON.stringify(await visible()));
    await page.click('.result-bar [data-reset]');
    await page.selectOption('#f-sort', 'menor');
    const order = await page.evaluate(() => [...document.querySelectorAll('[data-card]')].map(c => +c.dataset.price));
    check('[catálogo] ordenar por menor preço', order.every((v, i) => i === 0 || v >= order[i - 1]), JSON.stringify(order));
    await page.selectOption('#f-sort', 'maior');
    const order2 = await page.evaluate(() => [...document.querySelectorAll('[data-card]')].map(c => +c.dataset.price));
    check('[catálogo] ordenar por maior preço', order2.every((v, i) => i === 0 || v <= order2[i - 1]));
    await page.fill('#f-q', 'xyz');
    check('[catálogo] sem resultado mostra mensagem', await page.isVisible('[data-empty]'));
    await page.goto(BASE + 'catalogo.html?q=bolsa&ordem=maior');
    check('[catálogo] busca vinda da URL (?q=bolsa)', JSON.stringify(await visible()) === '["bolsa-feminina-regulavel"]', JSON.stringify(await visible()));
    await page.goto(BASE + 'index.html');
    await page.fill('#nav-q', 'botina'); await page.press('#nav-q', 'Enter');
    await page.waitForLoadState('load');
    check('[busca do cabeçalho] leva ao catálogo filtrado', page.url().includes('catalogo.html?q=botina') && JSON.stringify(await visible()) === '["botina-couro"]', page.url());
    await ctx.close();
  }

  await browser.close();
  console.log(results.join('\n'));
  console.log(`\n${results.length - fails}/${results.length} verificações passaram`);
  process.exit(fails ? 1 : 0);
})().catch(e => { console.log('ERRO NO TESTE:', e); process.exit(2); });
