// Run with playwright-cli run-code --filename=tools/viewer/check-studio.js.
// Start on the published studio or an HTTP copy with its 15-second film.
async page => {
  const base = page.url().split(/[?#]/)[0];
  if (!/^https?:/.test(base)) throw new Error('Open the studio over HTTP first');
  const tab = await page.context().newPage();
  const errors = [];
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  const el = id => tab.locator('#' + id);
  const click = id => el(id).click();
  const query = name => tab.evaluate(key => new URLSearchParams(location.search).get(key), name);
  const ready = async model => {
    await tab.locator('#stage[data-model="' + model + '"]').waitFor();
    await el('status').waitFor({state: 'hidden'});
    check(!errors.length, errors.join('\n'));
  };
  let requestedFilm = false;
  tab.on('pageerror', err => errors.push(err.message));
  tab.on('request', request => {
    if (request.url().includes('assembly.mp4')) requestedFilm = true;
  });
  try {
    await tab.setViewportSize({width: 1366, height: 900});
    await tab.goto(base + '?lang=en');
    await ready('hall');
    check((await el('catalog').innerText()).includes('39,294'), 'Missing Hall objects');
    check(!requestedFilm, 'The movie should load only on demand');
    await click('watch');
    await tab.waitForFunction(() => document.querySelector('#film').currentTime > 0.2);
    const paused = await el('film').evaluate(video => {
      video.pause();
      return 1 + Math.floor((video.currentTime + 1e-6) * 24);
    });
    await click('to-frame');
    check(await query('frame') === String(paused), 'Pause did not preserve movie time');
    await click('watch');
    const duration = await el('film').evaluate(video => {
      video.pause();
      video.currentTime = 104.25 / 24;
      return video.duration;
    });
    check(duration === 15, 'Unexpected movie duration');
    await tab.waitForFunction(() => !document.querySelector('#film').seeking);
    await click('to-frame');
    check(await query('frame') === '105', 'Movie time did not map to frame 105');
    // Chromium truncates the exact start of frame 105 to microseconds.
    for (const [time, expected] of [[104 / 24 - .0001, '104'], [104 / 24, '105']]) {
      await click('watch');
      await el('film').evaluate((video, t) => { video.pause(); video.currentTime=t; }, time);
      await tab.waitForFunction(() => !document.querySelector('#film').seeking);
      await click('to-frame');
      check(await query('frame') === expected, 'Seek boundary at ' + time);
    }
    await tab.reload();
    await ready('hall');
    check(await el('view').inputValue() === 'film', 'Shared frame was lost');
    await click('reset');
    check(await query('frame') === null, 'Reset retained the film pose');
    await click('inspect-bracket');
    await ready('bracket');
    const members = tab.locator('#members button');
    check(await members.count() === 7, 'Incomplete bracket');
    const ids = [];
    for (let i = 0; i < 7; i++) {
      await members.nth(i).click();
      const id = await el('sel-id').innerText();
      const part = await query('part');
      ids.push(id);
      await click('detail');
      await ready('hall');
      check(await query('part') === id && await query('focus') === '1', 'Cannot locate ' + id);
      await click('detail');
      await ready('bracket');
      check(await query('part') === part && await el('sel-id').innerText() === id, 'Lost ' + id);
    }
    check(new Set(ids).size === 7, 'Duplicate source IDs');
    await click('pavilion');
    await ready('pavilion');
    await click('language');
    await tab.setViewportSize({width: 390, height: 844});
    await click('panel-toggle');
    check(await el('title').innerText() === '六角攒尖亭', 'Language change failed');
    await tab.locator('[data-group="rafters"] .name').click();
    check(await el('panel-toggle').getAttribute('aria-expanded') === 'false', 'Layer panel stayed open');
    await el('amount').press('End');
    check(await query('open') === '100', 'Separation not saved');
    check(!errors.length, errors.join('\n'));
    return {paused, filmFrame: 105, matchedPieces: ids, pavilion: 'OK'};
  } finally {
    await tab.close();
  }
}
