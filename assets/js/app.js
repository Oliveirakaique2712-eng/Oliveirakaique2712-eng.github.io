/* RK Country Shop — interface: menu, catálogo, produto e carrinho.
 * Depende de assets/js/products-data.js (RK_DATA) e assets/js/cart-core.js (RKCart).
 * Todo texto dinâmico é inserido com textContent/createTextNode (nunca innerHTML). */
(function () {
  'use strict';

  var D = window.RK_DATA, C = window.RKCart;
  var SHOP = !!(D && C);   // só as páginas das lojas (RK Drop / RK Country) têm catálogo e carrinho

  var ROOT = document.documentElement.getAttribute('data-root') || '';
  var SINGULAR = { 'peças': 'peça', 'pares': 'par' };
  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  // Criador de elementos: h('li', {class:'x', onclick:fn}, ['texto', outroEl])
  function h(tag, props, kids) {
    var el = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      var v = props[k];
      if (v == null || v === false) return;
      if (k === 'class') el.className = v;
      else if (k.indexOf('on') === 0 && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
    });
    (kids || []).forEach(function (c) {
      if (c == null) return;
      el.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    });
    return el;
  }

  /* ---------- armazenamento (com fallback em memória) ---------- */
  var memory = {};
  var storage = (function () {
    try {
      var k = '__rk_test';
      window.localStorage.setItem(k, '1');
      window.localStorage.removeItem(k);
      return window.localStorage;
    } catch (e) {
      return {
        getItem: function (k) { return Object.prototype.hasOwnProperty.call(memory, k) ? memory[k] : null; },
        setItem: function (k, v) { memory[k] = String(v); },
        removeItem: function (k) { delete memory[k]; }
      };
    }
  })();

  var lines = SHOP ? C.load(storage, D) : [];

  function commit(next) {
    lines = next;
    C.save(storage, lines, D);
    refreshBadge();
  }

  function refreshBadge() {
    if (!SHOP) return;
    var n = C.totalQty(lines);
    $$('[data-cart-count]').forEach(function (el) {
      el.textContent = n > 99 ? '99+' : String(n);
      el.hidden = n === 0;
    });
    $$('[data-cart-link]').forEach(function (a) {
      a.setAttribute('aria-label', 'Carrinho, ' + n + (n === 1 ? ' item' : ' itens'));
    });
  }

  /* ---------- aviso (toast) ---------- */
  var toastEl = $('#toast');
  var toastTimer;
  function toast(msg, linkText, linkHref) {
    if (!toastEl) return;
    toastEl.textContent = '';
    toastEl.appendChild(document.createTextNode(msg + ' '));
    if (linkText) toastEl.appendChild(h('a', { href: linkHref }, [linkText]));
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 4500);
  }

  /* ---------- menu mobile ---------- */
  function initNav() {
    var btn = $('.menu-toggle'), nav = $('#menu'), back = $('.nav-backdrop'), closeBtn = $('.nav-close');
    if (!btn || !nav || !back) return;
    var rootEl = document.documentElement;

    function open() {
      nav.classList.add('is-open');
      back.classList.add('is-open');
      btn.setAttribute('aria-expanded', 'true');
      btn.setAttribute('aria-label', 'Fechar menu');
      rootEl.classList.add('nav-open');
      if (closeBtn) closeBtn.focus();
    }
    function close(refocus) {
      if (!nav.classList.contains('is-open')) return;
      nav.classList.remove('is-open');
      back.classList.remove('is-open');
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-label', 'Abrir menu');
      rootEl.classList.remove('nav-open');
      if (refocus) btn.focus();
    }

    btn.addEventListener('click', function () { nav.classList.contains('is-open') ? close(true) : open(); });
    back.addEventListener('click', function () { close(true); });
    if (closeBtn) closeBtn.addEventListener('click', function () { close(true); });
    $$('a', nav).forEach(function (a) { a.addEventListener('click', function () { close(false); }); });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { close(true); return; }
      if (e.key === 'Tab' && nav.classList.contains('is-open')) {   // mantém o foco dentro do menu aberto
        var f = $$('a[href], button:not([disabled]), input:not([disabled])', nav).filter(function (x) { return x.offsetParent !== null; });
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    window.addEventListener('resize', function () { if (window.innerWidth > 980) close(false); });
  }

  /* ---------- catálogo: busca, filtros e ordenação ---------- */
  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  function initCatalog() {
    var wrap = $('[data-catalog]');
    if (!wrap) return;
    var grid = $('[data-grid]', wrap);
    var cards = $$('[data-card]', grid);
    var q = $('#f-q'), cat = $('#f-cat'), sort = $('#f-sort'), pmin = $('#f-pmin'), pmax = $('#f-pmax');
    var colors = $$('input[name="f-cor"]', wrap);
    var flagBtns = $$('[data-flag]', wrap);
    var count = $('[data-count]', wrap), empty = $('[data-empty]', wrap);
    var panel = $('.filter-panel', wrap);
    var lock = wrap.getAttribute('data-lock-cat') || '';
    var flag = '';

    // estado inicial a partir da URL (links compartilháveis)
    var params;
    try { params = new URLSearchParams(window.location.search); } catch (e) { params = null; }
    function param(k) { return params ? (params.get(k) || '') : ''; }
    if (q && param('q')) q.value = param('q').slice(0, 80);
    if (cat && param('cat')) cat.value = param('cat');
    if (sort && param('ordem')) sort.value = param('ordem');
    if (cat && cat.value !== param('cat') && param('cat')) cat.value = '';
    flag = param('flag');
    if (!flagBtns.some(function (b) { return b.getAttribute('data-flag') === flag; })) flag = '';

    var hasFilters = !!(param('q') || param('cat') || param('ordem') || flag);
    if (panel && window.innerWidth < 720 && !hasFilters) panel.open = false;

    function paintFlags() {
      flagBtns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-flag') === flag ? 'true' : 'false'); });
    }

    function apply() {
      var terms = norm(q ? q.value : '').split(/\s+/).filter(Boolean);
      var c = lock || (cat ? cat.value : '');
      var min = pmin ? parseFloat(String(pmin.value).replace(',', '.')) : NaN;
      var max = pmax ? parseFloat(String(pmax.value).replace(',', '.')) : NaN;
      var chosen = colors.filter(function (i) { return i.checked; }).map(function (i) { return i.value; });
      var shown = 0;

      cards.forEach(function (card) {
        var ok = true;
        var busca = card.getAttribute('data-busca') || '';
        terms.forEach(function (t) { if (busca.indexOf(t) === -1) ok = false; });
        if (c && card.getAttribute('data-cat') !== c) ok = false;
        var price = parseInt(card.getAttribute('data-price'), 10) / 100;
        if (!isNaN(min) && price < min) ok = false;
        if (!isNaN(max) && price > max) ok = false;
        if (chosen.length) {
          var cc = (card.getAttribute('data-cores') || '').split(' ');
          if (!chosen.some(function (x) { return cc.indexOf(x) !== -1; })) ok = false;
        }
        if (flag && (card.getAttribute('data-flags') || '').split(' ').indexOf(flag) === -1) ok = false;
        card.hidden = !ok;
        if (ok) shown++;
      });

      var mode = sort ? sort.value : 'relevancia';
      var ordered = cards.slice().sort(function (a, b) {
        var pa = parseInt(a.getAttribute('data-price'), 10), pb = parseInt(b.getAttribute('data-price'), 10);
        if (mode === 'menor') return pa - pb;
        if (mode === 'maior') return pb - pa;
        if (mode === 'nome') return (a.getAttribute('data-nome') || '').localeCompare(b.getAttribute('data-nome') || '', 'pt-BR');
        return parseInt(a.getAttribute('data-order'), 10) - parseInt(b.getAttribute('data-order'), 10);
      });
      ordered.forEach(function (n) { grid.appendChild(n); });

      if (count) count.textContent = shown + (shown === 1 ? ' produto encontrado' : ' produtos encontrados');
      if (empty) empty.hidden = shown !== 0;
      paintFlags();

      try {   // mantém a URL compartilhável (busca, categoria, ordem e destaque)
        var usp = new URLSearchParams();
        if (q && q.value.trim()) usp.set('q', q.value.trim());
        if (!lock && cat && cat.value) usp.set('cat', cat.value);
        if (sort && sort.value !== 'relevancia') usp.set('ordem', sort.value);
        if (flag) usp.set('flag', flag);
        var qs = usp.toString();
        window.history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : ''));
      } catch (e) { /* ambiente sem history API */ }
    }

    function resetAll() {
      if (q) q.value = '';
      if (cat) cat.value = '';
      if (sort) sort.value = 'relevancia';
      if (pmin) pmin.value = '';
      if (pmax) pmax.value = '';
      colors.forEach(function (i) { i.checked = false; });
      flag = '';
      apply();
    }

    [q, pmin, pmax].forEach(function (el) { if (el) el.addEventListener('input', apply); });
    [cat, sort].forEach(function (el) { if (el) el.addEventListener('change', apply); });
    colors.forEach(function (el) { el.addEventListener('change', apply); });
    flagBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        var f = b.getAttribute('data-flag');
        flag = flag === f ? '' : f;
        apply();
      });
    });
    $$('[data-reset]', wrap).forEach(function (b) { b.addEventListener('click', resetAll); });
    var form = $('form', wrap);
    if (form) form.addEventListener('submit', function (e) { e.preventDefault(); apply(); });
    apply();
  }

  /* ---------- página de produto ---------- */
  function initProduct() {
    var rootEl = $('[data-product]');
    if (!rootEl) return;
    var id = rootEl.getAttribute('data-id');
    var p = D.produtos[id];
    if (!p) return;
    var form = $('[data-buy-form]', rootEl), msg = $('[data-msg]', rootEl);
    if (!form) return;
    var qty = $('#qtd', form), tam = $('#tam', form);

    function clampQty() {
      var n = parseInt(qty.value, 10);
      if (!(n >= 1)) n = 1;
      if (n > C.MAX_QTY) n = C.MAX_QTY;
      qty.value = String(n);
    }
    $('[data-dec]', form).addEventListener('click', function () { qty.value = String((parseInt(qty.value, 10) || 1) - 1); clampQty(); });
    $('[data-inc]', form).addEventListener('click', function () { qty.value = String((parseInt(qty.value, 10) || 0) + 1); clampQty(); });
    qty.addEventListener('change', clampQty);

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      msg.textContent = '';
      var corInput = $('input[name="cor"]:checked', form);
      if (p.cores.length > 1 && !corInput) {
        msg.textContent = 'Escolha uma cor para continuar.';
        var first = $('input[name="cor"]', form);
        if (first) first.focus();
        return;
      }
      clampQty();
      var cor = corInput ? corInput.value : (p.cores[0] || '');
      commit(C.addLine(lines, { id: id, cor: cor, tam: tam ? tam.value : '', qtd: parseInt(qty.value, 10) }, D));
      toast('Adicionado ao carrinho.', 'Ver carrinho', ROOT + (D.cartUrl || 'carrinho.html'));
      qty.value = '1';
    });

    // galeria
    var main = $('[data-main-img]', rootEl);
    var thumbs = $$('[data-thumb]', rootEl);
    thumbs.forEach(function (t) {
      t.addEventListener('click', function () {
        if (!main) return;
        main.setAttribute('src', t.getAttribute('data-src'));
        if (t.getAttribute('data-srcset')) main.setAttribute('srcset', t.getAttribute('data-srcset')); else main.removeAttribute('srcset');
        main.setAttribute('alt', t.getAttribute('data-alt') || '');
        thumbs.forEach(function (x) { x.setAttribute('aria-current', x === t ? 'true' : 'false'); });
      });
    });
  }

  /* ---------- carrinho ---------- */
  function initCart() {
    var rootEl = $('[data-cart]');
    if (!rootEl) return;
    var empty = $('[data-cart-empty]', rootEl), filled = $('[data-cart-filled]', rootEl);
    var list = $('[data-cart-list]', rootEl), wh = $('[data-wh]', rootEl);
    var subtotal = $('[data-subtotal]', rootEl), total = $('[data-total]', rootEl);
    var nome = $('#c-nome', rootEl), obs = $('#c-obs', rootEl);
    var panel = $('[data-review-panel]', rootEl), preview = $('[data-preview]', rootEl);
    var warn = $('[data-warn]', rootEl), send = $('[data-send]', rootEl);
    var reviewBtn = $('[data-review]', rootEl), editBtn = $('[data-edit]', rootEl);
    var copyBtn = $('[data-copy]', rootEl), clearBtn = $('[data-clear]', rootEl);
    var reviewing = false, clearTimer;

    function attendant() {
      var r = $('input[name="atendente"]:checked', rootEl);
      var id = r ? r.value : D.site.atendentes[0].id;
      return D.site.atendentes.filter(function (a) { return a.id === id; })[0] || D.site.atendentes[0];
    }

    function itemEl(it, i) {
      var p = it.produto, l = it.linha;
      var det = [];
      if (l.cor) det.push(l.cor);
      if (p.pedeTamanho && l.tam) det.push((p.rotuloTamanho || 'Tamanho') + ': ' + l.tam);

      var thumb = p.img
        ? h('img', { src: ROOT + p.img, alt: '', width: '72', height: '90', loading: 'lazy', decoding: 'async' })
        : h('span', { class: 'ci-ph', 'aria-hidden': 'true' });

      var qtyInput = h('input', {
        type: 'number', min: '1', max: String(C.MAX_QTY), value: String(l.qtd), inputmode: 'numeric',
        class: 'qty-input', 'aria-label': 'Quantidade de ' + p.nome,
        onchange: function () { commit(C.setQty(lines, i, qtyInput.value)); render(); }
      });
      var dec = h('button', {
        type: 'button', 'aria-label': 'Diminuir quantidade de ' + p.nome,
        onclick: function () { commit(C.setQty(lines, i, l.qtd - 1)); render(); }
      }, ['−']);
      var inc = h('button', {
        type: 'button', 'aria-label': 'Aumentar quantidade de ' + p.nome,
        onclick: function () { commit(C.setQty(lines, i, l.qtd + 1)); render(); }
      }, ['+']);
      var remove = h('button', {
        type: 'button', class: 'link-btn', 'aria-label': 'Remover ' + p.nome + ' do carrinho',
        onclick: function () { commit(C.removeAt(lines, i)); render(); }
      }, ['Remover']);

      return h('li', { class: 'cart-item' }, [
        h('div', { class: 'ci-thumb' }, [thumb]),
        h('div', { class: 'ci-main' }, [
          h('a', { href: ROOT + p.url, class: 'ci-name' }, [p.nome]),
          h('p', { class: 'ci-det' }, [det.join(' · ')]),
          h('p', { class: 'ci-price' }, [C.formatBRL(it.unit) + ' cada' + (it.atacado ? ' · preço de atacado' : '')])
        ]),
        h('div', { class: 'ci-actions' }, [
          h('div', { class: 'qty' }, [dec, qtyInput, inc]),
          h('p', { class: 'ci-total' }, [C.formatBRL(it.total)]),
          remove
        ])
      ]);
    }

    function renderReview(pr) {
      var text = C.buildMessage(pr, { nome: nome ? nome.value : '', obs: obs ? obs.value : '' }, D);
      preview.textContent = text;
      var url = C.waUrl(attendant().telefone, text);
      send.setAttribute('href', url);
      warn.hidden = url.length <= 1900;
    }

    function render() {
      var has = lines.length > 0;
      empty.hidden = has;
      filled.hidden = !has;
      if (!has) { reviewing = false; panel.hidden = true; return; }

      var pr = C.price(lines, D);
      list.textContent = '';
      pr.items.forEach(function (it, i) { list.appendChild(itemEl(it, i)); });
      subtotal.textContent = C.formatBRL(pr.subtotal);
      total.textContent = C.formatBRL(pr.total);

      wh.textContent = '';
      pr.categorias.forEach(function (c) {
        var un = function (n) { return n === 1 ? (SINGULAR[c.unidade] || c.unidade) : c.unidade; };
        var txt = c.atacado
          ? c.nome + ': preço de atacado aplicado (' + c.qtd + ' ' + un(c.qtd) + ').'
          : c.nome + ': ' + c.qtd + ' ' + un(c.qtd) + ' no carrinho. Atacado acima de ' + c.min + ' ' + c.unidade +
            (c.faltam === 1 ? ' (falta 1).' : ' (faltam ' + c.faltam + ').');
        wh.appendChild(h('li', { class: c.atacado ? 'is-on' : '' }, [txt]));
      });
      if (reviewing) renderReview(pr);
    }

    function scrollTo(el) {
      el.scrollIntoView({ behavior: REDUCE ? 'auto' : 'smooth', block: 'start' });
    }

    reviewBtn.addEventListener('click', function () {
      if (!lines.length) return;
      reviewing = true;
      panel.hidden = false;
      renderReview(C.price(lines, D));
      var hd = $('#rev-h', panel);
      scrollTo(panel);
      if (hd) hd.focus({ preventScroll: true });
    });
    editBtn.addEventListener('click', function () {
      reviewing = false;
      panel.hidden = true;
      reviewBtn.focus();
    });
    [nome, obs].forEach(function (el) { if (el) el.addEventListener('input', function () { if (reviewing) renderReview(C.price(lines, D)); }); });
    $$('input[name="atendente"]', rootEl).forEach(function (r) {
      r.addEventListener('change', function () { if (reviewing) renderReview(C.price(lines, D)); });
    });

    copyBtn.addEventListener('click', function () {
      var text = preview.textContent;
      function fallback() {
        var range = document.createRange();
        range.selectNodeContents(preview);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        var ok = false;
        try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
        toast(ok ? 'Mensagem copiada.' : 'Selecione o texto e copie manualmente.');
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { toast('Mensagem copiada.'); }, fallback);
      } else {
        fallback();
      }
    });

    clearBtn.addEventListener('click', function () {
      if (clearBtn.getAttribute('data-confirm') === '1') {
        clearTimeout(clearTimer);
        clearBtn.removeAttribute('data-confirm');
        clearBtn.textContent = 'Limpar carrinho';
        commit([]);
        render();
        return;
      }
      clearBtn.setAttribute('data-confirm', '1');
      clearBtn.textContent = 'Clique de novo para confirmar';
      clearTimer = setTimeout(function () {
        clearBtn.removeAttribute('data-confirm');
        clearBtn.textContent = 'Limpar carrinho';
      }, 4000);
    });

    window.addEventListener('storage', function (e) {
      if (e.key === C.storageKey(D)) { lines = C.load(storage, D); refreshBadge(); render(); }
    });
    render();
  }

  initNav();
  if (SHOP) {
    refreshBadge();
    initCatalog();
    initProduct();
    initCart();
  }
})();
