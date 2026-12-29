// Run on research/index.html with playwright-cli run-code --filename=tools/viewer/check-research.js.
// No submission, clipboard write or external navigation. Works on the extracted atlas too.
async page => {
  const base = page.url().split(/[?#]/)[0];
  if (!/\/research\/(index\.html)?$/.test(base)) throw new Error('Open the research reader first');
  const tab = await page.context().newPage(), errors = [], network = [];
  const el = id => tab.locator('#' + id);
  const click = id => el(id).click();
  const check = (ok, name) => { if (!ok) throw new Error(name + ' at ' + tab.url()); };
  const open = (id, lang) => tab.goto(base + '?lang=' + lang + '#' + id);
  const topic = id => tab.locator('#questions a[data-question="' + id + '"]').click();
  const fits = async () => check(await tab.evaluate(() =>
    document.documentElement.scrollWidth <= innerWidth), 'Page wider than the viewport');
  tab.on('pageerror', e => errors.push(e.message));
  tab.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
  tab.on('request', req => {
    if (req.method() !== 'GET' || (/^https?:/.test(req.url()) && !req.url().startsWith(base.split('/research/')[0] + '/')))
      network.push(req.url());
  });
  try {
    await tab.setViewportSize({width:1366, height:920});
    await open('QN-001', 'en');
    const list = await tab.evaluate(() => window.OPEN_RESEARCH.questions);
    check(list.length >= 6, 'Incomplete directory');
    for (const code of ['en', 'zh']) {
      const i = Number(code === 'en');
      if (!i) await click('lang');
      for (const q of list) {
        await topic(q.id);
        await tab.waitForFunction(id => document.title.startsWith(id), q.id);
        check(await el('heading').textContent() === q.title[i], 'Heading language');
        check(await tab.locator('.claim').count() === q.claims.length, 'Missing claims');
        check(await tab.locator('.claim .cite').count() === q.claims.flatMap(c => c.refs).length, 'Missing sources');
        check(await el('discussion').isVisible() === !!q.issue, 'Discussion state');
        const url = q.issue ? 'https://github.com/kelaocai/tiantan/issues/'+q.issue : null;
        check(await el('discussion').getAttribute('href') === url, 'Discussion URL');
        await click('contribute');
        check(await el('open-thread').isVisible() === !!q.issue, 'Contribution state');
        check(await el('open-thread').getAttribute('href') === url, 'Draft discussion URL');
        await click('close');
        if (q.dimensions) {
          for (const b of await tab.locator('.levels button').all()) {
            await b.click();
            const value = await b.locator('b').textContent();
            check((await el('caption').textContent()).includes(value), 'Level caption');
            check((await tab.locator('.drawing svg').getAttribute('aria-label')).includes(value), 'Diagram label');
          }
        }
        if (q.plates.length) {
          if (q.dimensions) await tab.locator('[data-mode="photos"]').click();
          await tab.waitForFunction(() => [...document.querySelectorAll('.plate img')].every(img => img.complete));
          const images = await tab.locator('.plate img').evaluateAll(nodes =>
            nodes.map(img => img.naturalWidth > 0 && img.alt && img.getAttribute('src')));
          check(images.length === 2 && images.every((url,j) => url === '../images/' + q.plates[j] + '.webp'),
            'Wrong or unlicensed plate pair');
          check(await tab.locator('figcaption a').count() === 4, 'Missing photo credits');
        }
        await fits();
      }
    }
    await el('search').fill('C33');
    check(await tab.locator('.item').count() === 1, 'Archive ID search');
    await el('search').fill('not-a-record');
    check(await tab.locator('.item').count() === 0 && await el('reset').isVisible(), 'Empty state');
    await click('reset');
    await el('state').selectOption('verified');
    check(await tab.locator('[data-question="QN-001"].item small').count() === 1, 'Nested claim filter');
    await click('reset');
    await topic('QN-001');
    await click('contribute');
    await el('origin').fill('Survey • plate 12');
    await el('scope').fill('Hall steps, terrace to floor');
    await el('finding').fill('Check <b>0.52 m</b> against an independent survey');
    const text = await el('preview').inputValue();
    check(text.includes('不署名') && text.includes('<b>0.52 m</b>') && text.includes('QN-001'), 'Draft preview');
    await el('credit').fill('Test reader');
    const download = tab.waitForEvent('download');
    await click('save');
    check((await download).suggestedFilename() === 'QN-001-evidence-zh.md', 'Draft filename');
    await tab.keyboard.press('Escape');
    check(!await el('draft').isVisible(), 'Escape did not close the dialog');
    await click('share');
    const share = await el('preview').inputValue();
    check(!await el('open-thread').getAttribute('href'), 'Posting link in share mode');
    if (list[0].issue) check(share.includes('https://kelaocai.github.io/tiantan/research/?lang=zh#QN-001'),
      'Missing canonical share URL');
    check(!/plate 12|Test reader|file:|127\.0\.0\.1|localhost|<b>/.test(share) && share.includes('QN-001'),
      'Private details in shared text');
    await click('close');
    await topic('QN-002');
    await click('prepare');
    check(!await el('origin').inputValue() && !await el('credit').inputValue(), 'Cross-topic leakage');
    await click('close');
    await tab.goBack();
    await tab.waitForFunction(() => document.title.startsWith('QN-001'));
    await click('lang');
    await click('prepare');
    check((await el('preview').inputValue()).includes('Test reader'), 'Draft lost on language change');
    await click('close');
    await tab.setViewportSize({width:320,height:720});
    await el('menu').waitFor();
    await fits();
    await tab.locator('.zoom').click();
    check(await tab.locator('.sheet').evaluate(s => s.scrollWidth > s.clientWidth), 'Zoom did not enlarge');
    await fits();
    await click('menu');
    await topic('QN-004');
    await tab.waitForFunction(() => document.title.startsWith('QN-004'));
    check(!await el('filters').isVisible(), 'Mobile menu still open');
    await fits();
    await open('QN-999','en');
    check((await el('heading').textContent()) === list[0].title[1], 'Invalid hash fallback');
    check(!errors.length && !network.length, errors.concat(network).join('\n'));
    return {topics:list.length, languages:2, draft:'OK', privateRequests:network.length};
  } finally {
    await tab.close();
  }
}
