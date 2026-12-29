// Run on a portable Hall review produced by gujian inspect examples/assembly.mp4 --showcase.
async page => {
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  const errors = [];
  const tab = await page.context().newPage();
  tab.on('pageerror', error => errors.push(error.message));
  const el = id => tab.locator('#' + id);
  const click = id => el(id).click();
  const stamp = () => el('stamp').innerText();
  const link = async () => new URL(await el('explore').getAttribute('href'));
  const fits = () => tab.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  try {
    await tab.setViewportSize({width: 1366, height: 900});
    await tab.goto(page.url().split(/[?#]/)[0] + '?lang=en');
    check(await el('done').innerText() === '360 / 360', 'Expected all 360 frames');
    check(await el('errors').innerText() === '0', 'Frame errors');
    check(await fits(), 'Desktop overflow');
    await click('keys');
    check(await tab.locator('#items button').count() === 14, 'Key poses missing');
    await tab.locator('[data-frame="105"]').click();
    await el('still').evaluate(image => image.decode());
    check((await link()).searchParams.get('frame') === '105', 'Wrong 3D camera link');
    await tab.keyboard.press('ArrowLeft');
    check((await stamp()).startsWith('#0104'), 'Wrong previous frame');
    await click('next');
    await click('lang');
    const url = await link();
    check(url.searchParams.get('lang') === 'zh' && url.searchParams.get('frame') === '105',
          'The language switch must preserve the Hall camera');
    check(await el('title').innerText() === '蓝瓦之下', 'Missing Chinese title');
    await click('peaks');
    check(await tab.locator('#items button').count() === 12, 'Missing motion peaks');
    await tab.locator('#items button').first().click();
    const peak = await stamp();
    await tab.setViewportSize({width: 360, height: 800});
    check(await fits(), 'Mobile overflow');
    await click('issues');
    check(await el('issues').getAttribute('aria-pressed') === 'true', 'Findings tab');
    check(!errors.length, errors.join('\n'));
    return {verified: 360, camera: 105, peak, mobile: 'OK'};
  } finally {
    await tab.close();
  }
}
