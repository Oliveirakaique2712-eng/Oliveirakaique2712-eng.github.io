// Testes da lógica do carrinho por marca (rodar: node tests/test_cart_core.js)
const path = require('path');
const C = require('../assets/js/cart-core.js');
function loadData(brand) {
  const f = path.resolve(__dirname, `../assets/js/data-${brand}.js`);
  global.window = {}; delete require.cache[f]; require(f); return global.window.RK_DATA;
}
const DROP = loadData('rk-drop'), COUNTRY = loadData('rk-country');
let falhas = 0, total = 0;
function eq(nome, got, exp) {
  total++;
  if (JSON.stringify(got) !== JSON.stringify(exp)) { falhas++; console.log('FALHA:', nome, '\n   obtido :', JSON.stringify(got), '\n   esperado:', JSON.stringify(exp)); }
  else console.log('ok   ', nome);
}
const mem = {}; const st = { getItem: k => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = String(v); } };
const add = (L, D, id, cor, tam, qtd) => C.addLine(L, { id, cor, tam, qtd }, D);

console.log('--- SEPARAÇÃO ENTRE AS OPERAÇÕES ---');
eq('catálogo RK Drop', Object.keys(DROP.produtos).sort(), ['bolsa-feminina-regulavel', 'calca-moletom', 'cinto-dupla-face', 'cinto-feminino', 'moletom-canguru', 'moletom-careca']);
eq('catálogo RK Country', Object.keys(COUNTRY.produtos).sort(), ['botina-couro', 'cinto-muladeiro']);
eq('nenhum produto em comum', Object.keys(DROP.produtos).filter(i => i in COUNTRY.produtos), []);
eq('categorias RK Drop', Object.keys(DROP.categorias).sort(), ['bolsas', 'cintos', 'moletons']);
eq('categorias RK Country', Object.keys(COUNTRY.categorias).sort(), ['botinas', 'cintos']);
eq('chaves de carrinho diferentes', [C.storageKey(DROP), C.storageKey(COUNTRY)], ['rk_cart_drop_v1', 'rk_cart_country_v1']);
eq('RK Drop rejeita produto da RK Country', add([], DROP, 'botina-couro', 'Marrom', '40', 1).length, 0);
eq('RK Country rejeita produto da RK Drop', add([], COUNTRY, 'moletom-canguru', 'Preto', 'M', 1).length, 0);
let LD = add([], DROP, 'cinto-feminino', 'Preto', '', 2); C.save(st, LD, DROP);
let LC = add([], COUNTRY, 'cinto-muladeiro', 'Preto', '100', 1); C.save(st, LC, COUNTRY);
eq('carrinho Drop salvo separado', C.load(st, DROP).map(l => l.id), ['cinto-feminino']);
eq('carrinho Country salvo separado', C.load(st, COUNTRY).map(l => l.id), ['cinto-muladeiro']);
eq('carrinho de uma loja ignora a outra', C.load({ getItem: k => (k === 'rk_cart_country_v1' ? mem[k] : null) }, DROP), []);

console.log('--- PREÇOS RK DROP (centavos) ---');
const dp = DROP.produtos;
eq('dupla-face varejo/atacado', [dp['cinto-dupla-face'].precoVarejo, dp['cinto-dupla-face'].precoAtacado], [530, 490]);
eq('cinto feminino', [dp['cinto-feminino'].precoVarejo, dp['cinto-feminino'].precoAtacado], [300, 270]);
eq('moletom canguru', [dp['moletom-canguru'].precoVarejo, dp['moletom-canguru'].precoAtacado], [3590, 3390]);
eq('moletom careca', [dp['moletom-careca'].precoVarejo, dp['moletom-careca'].precoAtacado], [3199, 2999]);
eq('calça de moletom', [dp['calca-moletom'].precoVarejo, dp['calca-moletom'].precoAtacado], [2990, 2790]);
eq('bolsa', [dp['bolsa-feminina-regulavel'].precoVarejo, dp['bolsa-feminina-regulavel'].precoAtacado], [1599, 1399]);
console.log('--- PREÇOS RK COUNTRY ---');
const cp = COUNTRY.produtos;
eq('botina couro', [cp['botina-couro'].precoVarejo, cp['botina-couro'].precoAtacado], [9590, 9390]);
eq('cinto muladeiro', [cp['cinto-muladeiro'].precoVarejo, cp['cinto-muladeiro'].precoAtacado], [1790, 1590]);

console.log('--- ATACADO RK DROP ---');
let L = add([], DROP, 'cinto-dupla-face', 'Preto/Marrom', '', 100);
eq('100 cintos NÃO é atacado ("acima de 100")', C.price(L, DROP).items[0].atacado, false);
L = add([], DROP, 'cinto-dupla-face', 'Preto/Marrom', '', 101);
eq('101 cintos é atacado', C.price(L, DROP).total, 101 * 490);
L = add(add([], DROP, 'cinto-dupla-face', 'Preto/Marrom', '', 60), DROP, 'cinto-feminino', 'Branco', '', 50);
eq('60 + 50 cintos (modelos diferentes) somam 110', C.price(L, DROP).items.map(i => i.atacado), [true, true]);
L = add(add([], DROP, 'moletom-canguru', 'Preto', 'M', 8), DROP, 'calca-moletom', 'Preto', 'M', 8);
eq('8 canguru + 8 calças somam 16 moletons -> atacado', C.price(L, DROP).items.map(i => i.atacado), [true, true]);
eq('total moletons atacado', C.price(L, DROP).total, 8 * 3390 + 8 * 2790);
L = add(add([], DROP, 'moletom-canguru', 'Preto', 'M', 15), DROP, 'bolsa-feminina-regulavel', 'Preto', '', 20);
eq('15 moletons e 20 bolsas: nenhum atinge o mínimo', C.price(L, DROP).items.map(i => i.atacado), [false, false]);
L = add(add([], DROP, 'moletom-canguru', 'Preto', 'M', 16), DROP, 'bolsa-feminina-regulavel', 'Preto', '', 21);
eq('16 moletons e 21 bolsas: ambos atacado', C.price(L, DROP).items.map(i => i.atacado), [true, true]);
console.log('--- ATACADO RK COUNTRY ---');
L = add([], COUNTRY, 'botina-couro', 'Marrom', '40', 15);
eq('15 botinas: varejo', C.price(L, COUNTRY).total, 15 * 9590);
L = add([], COUNTRY, 'botina-couro', 'Marrom', '40', 16);
eq('16 botinas: atacado', C.price(L, COUNTRY).total, 16 * 9390);
L = add([], COUNTRY, 'cinto-muladeiro', 'Café', '', 101);
eq('101 muladeiros: atacado', C.price(L, COUNTRY).total, 101 * 1590);
L = add(add([], COUNTRY, 'botina-couro', 'Marrom', '', 16), COUNTRY, 'cinto-muladeiro', 'Preto', '', 2);
eq('botinas no atacado e cintos no varejo no mesmo pedido', C.price(L, COUNTRY).items.map(i => i.atacado), [true, false]);

console.log('--- VALIDAÇÃO E SEGURANÇA ---');
eq('cor inválida rejeitada', add([], DROP, 'cinto-feminino', 'Roxo', '', 1).length, 0);
eq('quantidade 0 rejeitada', add([], DROP, 'cinto-feminino', 'Branco', '', 0).length, 0);
eq('quantidade limitada a 999', add([], DROP, 'cinto-feminino', 'Branco', '', 5000)[0].qtd, 999);
eq('cor única é preenchida', add([], COUNTRY, 'botina-couro', '', '40', 1)[0].cor, 'Marrom');
eq('produto sem tamanho ignora tam', add([], DROP, 'bolsa-feminina-regulavel', 'Preto', '99', 1)[0].tam, '');
eq('tag HTML no tamanho é neutralizada', add([], DROP, 'cinto-feminino', 'Branco', '<img src=x onerror=alert(1)>', 1)[0].tam.includes('<'), false);
L = add(add([], DROP, 'cinto-feminino', 'Branco', ' 85 ', 1), DROP, 'cinto-feminino', 'Branco', '85', 2);
eq('mesma variação mescla quantidade', L.length === 1 && L[0].qtd === 3, true);
mem['rk_cart_drop_v1'] = JSON.stringify([{ id: 'cinto-feminino', cor: 'Preto', tam: '', qtd: 2, preco: 1 }, { id: 'botina-couro', cor: 'Marrom', qtd: 3 }, 'x', null]);
const carregado = C.load(st, DROP);
eq('load ignora lixo, campos extras e produto de outra loja', carregado, [{ id: 'cinto-feminino', cor: 'Preto', tam: '', qtd: 2 }]);
eq('preço vem do catálogo, não do armazenamento', C.price(carregado, DROP).total, 2 * 300);
mem['rk_cart_drop_v1'] = '{quebrado';
eq('JSON corrompido -> carrinho vazio', C.load(st, DROP), []);

console.log('--- MENSAGEM DO WHATSAPP ---');
L = add(add([], COUNTRY, 'botina-couro', 'Marrom', '41', 2), COUNTRY, 'cinto-muladeiro', 'Café', '', 1);
const msgC = C.buildMessage(C.price(L, COUNTRY), { nome: 'Maria', obs: 'Entrega\nem SP' }, COUNTRY);
console.log('\n' + msgC + '\n');
eq('abre citando a RK Country', msgC.startsWith('Olá! Gostaria de fazer um pedido pela loja RK Country.'), true);
eq('lista cor, numeração e valores', msgC.includes('Cor: Marrom | Numeração: 41') && msgC.includes('2 x R$ 95,90 = R$ 191,80'), true);
eq('total correto', msgC.includes('*Total do pedido:* R$ 209,70'), true);
eq('observação em linha única', msgC.includes('Observações: Entrega em SP'), true);
L = add([], DROP, 'cinto-dupla-face', 'Preto/Marrom', '', 101);
const msgD = C.buildMessage(C.price(L, DROP), {}, DROP);
eq('RK Drop cita a RK Drop e o preço de atacado', msgD.includes('pela loja RK Drop.') && msgD.includes('(preço de atacado)'), true);
eq('RK Drop não cita a RK Country', msgD.includes('Country'), false);
const url = C.waUrl('5516993367909', msgC);
eq('url wa.me ida e volta', decodeURIComponent(url.split('?text=')[1]) === msgC && url.startsWith('https://wa.me/5516993367909?text='), true);

console.log(`\n${total - falhas}/${total} testes passaram`);
process.exit(falhas ? 1 : 0);
