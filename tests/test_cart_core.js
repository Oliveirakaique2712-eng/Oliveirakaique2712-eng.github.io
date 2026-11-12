// Testes da lógica do carrinho (rodar: node tests/test_cart_core.js)
global.window = {};
require('../assets/js/products-data.js');
const D = global.window.RK_DATA;
const C = require('../assets/js/cart-core.js');
let falhas = 0, total = 0;
function eq(nome, got, exp) {
  total++;
  const ok = JSON.stringify(got) === JSON.stringify(exp);
  if (!ok) { falhas++; console.log('FALHA:', nome, '\n   obtido :', JSON.stringify(got), '\n   esperado:', JSON.stringify(exp)); }
  else console.log('ok   ', nome);
}
const mem = {}; const st = { getItem: k => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = String(v); } };

// formatação
eq('formatBRL 1790', C.formatBRL(1790), 'R$ 17,90');
eq('formatBRL 5', C.formatBRL(5), 'R$ 0,05');
eq('formatBRL 123456789', C.formatBRL(123456789), 'R$ 1.234.567,89');

// preços do catálogo (centavos)
eq('preço cinto muladeiro varejo', D.produtos['cinto-muladeiro'].precoVarejo, 1790);
eq('preço botina atacado', D.produtos['botina-couro'].precoAtacado, 9390);
eq('moletom careca varejo', D.produtos['moletom-careca'].precoVarejo, 3199);

// carrinho simples: varejo
let L = C.addLine([], { id: 'cinto-muladeiro', cor: 'Preto', tam: '100', qtd: 2 }, D);
let P = C.price(L, D);
eq('2 muladeiro varejo = 35,80', P.total, 3580);
eq('atacado não aplicado', P.items[0].atacado, false);
eq('faltam p/ atacado cintos (acima de 100)', P.categorias[0].faltam, 99);

// limites do atacado: "acima de 100" (inclusivo=false)
L = C.addLine([], { id: 'cinto-muladeiro', cor: 'Preto', tam: '', qtd: 100 }, D);
eq('100 cintos NÃO é atacado (acima de 100)', C.price(L, D).items[0].atacado, false);
L = C.addLine([], { id: 'cinto-muladeiro', cor: 'Preto', tam: '', qtd: 101 }, D);
P = C.price(L, D);
eq('101 cintos é atacado', P.items[0].atacado, true);
eq('101 x 15,90 = 1.605,90', P.total, 160590);

// soma por categoria: modelos diferentes de cintos somam
L = [];
L = C.addLine(L, { id: 'cinto-muladeiro', cor: 'Preto', tam: '', qtd: 60 }, D);
L = C.addLine(L, { id: 'cinto-dupla-face', cor: 'Preto/Marrom', tam: '', qtd: 50 }, D);
P = C.price(L, D);
eq('60+50 cintos somam 110 -> atacado nos dois', P.items.map(i => i.atacado), [true, true]);
eq('total misto', P.total, 60 * 1590 + 50 * 490);

// categorias independentes
L = [];
L = C.addLine(L, { id: 'moletom-canguru', cor: 'Preto', tam: 'M', qtd: 16 }, D);
L = C.addLine(L, { id: 'cinto-muladeiro', cor: 'Café', tam: '', qtd: 2 }, D);
P = C.price(L, D);
eq('16 moletons -> atacado; 2 cintos -> varejo', P.items.map(i => i.atacado), [true, false]);
eq('unit moletom atacado 33,90', P.items[0].unit, 3390);

// modo inclusivo ("a partir de")
const D2 = JSON.parse(JSON.stringify(D)); D2.site.atacado.inclusivo = true;
L = C.addLine([], { id: 'bolsa-feminina-regulavel', cor: 'Preto', tam: '', qtd: 20 }, D2);
eq('inclusivo: 20 bolsas já é atacado', C.price(L, D2).items[0].atacado, true);
eq('inclusivo=false: 20 bolsas não é atacado', C.price(L.map(x=>x), D).items[0].atacado, false);

// mesclagem e validação
L = [];
L = C.addLine(L, { id: 'cinto-feminino', cor: 'Branco', tam: ' 85 ', qtd: 1 }, D);
L = C.addLine(L, { id: 'cinto-feminino', cor: 'Branco', tam: '85', qtd: 2 }, D);
eq('mesma variação mescla quantidade', L.length === 1 && L[0].qtd === 3, true);
eq('cor inválida é rejeitada', C.addLine([], { id: 'cinto-feminino', cor: 'Roxo', tam: '', qtd: 1 }, D).length, 0);
eq('produto inexistente é rejeitado', C.addLine([], { id: 'xxx', cor: '', tam: '', qtd: 1 }, D).length, 0);
eq('quantidade inválida rejeitada', C.addLine([], { id: 'cinto-feminino', cor: 'Branco', tam: '', qtd: 0 }, D).length, 0);
eq('quantidade limitada a 999', C.addLine([], { id: 'cinto-feminino', cor: 'Branco', tam: '', qtd: 5000 }, D)[0].qtd, 999);
eq('cor única é preenchida sozinha', C.addLine([], { id: 'botina-couro', cor: '', tam: '40', qtd: 1 }, D)[0].cor, 'Marrom');
eq('produto sem tamanho ignora tam', C.addLine([], { id: 'bolsa-feminina-regulavel', cor: 'Preto', tam: '99', qtd: 1 }, D)[0].tam, '');
eq('tam com tags é limpo', C.addLine([], { id: 'cinto-feminino', cor: 'Branco', tam: '<img src=x onerror=alert(1)>', qtd: 1 }, D)[0].tam.includes('<'), false);

// setQty / removeAt
L = C.addLine([], { id: 'cinto-feminino', cor: 'Branco', tam: '', qtd: 3 }, D);
eq('setQty 5', C.setQty(L, 0, 5)[0].qtd, 5);
eq('setQty 0 remove', C.setQty(L, 0, 0).length, 0);
eq('removeAt', C.removeAt(L, 0).length, 0);

// persistência: preços adulterados no armazenamento NÃO são usados
mem[C.STORAGE_KEY] = JSON.stringify([{ id: 'cinto-muladeiro', cor: 'Preto', tam: '', qtd: 2, preco: 1, unit: 1 }, { id: 'lixo', qtd: 3 }, 'x', null]);
const carregado = C.load(st, D);
eq('load ignora lixo e campos extras', carregado, [{ id: 'cinto-muladeiro', cor: 'Preto', tam: '', qtd: 2 }]);
eq('preço vem do catálogo, não do storage', C.price(carregado, D).total, 3580);
mem[C.STORAGE_KEY] = '{quebrado';
eq('JSON corrompido -> carrinho vazio', C.load(st, D), []);
C.save(st, [{ id: 'cinto-feminino', cor: 'Preto', tam: '', qtd: 1 }]);
eq('save/load ida e volta', C.load(st, D).length, 1);

// mensagem do WhatsApp
L = [];
L = C.addLine(L, { id: 'botina-couro', cor: 'Marrom', tam: '41', qtd: 2 }, D);
L = C.addLine(L, { id: 'cinto-muladeiro', cor: 'Café', tam: '', qtd: 1 }, D);
P = C.price(L, D);
const msg = C.buildMessage(P, { nome: 'Maria', obs: 'Entrega\nem SP' }, D);
console.log('\n----- MENSAGEM -----\n' + msg + '\n--------------------\n');
eq('mensagem tem produto', msg.includes('1) Botina Country em Couro Legítimo'), true);
eq('mensagem tem cor, numeração e qtd', msg.includes('Cor: Marrom | Numeração: 41') && msg.includes('2 x R$ 95,90 = R$ 191,80'), true);
eq('mensagem sem tamanho -> a confirmar', msg.includes('Tamanho: a confirmar'), true);
eq('total correto 191,80+17,90', msg.includes('*Total do pedido:* R$ 209,70'), true);
eq('observação em linha única', msg.includes('Observações: Entrega em SP'), true);
const url = C.waUrl('5516993367909', msg);
eq('url wa.me', url.startsWith('https://wa.me/5516993367909?text='), true);
eq('url decodifica de volta', decodeURIComponent(url.split('?text=')[1]), msg);

console.log(`\n${total - falhas}/${total} testes passaram`);
process.exit(falhas ? 1 : 0);
