/* Run the displayed program in the same DEAL VM as the playground. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const t = JSON.parse($('messages').textContent);
  const canonical = document.querySelector('link[rel="canonical"]').href;
  const integer = /^\d{1,13}$/;
  let revision = 0;
  let link = '';
  const say = (id, value) => { $(id).textContent = value; };

  function program(total, people) {
    // Separate integer reference, independent of the VM's % implementation.
    const expected = Number(BigInt(total) / BigInt(people));
    const remainder = total - expected * people;
    const field = имя => ({оп:'поле', имя});
    const calc = (лево, чем, право) => ({оп:'арифметика', лево, чем, право});
    const amount = field('сумма'), count = field('люди');
    const mod = calc(amount, '%', count);
    const quotient = calc(calc(amount, '-', mod), '/', count);
    function deal(имя, что, boundary, answer) {
      return {
        имя, входы:[{имя:'сумма', тип:'число'}, {имя:'люди', тип:'число'}], выход:'число',
        тело:[
          {оп:'если', условие:{оп:'сравнение', чем:'==', лево:count, право:{оп:'константа', значение:0}},
            то:[{оп:'стой', отказ:'деление_на_ноль'}], иначе:[]},
          {оп:'верни', что}
        ],
        свидетель:[
          {вход:{сумма:1, люди:0}, отказ:'деление_на_ноль'},
          {вход:{сумма:2, люди:5}, выход:boundary},
          {вход:{сумма:total, люди:people}, выход:answer}
        ]
      };
    }
    return {файл:'разделить', сделки:[deal('доля', quotient, 0, expected),deal('остаток',mod,2,remainder)]};
  }

  function clearReport(state, message) {
    revision++;
    link = '';
    $('result').dataset.state = state;
    $('answer').hidden = $('details').hidden = $('share-url').hidden = true;
    $('share').disabled = true;
    $('share-url').value = '';
    $('bar').replaceChildren();
    for (const id of ['part','remainder','checks','equation','message','program','status']) say(id,'');
    say('notice', message);
    for (const node of document.querySelectorAll('.langs a')) node.hash = '';
    for (const id of ['amount','people']) $(id).removeAttribute('aria-invalid');
  }

  function update() {
    const raw = $('amount').value.trim(), size = $('people').value.trim();
    const wrong = !integer.test(raw) ? 'amount' : !integer.test(size) || Number(size) === 0 ? 'people' : '';
    if (wrong) {
      clearReport('invalid', wrong === 'amount' ? t.badAmount : t.badPeople);
      $(wrong).setAttribute('aria-invalid', 'true');
      return;
    }
    const total = Number(raw), people = Number(size);
    try {
      const ast = program(total, people);
      const report = gonitFajl(ast);
      const tests = report.flatMap(r => r.кейсы);
      const [part, rest] = report.map(r => r.кейсы[2].получили);
      if (tests.length !== 6 || !tests.every(r => r.сошлось) ||
          !Number.isSafeInteger(part) || !Number.isSafeInteger(rest) ||
          rest < 0 || rest >= people || people * part + rest !== total) {
        throw Error('DEAL check failed');
      }
      clearReport(rest === 0 ? 'even' : 'split', '');
      const hash = '#' + total + '/' + people;
      link = canonical + hash;
      for (const node of document.querySelectorAll('.langs a')) node.hash = hash;
      say('part', part);
      say('remainder', rest);
      say('checks', tests.filter(r => r.сошлось).length + '/' + tests.length);
      say('equation', people + ' × ' + part + ' + ' + rest + ' = ' + total);
      say('message', rest ? t.split.replace('{more}', rest).replace('{plus}', part+1)
        .replace('{others}', people-rest).replace('{part}', part) : t.even);
      say('program', JSON.stringify(ast, null, 2));
      // One segment per group, with width proportional to the number of people.
      for (const [n, value] of [[people-rest,part],[rest,part+1]]) {
        if (!n) continue;
        const segment = document.createElement('span');
        segment.style.flexGrow = String(n);
        segment.title = n + ' × ' + value;
        $('bar').append(segment);
      }
      $('answer').hidden = $('details').hidden = $('share').disabled = false;
    } catch (e) {
      clearReport('error', t.failure);
    }
  }

  function restore() {
    const pair = /^#(\d{1,13})\/(\d{1,13})$/.exec(location.hash);
    if (location.hash && !pair) {
      $('amount').value = $('people').value = '';
      clearReport('invalid', t.badLink);
      return;
    }
    $('amount').value = pair ? pair[1] : '100';
    $('people').value = pair ? pair[2] : '3';
    update();
  }
  $('inputs').addEventListener('submit', event => {
    event.preventDefault();
    update();
    if (link) {
      try { history.replaceState(null, '', new URL(link).hash); } catch (e) { /* file preview */ }
    }
  });
  $('inputs').addEventListener('input', () => clearReport('editing', t.edit));
  $('reset').addEventListener('click', () => {
    $('amount').value = '100';
    $('people').value = '3';
    update();
    try { history.replaceState(null, '', '#100/3'); } catch (e) { /* file preview */ }
    $('amount').focus();
  });
  $('share').addEventListener('click', async () => {
    if (!link) return;
    const before = revision;
    try {
      await navigator.clipboard.writeText(link);
      if (before === revision) say('status', t.copied);
    } catch (e) {
      if (before !== revision) return;
      const field = $('share-url');
      field.hidden = false;
      field.value = link;
      field.focus();
      field.select();
      say('status', t.manual);
    }
  });
  $('run').disabled = false;
  window.addEventListener('hashchange',restore);
  restore();
})();
