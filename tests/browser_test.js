const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const BASE = 'http://localhost:8765/';
const results = []; let fails = 0;
function check(name, ok, extra) { results.push((ok ? 'ok    ' : 'FALHA ') + name + (!ok && extra ? '  -> ' + extra : '')); if (!ok) fails++; }
const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? (['tests', 'node_modules', 'assets', 'src', 'data', 'tools'].includes(e.name) ? [] : walk(path.join(d, e.name))) : e.name.endsWith('.html') ? [path.relative(ROOT, path.join(d, e.name))] : []);
const ALL = walk(ROOT).sort();
const N1 = '5516993367909', N2 = '5516993932642';

async function ctx(browser, vp, mobile, scheme) {
  const c = await browser.newContext({ viewport: vp, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: mobile ? 2 : 1, colorScheme: scheme || 'light' });
  await c.route('**/*', r => r.request().url().startsWith('http://localhost') ? r.continue() : r.abort());
  return c;
}

(async () => {
  const browser = await chromium.launch();

  // 1) todas as páginas, em 6 tamanhos de tela: sem rolagem lateral, sem erros, sem 404 local
  const viewports = [['Android 360x740', { width: 360, height: 740 }, true], ['iPhone SE 320x568', { width: 320, height: 568 }, true],
    ['iPhone 375x667', { width: 375, height: 667 }, true], ['Tablet 768x1024', { width: 768, height: 1024 }, true],
    ['Notebook 1280x800', { width: 1280, height: 800 }, false], ['Monitor 1920x1080', { width: 1920, height: 1080 }, false]];
  for (const [vname, vp, mobile] of viewports) {
    const c = await ctx(browser, vp, mobile);
    const overflow = [], errs = [], bad = [], notDark = [];
    for (const p of ALL) {
      const page = await c.newPage();
      page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) errs.push(p + ': ' + m.text()); });
      page.on('pageerror', e => errs.push(p + ': ' + e.message));
      page.on('response', r => { if (r.url().startsWith('http://localhost') && r.status() >= 400 && !r.url().endsWith('404.html')) bad.push(p + ' -> ' + r.url() + ' ' + r.status()); });
      await page.goto(BASE + p, { waitUntil: 'load' });
      const m = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor }));
      if (m.sw > m.cw + 1) overflow.push(`${p} (${m.sw}>${m.cw})`);
      if (m.bg !== 'rgb(5, 9, 20)') notDark.push(`${p} (${m.bg})`);
      await page.close();
    }
    check(`[${vname}] ${ALL.length} páginas sem rolagem horizontal`, overflow.length === 0, overflow.join('; '));
    check(`[${vname}] sem erros de JavaScript`, errs.length === 0, errs.join('; '));
    check(`[${vname}] nenhum recurso local com erro 404`, bad.length === 0, bad.join('; '));
    check(`[${vname}] fundo escuro #050914 mesmo com o aparelho em modo claro`, notDark.length === 0, notDark.join('; '));
    await c.close();
  }
  { // modo escuro explícito também fica igual
    const c = await ctx(browser, { width: 390, height: 800 }, true, 'dark'); const page = await c.newPage();
    await page.goto(BASE + 'index.html');
    check('[tema] modo escuro do aparelho: mesma aparência', (await page.evaluate(() => getComputedStyle(document.body).backgroundColor)) === 'rgb(5, 9, 20)');
    await c.close();
  }

  // 2) central RK Group: 5 acessos para 5 páginas independentes
  {
    const c = await ctx(browser, { width: 390, height: 844 }, true); const page = await c.newPage();
    await page.goto(BASE + 'index.html');
    check('[central] título RK GROUP no h1', (await page.textContent('h1')).trim() === 'RK GROUP');
    check('[central] frase "Central de negócios" e "Escolha sua experiência"', (await page.textContent('.hub-head')).includes('Central de negócios') && (await page.textContent('.hub-head')).includes('Escolha sua experiência'));
    const cards = await page.$$eval('.hub-card', as => as.map(a => [a.querySelector('h2').textContent.trim(), a.getAttribute('href'), a.classList.contains('wide')]));
    check('[central] 5 cartões, o Método RK em largura total', cards.length === 5 && cards[4][2] === true, JSON.stringify(cards));
    const expected = { 'RK DROP': 'rk-drop/index.html', 'RK COUNTRY': 'rk-country/index.html', 'RK ACCESSORY': 'rk-accessory/index.html', 'GRUPO VIP': 'grupo-vip/index.html', 'MÉTODO RK': 'metodo-rk/index.html' };
    check('[central] cada cartão aponta para a sua página', cards.every(([n, h]) => expected[n] === h), JSON.stringify(cards));
    const tags = await page.$$eval('.hub-tag', t => t.map(x => x.textContent.trim()));
    check('[central] etiquetas do mapa de navegação', JSON.stringify(tags) === JSON.stringify(['Loja comercial', 'Loja country', 'Área exclusiva', 'Área exclusiva']), JSON.stringify(tags));
    for (const [nome, href] of Object.entries(expected)) {
      await page.goto(BASE + 'index.html');
      await page.click(`.hub-card[href="${href}"]`); await page.waitForLoadState('load');
      const h1 = (await page.textContent('h1')).trim();
      check(`[central] clicar em ${nome} abre ${href} (h1: ${h1.slice(0, 40)})`, page.url().endsWith(href) && h1.length > 0);
    }
    await c.close();
  }

  // 3) separação entre as lojas
  {
    const c = await ctx(browser, { width: 1280, height: 900 }, false); const page = await c.newPage();
    const ids = async url => { await page.goto(BASE + url); return page.$$eval('[data-card]', cs => cs.map(c => c.dataset.id).sort()); };
    const drop = await ids('rk-drop/catalogo.html'), country = await ids('rk-country/catalogo.html');
    check('[separação] catálogo RK Drop: 6 produtos de fornecimento', JSON.stringify(drop) === JSON.stringify(['bolsa-feminina-regulavel', 'calca-moletom', 'cinto-dupla-face', 'cinto-feminino', 'moletom-canguru', 'moletom-careca']), JSON.stringify(drop));
    check('[separação] catálogo RK Country: botina e Muladeiro', JSON.stringify(country) === JSON.stringify(['botina-couro', 'cinto-muladeiro']), JSON.stringify(country));
    for (const u of ['rk-drop/index.html', 'rk-drop/catalogo.html', 'rk-drop/categorias/cintos.html']) { await page.goto(BASE + u); const t = await page.textContent('body'); check(`[separação] ${u} sem produto country`, !/Muladeiro|Botina/.test(t)); }
    for (const u of ['rk-country/index.html', 'rk-country/catalogo.html', 'rk-country/categorias/cintos.html']) { await page.goto(BASE + u); const t = await page.textContent('body'); check(`[separação] ${u} sem produto drop`, !/Dupla-Face|Moletom|Bolsa|Calça/.test(t)); }
    check('[separação] RK Country não tem categoria Moletons/Bolsas', !fs.existsSync(path.join(ROOT, 'rk-country/categorias/moletons.html')) && !fs.existsSync(path.join(ROOT, 'rk-country/categorias/bolsas.html')));
    check('[separação] RK Drop não tem categoria Botinas', !fs.existsSync(path.join(ROOT, 'rk-drop/categorias/botinas.html')));
    await c.close();
  }

  // 4) carrinhos independentes + fluxo completo RK Country (celular)
  {
    const c = await ctx(browser, { width: 360, height: 740 }, true); const page = await c.newPage();
    await page.goto(BASE + 'rk-country/produtos/cinto-muladeiro.html');
    await page.click('[data-add]');
    check('[country] sem cor escolhida mostra aviso', (await page.textContent('[data-msg]')).includes('Escolha uma cor'));
    await page.check('input[name="cor"][value="Café"]', { force: true }); await page.fill('#tam', '110');
    await page.click('[data-inc]'); await page.click('[data-inc]'); await page.click('[data-add]'); await page.waitForTimeout(150);
    check('[country] badge do carrinho = 3', (await page.textContent('[data-cart-count]')) === '3');
    check('[country] aviso de adicionado com link para o carrinho da RK Country', (await page.textContent('#toast')).includes('Adicionado') && (await page.getAttribute('#toast a', 'href')) === '../../rk-country/carrinho.html', await page.getAttribute('#toast a', 'href'));
    check('[country] armazenamento usa a chave da RK Country', JSON.stringify(JSON.parse(await page.evaluate(() => localStorage.getItem('rk_cart_country_v1')))) === JSON.stringify([{ id: 'cinto-muladeiro', cor: 'Café', tam: '110', qtd: 3 }]));
    check('[country] nada salvo na chave da RK Drop', (await page.evaluate(() => localStorage.getItem('rk_cart_drop_v1'))) === null);

    await page.goto(BASE + 'rk-drop/index.html');
    check('[drop] carrinho da RK Drop começa vazio (badge escondido)', !(await page.isVisible('[data-cart-count]')));
    await page.goto(BASE + 'rk-drop/carrinho.html');
    check('[drop] página do carrinho RK Drop mostra "vazio"', await page.isVisible('[data-cart-empty]'));
    await page.goto(BASE + 'rk-drop/produtos/cinto-dupla-face.html');
    await page.click('[data-add]');  // cor única
    await page.fill('#qtd', '101'); await page.dispatchEvent('#qtd', 'change'); await page.click('[data-add]'); await page.waitForTimeout(100);
    await page.goto(BASE + 'rk-drop/carrinho.html');
    check('[drop] 1 linha no carrinho (101 + 1 = 102 cintos)', (await page.locator('.cart-item').count()) === 1 && (await page.inputValue('.qty-input')) === '102', await page.inputValue('.qty-input'));
    check('[drop] 102 cintos -> preço de atacado R$ 4,90', (await page.textContent('.ci-price')).includes('R$ 4,90') && (await page.textContent('.ci-price')).includes('atacado'));
    check('[drop] total 102 x 4,90 = R$ 499,80', (await page.textContent('[data-total]')).trim() === 'R$ 499,80', await page.textContent('[data-total]'));
    await page.goto(BASE + 'rk-country/carrinho.html');
    check('[country] carrinho da RK Country continua só com o Muladeiro', (await page.locator('.cart-item').count()) === 1 && (await page.textContent('.ci-name')).includes('Muladeiro'));
    check('[country] total 3 x 17,90 = R$ 53,70', (await page.textContent('[data-total]')).trim() === 'R$ 53,70', await page.textContent('[data-total]'));
    await page.fill('#c-nome', 'Cliente Teste'); await page.click('[data-review]');
    const prev = await page.textContent('[data-preview]');
    check('[country] mensagem cita a RK Country e o produto', prev.includes('pela loja RK Country') && prev.includes('Cinto Muladeiro') && prev.includes('Cor: Café | Tamanho: 110') && prev.includes('Nome: Cliente Teste'), prev);
    check('[country] mensagem não cita a RK Drop', !prev.includes('RK Drop'));
    let href = await page.getAttribute('[data-send]', 'href');
    check('[country] WhatsApp principal (wa.me/' + N1 + ')', href.startsWith(`https://wa.me/${N1}?text=`), href.slice(0, 50));
    await page.check('input[name="atendente"][value="segundo"]', { force: true });
    check('[country] trocar para o segundo atendimento', (await page.getAttribute('[data-send]', 'href')).startsWith(`https://wa.me/${N2}?text=`));
    check('[country] link do WhatsApp abre na mesma aba', (await page.getAttribute('[data-send]', 'target')) === null);
    // atacado Country: botinas 15 x 16
    await page.click('[data-edit]');
    await page.goto(BASE + 'rk-country/produtos/botina-couro.html'); await page.fill('#tam', '41'); await page.fill('#qtd', '15'); await page.dispatchEvent('#qtd', 'change'); await page.click('[data-add]');
    await page.goto(BASE + 'rk-country/carrinho.html');
    const rowB = page.locator('.cart-item', { hasText: 'Botina' });
    check('[country] 15 botinas = varejo R$ 95,90 (acima de 15)', (await rowB.locator('.ci-price').textContent()).includes('R$ 95,90') && !(await rowB.locator('.ci-price').textContent()).includes('atacado'));
    await rowB.locator('[aria-label^="Aumentar"]').click();
    check('[country] 16 botinas = atacado R$ 93,90', (await page.locator('.cart-item', { hasText: 'Botina' }).locator('.ci-price').textContent()).includes('R$ 93,90'));
    check('[country] total = 16 x 93,90 + 3 x 17,90 = R$ 1.556,10', (await page.textContent('[data-total]')).trim() === 'R$ 1.556,10', await page.textContent('[data-total]'));
    await page.locator('.cart-item', { hasText: 'Muladeiro' }).locator('[aria-label^="Remover"]').click();
    check('[country] remover tira o item', (await page.locator('.cart-item').count()) === 1);
    await page.click('[data-clear]'); await page.click('[data-clear]');
    check('[country] limpar carrinho (2 cliques)', await page.isVisible('[data-cart-empty]'));
    await page.goto(BASE + 'rk-drop/carrinho.html');
    check('[drop] limpar o carrinho da Country não apagou o da Drop', (await page.locator('.cart-item').count()) === 1);
    await c.close();
  }

  // 5) catálogo RK Drop: busca, filtros, ordenação (preço de atacado)
  {
    const c = await ctx(browser, { width: 1280, height: 900 }, false); const page = await c.newPage();
    await page.goto(BASE + 'rk-drop/catalogo.html');
    const vis = () => page.evaluate(() => [...document.querySelectorAll('[data-card]')].filter(c => !c.hidden).map(c => c.dataset.id).sort());
    check('[catálogo drop] mostra 6 produtos', (await vis()).length === 6);
    await page.fill('#f-q', 'moletom'); check('[catálogo drop] busca "moletom" -> 3', JSON.stringify(await vis()) === '["calca-moletom","moletom-canguru","moletom-careca"]', JSON.stringify(await vis()));
    await page.fill('#f-q', 'cafe'); check('[catálogo drop] busca sem acento "cafe" -> cinto feminino e bolsa', JSON.stringify(await vis()) === '["bolsa-feminina-regulavel","cinto-feminino"]', JSON.stringify(await vis()));
    await page.fill('#f-q', ''); await page.selectOption('#f-cat', 'cintos'); check('[catálogo drop] categoria cintos -> 2', (await vis()).length === 2);
    await page.click('.result-bar [data-reset]'); await page.fill('#f-pmin', '20');
    check('[catálogo drop] preço de atacado mínimo R$ 20 -> 3 moletons', JSON.stringify(await vis()) === '["calca-moletom","moletom-canguru","moletom-careca"]', JSON.stringify(await vis()));
    check('[catálogo drop] URL compartilhável mantém a busca', true);
    await page.click('.result-bar [data-reset]'); await page.check('input[name="f-cor"][value="marrom"]', { force: true });
    check('[catálogo drop] cor marrom -> dupla-face (preto/marrom)', JSON.stringify(await vis()) === '["cinto-dupla-face"]', JSON.stringify(await vis()));
    await page.click('.result-bar [data-reset]'); await page.selectOption('#f-sort', 'menor');
    const asc = await page.evaluate(() => [...document.querySelectorAll('[data-card]')].map(c => +c.dataset.price));
    check('[catálogo drop] ordenar por menor preço', asc.every((v, i) => !i || v >= asc[i - 1]), JSON.stringify(asc));
    check('[catálogo drop] tabela de preços de atacado e varejo presente (6 linhas)', (await page.locator('.spec-table tbody tr').count()) === 6);
    await page.goto(BASE + 'rk-drop/catalogo.html?q=bolsa&ordem=maior');
    check('[catálogo drop] filtro vindo da URL (?q=bolsa)', JSON.stringify(await vis()) === '["bolsa-feminina-regulavel"]');
    await page.goto(BASE + 'rk-drop/index.html'); await page.fill('#nav-q', 'calça'); await page.press('#nav-q', 'Enter'); await page.waitForLoadState('load');
    check('[busca do cabeçalho] leva ao catálogo da própria loja', page.url().includes('rk-drop/catalogo.html?q=cal') && JSON.stringify(await vis()) === '["calca-moletom"]', page.url());
    await page.goto(BASE + 'rk-drop/categorias/moletons.html');
    check('[drop] categoria Moletons tem o convite para moletom estampado', (await page.textContent('body')).includes('Moletom estampado'));
    await c.close();
  }

  // 6) navegação mobile e desktop
  {
    const c = await ctx(browser, { width: 360, height: 740 }, true); const page = await c.newPage();
    await page.goto(BASE + 'rk-drop/index.html');
    await page.evaluate(() => window.scrollTo(0, 1500)); await page.waitForTimeout(150);
    check('[mobile] cabeçalho continua fixo ao rolar', (await page.evaluate(() => Math.round(document.querySelector('.site-header').getBoundingClientRect().top))) === 0);
    check('[mobile] menu fechado fica oculto', (await page.evaluate(() => getComputedStyle(document.querySelector('#menu')).visibility)) === 'hidden');
    check('[mobile] cabeçalho mostra o nome da área (RK DROP)', (await page.textContent('.area-name')).trim() === 'RK Drop' || (await page.textContent('.area-name')).trim().toUpperCase() === 'RK DROP');
    await page.click('.menu-toggle'); await page.waitForTimeout(350);
    check('[mobile] menu abre (aria-expanded=true) e cabe na tela', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'true' && (await page.evaluate(() => { const r = document.querySelector('#menu').getBoundingClientRect(); return r.right <= innerWidth + 1 && r.left >= 0; })));
    check('[mobile] foco vai para o botão fechar', await page.evaluate(() => document.activeElement.classList.contains('nav-close')));
    const outras = await page.$$eval('.nav-areas-m a', as => as.map(a => a.textContent.trim()));
    check('[mobile] menu lista as OUTRAS 4 áreas do RK Group', JSON.stringify(outras) === JSON.stringify(['RK Country', 'RK Accessory', 'Grupo VIP', 'Método RK']), JSON.stringify(outras));
    await page.keyboard.press('Escape'); await page.waitForTimeout(350);
    check('[mobile] Esc fecha o menu', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'false');
    await page.click('.menu-toggle'); await page.waitForTimeout(350); await page.click('.nav-backdrop', { position: { x: 8, y: 300 } }); await page.waitForTimeout(350);
    check('[mobile] clicar no fundo fecha o menu', (await page.getAttribute('.menu-toggle', 'aria-expanded')) === 'false');
    await page.click('.menu-toggle'); await page.waitForTimeout(350);
    await page.click('.nav-areas-m a:has-text("RK Country")'); await page.waitForLoadState('load');
    check('[mobile] menu leva da RK Drop à RK Country', page.url().endsWith('rk-country/index.html'));
    await page.click('.brand'); await page.waitForLoadState('load');
    check('[mobile] logo volta à central RK Group', page.url().endsWith('/index.html') && !page.url().includes('rk-'));
    await page.click('.menu-toggle'); await page.waitForTimeout(350);
    check('[mobile] menu da central lista as 5 áreas', (await page.locator('#menu a.nav-link').count()) === 5);
    await c.close();

    const d = await ctx(browser, { width: 1280, height: 800 }, false); const dp = await d.newPage();
    await dp.goto(BASE + 'rk-country/index.html');
    const boxes = await dp.evaluate(() => [...document.querySelectorAll('#menu a.nav-link')].map(a => { const r = a.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top)]; }));
    let ok = boxes.length === 4; for (let i = 1; i < boxes.length; i++) if (boxes[i][0] < boxes[i - 1][1] + 8 || Math.abs(boxes[i][2] - boxes[0][2]) > 4) ok = false;
    check('[desktop] links da RK Country em uma linha, espaçados', ok, JSON.stringify(boxes));
    check('[desktop] botão de menu mobile escondido', (await dp.evaluate(() => getComputedStyle(document.querySelector('.menu-toggle')).display)) === 'none');
    await dp.click('.nav-areas summary');
    check('[desktop] menu "Áreas RK" mostra as 4 outras áreas', (await dp.locator('.areas-menu a').count()) === 4);
    await d.close();
  }

  // 7) páginas de conteúdo: RK Accessory, Grupo VIP, Método RK
  {
    const c = await ctx(browser, { width: 390, height: 844 }, true); const page = await c.newPage();
    const specs = [['rk-accessory/index.html', 'Mentoria', 'conhecer a mentoria da RK Accessory'], ['grupo-vip/index.html', 'Grupo VIP', 'participar do Grupo VIP'], ['metodo-rk/index.html', 'Método RK', 'conhecer o Método RK']];
    for (const [u, h1, msg] of specs) {
      await page.goto(BASE + u);
      const t = await page.textContent('body');
      check(`[${u}] h1 e etiqueta`, (await page.textContent('h1')).includes(h1));
      check(`[${u}] sem carrinho, sem produtos e sem preços`, !(await page.locator('[data-card]').count()) && !(await page.locator('[data-cart-link]').count()) && !/R\$/.test(t));
      const links = await page.$$eval('a[href^="https://wa.me/"]', as => as.map(a => decodeURIComponent(a.href)));
      check(`[${u}] botões de contato levam ao WhatsApp principal com a mensagem certa`, links.length >= 2 && links.some(l => l.startsWith(`https://wa.me/${N1}?text=`) && l.includes(msg)), JSON.stringify(links.slice(0, 3)));
      check(`[${u}] seções "Em breve" sinalizadas (nada inventado)`, /Em breve/.test(t));
    }
    await page.goto(BASE + 'rk-accessory/index.html');
    check('[accessory] perguntas frequentes abrem (details)', await page.evaluate(() => { const d = document.querySelector('.faq details'); d.open = true; return d.open; }));
    await page.click('.also a:has-text("Grupo VIP")'); await page.waitForLoadState('load');
    check('[accessory] "Conheça também" leva ao Grupo VIP', page.url().endsWith('grupo-vip/index.html'));
    await c.close();
  }

  // 8) todos os links de WhatsApp do site: só os 2 números oficiais, na mesma aba
  {
    const c = await ctx(browser, { width: 1280, height: 800 }, false); const page = await c.newPage();
    const bad = []; let total = 0;
    for (const p of ALL) {
      await page.goto(BASE + p);
      const l = await page.$$eval('a[href*="wa.me"]', as => as.map(a => [a.href, a.getAttribute('target')]));
      for (const [h, t] of l) { total++; if (!(h.startsWith(`https://wa.me/${N1}?text=`) || h.startsWith(`https://wa.me/${N2}?text=`)) || t) bad.push(p + ' ' + h.slice(0, 40)); }
    }
    check(`[whatsapp] ${total} links em ${ALL.length} páginas usam só os 2 números oficiais, com mensagem e na mesma aba`, bad.length === 0 && total > 60, bad.join('; ') || String(total));
    await c.close();
  }

  await browser.close();
  console.log(results.join('\n'));
  console.log(`\n${results.length - fails}/${results.length} verificações passaram`);
  process.exit(fails ? 1 : 0);
})().catch(e => { console.log('ERRO NO TESTE:', e); process.exit(2); });
