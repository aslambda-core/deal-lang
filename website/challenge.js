(() => {
  'use strict';
  const by = id => document.getElementById(id);
  const label = JSON.parse(by('language-data').textContent);
  const buttons = [...document.querySelectorAll('button[data-case]')];
  const url = document.querySelector('link[rel="canonical"]').href;
  const cases = {
    '100000/4': [100000, 4, 25000],
    '0/4': [0, 4, 0],
    '100/3': [100, 3, 33.33]
  };
  function run(variant, choice) {
    const ast = JSON.parse(JSON.stringify(window.DEAL_PRIMERY.cena.ast));
    const price = ast.сделки.find(fn => fn.имя === 'цена_за_единицу');
    const round = price.тело[1].что;
    if (round.договор !== 'округлено' || round.аргументы[1].значение !== 2)
      throw Error('Unsupported example');
    if (variant === 'b') round.аргументы[1].значение = 1;
    if (choice) {
      const [месячный, человек, выход] = Array.isArray(choice) ? choice : cases[choice];
      price.свидетель.push({вход: {месячный, человек}, выход});
    }
    const report = gonitFajl(ast);
    const tests = report.flatMap(r => r.кейсы);
    if (tests.length !== (choice ? 6 : 5)) throw Error('Incomplete report');
    const count = tests.filter(t => t.сошлось).length;
    const last = report.find(r => r.сделка === price.имя).кейсы.slice(-1)[0];
    if (choice && !Number.isFinite(last.получили)) throw Error('Unexpected outcome');
    return {score: count + '/' + tests.length, value: last.получили, ok: last.сошлось};
  }
  function text(id, value) { by(id).textContent = value; }
  const form = by('custom-form');
  const strings = form && JSON.parse(by('custom-language').textContent);
  const fields = form ? ['amount','people','price'].map(by) : [];
  let comment = '';
  let revision = 0;
  function clearExample() {
    if (!form) return;
    revision++;
    comment = '';
    text('copy-status', '');
    text('input-error', '');
    by('example-text').hidden = true;
    by('example-text').value = '';
    by('example-actions').hidden = true;
    by('outcomes').classList.remove('long');
    for (const field of fields) field.removeAttribute('aria-invalid');
    for (const id of ['score-a','score-b']) by(id).classList.remove('failed');
  }
  function showExample(input, a, b) {
    const [sum, people, expected] = input;
    const state = !a.ok ? 'wrong' : b.ok ? 'match' : 'caught';
    const reason = !a.ok ? (b.ok ? strings.onlyB : strings.neither) :
                   b.ok ? strings.same : strings.found;
    by('result').dataset.state = state;
    text('result-title', !a.ok ? strings.wrong : b.ok ? label.miss : label.got);
    text('expected', label.expected + ' · ' + expected);
    text('comment', reason);
    for (const [id, r] of [['a',a], ['b',b]]) {
      text('value-' + id, r.value);
      text('score-' + id, r.score);
      by('score-' + id).classList.toggle('failed', !r.ok);
    }
    by('outcomes').classList.toggle('long', [a.value,b.value].some(v => String(v).length > 10));
    by('outcomes').hidden = false;
    comment = [strings.total + ' · ' + sum + ' / ' + people,
               strings.expected + ' · ' + expected,
               strings.result + ' A · ' + a.value + ' (' + a.score + ')',
               strings.result + ' B · ' + b.value + ' (' + b.score + ')'].join('\n');
    by('example-actions').hidden = false;
  }
  function customTest(event) {
    event.preventDefault();
    choose(null);
    if (by('result').dataset.state === 'error') return;
    const raw = fields.map(field => field.value.trim());
    const value = raw.map(s => Number(s.replace(',', '.')));
    const whole = /^\d{1,13}$/;
    const money = /^\d{1,13}(?:[.,]\d{1,2})?$/;
    const errors = [whole.test(raw[0]) ? '' : strings.badAmount,
                    whole.test(raw[1]) && value[1] > 0 ? '' : strings.badPeople,
                    money.test(raw[2]) ? '' : strings.badPrice];
    const first = errors.findIndex(Boolean);
    if (first >= 0) {
      fields.forEach((f,i) => { if (errors[i]) f.setAttribute('aria-invalid','true'); });
      text('input-error', !raw[first] ? strings.empty : errors[first]);
      by('result').dataset.state = 'invalid';
      text('result-title', strings.invalid);
      text('comment', '');
      fields[first].focus();
      return;
    }
    try {
      showExample(value, run('a',value), run('b',value));
    } catch (e) {
      by('result').dataset.state = 'error';
      text('result-title', label.error);
      text('comment', '');
      by('outcomes').hidden = true;
    }
  }
  if (form) {
    form.addEventListener('submit', customTest);
    form.addEventListener('input', () => {
      if (by('result').dataset.state !== 'ready') choose(null);
    });
    by('check-example').disabled = false;
    by('copy-example').addEventListener('click', async () => {
      if (!comment) return;
      const snapshot = revision;
      try {
        await navigator.clipboard.writeText(comment);
        if (snapshot !== revision) return;
        by('example-text').hidden = true;
        text('copy-status', strings.copied);
      } catch (e) {
        if (snapshot !== revision) return;
        const field = by('example-text');
        field.value = comment;
        field.hidden = false;
        text('copy-status', strings.manual);
        field.focus();
        field.select();
      }
    });
  }
  function choose(choice) {
    clearExample();
    by('share-url').hidden = true;
    text('share-status', '');
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.case === choice)));
    try {
      const a = run('a', choice);
      const b = run('b', choice);
      if (!choice) {
        text('base-a', a.score);
        text('base-b', b.score);
        if (a.score !== '5/5' || b.score !== '5/5') throw Error('Original tests failed');
      }
      const caught = !!choice && a.ok && !b.ok;
      if (choice && (!a.ok || caught !== (a.value !== b.value))) throw Error('Inconsistent comparison');
      by('result').dataset.state = !choice ? 'ready' : caught ? 'caught' : 'match';
      text('result-title', !choice ? label.wait : caught ? label.got : label.miss);
      text('comment', !choice ? label.hint : caught ? label.explain : label.again);
      text('expected', choice ? label.expected + ' · ' + cases[choice][2] : '');
      for (const [id, r] of [['a',a], ['b',b]]) {
        text('value-' + id, choice ? r.value : '—');
        text('score-' + id, r.score);
      }
      by('outcomes').hidden = !choice;
      buttons.forEach(b => { b.disabled = false; });
    } catch (e) {
      by('result').dataset.state = 'error';
      by('outcomes').hidden = true;
      text('expected', '');
      text('result-title', label.error);
      text('comment', '');
      buttons.forEach(b => { b.disabled = true; });
    }
  }
  buttons.forEach(b => b.addEventListener('click', () => choose(b.dataset.case)));
  by('reset').addEventListener('click', () => {
    choose(null);
    if (form) form.reset();
    if (!buttons[0].disabled) buttons[0].focus();
  });
  by('share').addEventListener('click', async () => {
    const field = by('share-url');
    try {
      await navigator.clipboard.writeText(url);
      field.hidden = true;
      text('share-status', label.copied);
    } catch (e) {
      text('share-status', label.manual);
      field.value = url;
      field.hidden = false;
      field.focus();
      field.select();
    }
  });
  choose(null);
})();
