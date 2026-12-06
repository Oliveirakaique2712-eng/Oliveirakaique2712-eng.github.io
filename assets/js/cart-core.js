/* RK Country Shop — lógica do carrinho (sem DOM; testável no Node).
 * O carrinho salva no navegador SOMENTE {id, cor, tam, qtd}. Preços são sempre
 * recalculados a partir do catálogo (RK_DATA), nunca lidos do armazenamento local. */
(function (root) {
  'use strict';

  var DEFAULT_KEY = 'rk_cart_v1';
  var MAX_QTY = 999;

  /* ---------- utilitários ---------- */
  function cleanText(s, max) {
    return String(s == null ? '' : s)
      .replace(/[\u0000-\u001f\u007f<>]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, max);
  }

  // Valores em centavos (inteiros) para evitar erros de ponto flutuante.
  function formatBRL(cents) {
    var neg = cents < 0;
    cents = Math.abs(Math.round(cents));
    var inteiro = Math.floor(cents / 100);
    var dec = cents % 100;
    var s = String(inteiro).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return (neg ? '-' : '') + 'R$ ' + s + ',' + (dec < 10 ? '0' : '') + dec;
  }

  // Cada marca (RK Drop, RK Country) usa a sua própria chave: os carrinhos nunca se misturam.
  function storageKey(data) { return (data && data.cartKey) || DEFAULT_KEY; }

  function clone(l) { return { id: l.id, cor: l.cor, tam: l.tam, qtd: l.qtd }; }

  /* ---------- validação de linhas ---------- */
  function sanitizeLine(raw, data) {
    if (!raw || typeof raw !== 'object') return null;
    var p = data.produtos[String(raw.id)];
    if (!p) return null;

    var cor = cleanText(raw.cor, 40);
    if (p.cores.length) {
      if (p.cores.indexOf(cor) === -1) {
        if (p.cores.length === 1) cor = p.cores[0];
        else return null;
      }
    } else {
      cor = '';
    }

    var tam = p.pedeTamanho ? cleanText(raw.tam, 20) : '';
    var qtd = parseInt(raw.qtd, 10);
    if (!(qtd >= 1)) return null;
    if (qtd > MAX_QTY) qtd = MAX_QTY;
    return { id: p.id, cor: cor, tam: tam, qtd: qtd };
  }

  function sameLine(a, b) {
    return a.id === b.id && a.cor === b.cor && a.tam.toLowerCase() === b.tam.toLowerCase();
  }

  function addLine(lines, line, data) {
    var l = sanitizeLine(line, data);
    var out = lines.map(clone);
    if (!l) return out;
    for (var i = 0; i < out.length; i++) {
      if (sameLine(out[i], l)) {
        out[i].qtd = Math.min(MAX_QTY, out[i].qtd + l.qtd);
        return out;
      }
    }
    out.push(l);
    return out;
  }

  function setQty(lines, index, qtd) {
    var out = lines.map(clone);
    if (index < 0 || index >= out.length) return out;
    qtd = parseInt(qtd, 10);
    if (!(qtd >= 1)) { out.splice(index, 1); return out; }
    out[index].qtd = Math.min(MAX_QTY, qtd);
    return out;
  }

  function removeAt(lines, index) {
    var out = lines.map(clone);
    if (index >= 0 && index < out.length) out.splice(index, 1);
    return out;
  }

  function totalQty(lines) {
    var n = 0;
    for (var i = 0; i < lines.length; i++) n += lines[i].qtd;
    return n;
  }

  /* ---------- persistência (localStorage) ---------- */
  function load(storage, data) {
    var lines = [];
    try {
      var raw = JSON.parse(storage.getItem(storageKey(data)) || '[]');
      if (Array.isArray(raw)) {
        raw.forEach(function (r) { lines = addLine(lines, r, data); });
      }
    } catch (e) { lines = []; }
    return lines;
  }

  function save(storage, lines, data) {
    try { storage.setItem(storageKey(data), JSON.stringify(lines.map(clone))); } catch (e) { /* modo privado/cheio */ }
  }

  /* ---------- preços ---------- */
  function categoryQty(lines, data) {
    var q = {};
    lines.forEach(function (l) {
      var p = data.produtos[l.id];
      if (p) q[p.categoria] = (q[p.categoria] || 0) + l.qtd;
    });
    return q;
  }

  // inclusivo=false  -> atacado quando qtd > mínimo ("acima de")
  // inclusivo=true   -> atacado quando qtd >= mínimo ("a partir de")
  function wholesaleApplies(cat, qty, data) {
    var inc = !!(data.site && data.site.atacado && data.site.atacado.inclusivo);
    return inc ? qty >= cat.min : qty > cat.min;
  }

  function retailCents(p) {
    var promo = p.precoPromocional;
    return (promo != null && promo > 0 && promo < p.precoVarejo) ? promo : p.precoVarejo;
  }

  function price(lines, data) {
    var qtyByCat = categoryQty(lines, data);
    var subtotal = 0;
    var items = lines.map(function (l) {
      var p = data.produtos[l.id];
      var cat = data.categorias[p.categoria];
      var qty = qtyByCat[p.categoria] || 0;
      var wh = p.precoAtacado != null && !!cat && wholesaleApplies(cat, qty, data);
      var unit = wh ? Math.min(p.precoAtacado, retailCents(p)) : retailCents(p);
      var total = unit * l.qtd;
      subtotal += total;
      return { linha: l, produto: p, unit: unit, atacado: wh, total: total };
    });
    var inc = !!(data.site && data.site.atacado && data.site.atacado.inclusivo);
    var categorias = Object.keys(qtyByCat).map(function (id) {
      var c = data.categorias[id];
      var qtd = qtyByCat[id];
      var aplicado = wholesaleApplies(c, qtd, data);
      var faltam = aplicado ? 0 : ((inc ? c.min : c.min + 1) - qtd);
      return { id: id, nome: c.nome, unidade: c.unidade, min: c.min, qtd: qtd, atacado: aplicado, faltam: faltam };
    });
    return { items: items, subtotal: subtotal, total: subtotal, categorias: categorias };
  }

  /* ---------- mensagem do WhatsApp ---------- */
  function buildMessage(priced, opts, data) {
    opts = opts || {};
    var L = [];
    L.push('Olá! Gostaria de fazer um pedido pela loja ' + data.site.nome + '.');
    L.push('');
    L.push('*PEDIDO*');
    priced.items.forEach(function (it, i) {
      var p = it.produto, l = it.linha, det = [];
      if (l.cor) det.push('Cor: ' + l.cor);
      if (p.pedeTamanho) det.push((p.rotuloTamanho || 'Tamanho') + ': ' + (l.tam || 'a confirmar'));
      L.push((i + 1) + ') ' + p.nome);
      if (det.length) L.push('   ' + det.join(' | '));
      L.push('   ' + l.qtd + ' x ' + formatBRL(it.unit) + (it.atacado ? ' (preço de atacado)' : '') + ' = ' + formatBRL(it.total));
    });
    L.push('');
    L.push('*Subtotal:* ' + formatBRL(priced.subtotal));
    L.push('*Total do pedido:* ' + formatBRL(priced.total));
    L.push('Frete e prazo de entrega: a combinar com o atendente.');
    var nome = cleanText(opts.nome, 60);
    var obs = cleanText(opts.obs, 300);
    if (nome) { L.push(''); L.push('Nome: ' + nome); }
    if (obs) L.push('Observações: ' + obs);
    L.push('');
    L.push('Valores e disponibilidade sujeitos à confirmação pelo atendente.');
    return L.join('\n');
  }

  function waUrl(phone, text) {
    return 'https://wa.me/' + String(phone).replace(/\D/g, '') + '?text=' + encodeURIComponent(text);
  }

  var api = {
    storageKey: storageKey, MAX_QTY: MAX_QTY,
    cleanText: cleanText, formatBRL: formatBRL, sanitizeLine: sanitizeLine,
    addLine: addLine, setQty: setQty, removeAt: removeAt, totalQty: totalQty,
    load: load, save: save, categoryQty: categoryQty, wholesaleApplies: wholesaleApplies,
    price: price, buildMessage: buildMessage, waUrl: waUrl
  };

  root.RKCart = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
