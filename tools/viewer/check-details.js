// Exercise annotated previews in a new tab. Keep all drafts and clipboard writes local to this test.
async page => {
  const base = page.url().split(/[?#]/)[0], file = base.startsWith('file:');
  const tab = await page.context().newPage(), errors = [];
  const el = selector => tab.locator(selector);
  const check = (ok,label) => { if (!ok) throw new Error(label+' at '+tab.url()); };
  const open = (lang,id,query='') => tab.goto(base+'?lang='+lang+query+'#'+id);
  const canonical = 'https://kelaocai.github.io/tiantan/research/?lang=';
  const coords = () => el('#detail-coords').evaluate(o=>o.textContent.match(/\d+/g).map(Number).join('.'));
  tab.on('pageerror',e=>errors.push(e.message));
  tab.on('response',r=>{if(r.status()>=400) errors.push(r.status()+' '+r.url())});
  tab.on('request',r=>{
    if (r.method()!=='GET' || (/^https?:/.test(r.url()) && !r.url().startsWith(base.split('/research/')[0]+'/')))
      errors.push(r.url());
  });
  await tab.addInitScript(() => Object.defineProperty(navigator,'clipboard',{value:{writeText:async value=>{
    if (window.denyCopy) throw new Error('Manual copy');
    window.copied = value;
  }}}));
  let cases = 0;
  try {
    await open('zh','QN-005');
    const {questions,details} = await tab.evaluate(()=>window.OPEN_RESEARCH);
    for (const lang of ['zh','en']) {
      await tab.setViewportSize({width:lang==='zh'?1366:320,height:870});
      for (const q of questions) {
        if (!q.plates.length) continue;
        await open(lang,q.id);
        if (q.dimensions) await el('[data-mode=photos]').click();
        for (const id of q.plates.slice(0,2)) {
          const {version,box} = details[id];
          const key = [id,version,...box].join('.');
          await el('[data-plate="'+id+'"]').click();
          await el('#detail-map img').evaluate(im=>im.decode());
          const result = await tab.evaluate(({id,box})=>{
            const find = s=>document.querySelector(s), {image:im,source} = window.QINIAN_ATLAS.items.find(r=>r.id===id);
            const [W,H] = im.viewSize, [x,y,w,h] = box;
            const rect = s=>find(s).getBoundingClientRect();
            const crop = rect('.detail-crop'), pic = rect('.detail-crop img');
            const map = rect('#detail-map'), frame = rect('#detail-map span');
            const near = (a,b)=>Math.abs(a-b)<0.25;
            const raw = find('#detail-map img');
            return {
              fit:document.documentElement.scrollWidth<=innerWidth,
              grid:raw.naturalWidth===W && raw.naturalHeight===H && raw.getAttribute('src')==='../images/'+id+'.webp',
              crop:near(crop.x-pic.x,pic.width*x/W) && near(crop.y-pic.y,pic.height*y/H) &&
                near(crop.width,pic.width*w/W) && near(crop.height,pic.height*h/H),
              map:near(frame.x-map.x,map.width*x/W) && near(frame.y-map.y,map.height*y/H) &&
                near(frame.width,map.width*w/W) && near(frame.height,map.height*h/H),
              credit:find('figcaption').textContent.includes(im.author) &&
                find('figcaption a').getAttribute('href')===source &&
                find('figcaption a:last-child').getAttribute('href')===im.licenseUrl
            };
          },{id,box});
          check(Object.values(result).every(Boolean),id+' '+JSON.stringify(result));
          check(await coords()===box.join('.'),'Wrong example');
          if (!file) check(new URL(tab.url()).searchParams.get('region')===key,'Reader URL');
          await el('#detail-copy').click();
          check(await tab.evaluate(()=>window.copied)===canonical+lang+'&region='+key+'#'+q.id,'Clipboard');
          if (q.id==='QN-006') {
            check((await el('#caption').textContent()).includes('JS04-069'),'Archive note');
            await el('#share').click();
            const shared = await el('#preview').inputValue();
            check(shared.includes('JS04-069') && shared.includes(lang==='zh'?'现代参照图':'modern reference photograph'),'Attribution');
            await el('#close').click();
          }
          await el('#detail-back').click();
          check(await el('.plate').count()===2,'Return to both plates');
          cases++;
        }
      }
    }
    await tab.setViewportSize({width:390,height:850});
    const q = 'QN-005', id = 'F127', prefix = id+'.'+details[id].version+'.';
    const original = details[id].box.join('.');
    await open('zh',q,'&region='+prefix+original+'&unrelated=omit');
    const map = el('#detail-map');
    await map.press('ArrowRight');
    await map.press('Shift+ArrowDown');
    const [x,y,w,h] = details[id].box;
    check(await coords()===[x+1,y+10,w,h].join('.'),'Arrow keys');
    await el('#detail-zoom').press('End');
    await map.click({position:{x:1,y:1}});
    check(await coords()==='0.0.96.72','Top left');
    const rect = await map.boundingBox();
    await map.click({position:{x:rect.width-1,y:rect.height-1}});
    const corner = '1952.1464.96.72';
    check(await coords()===corner,'Bottom right');
    await el('#detail-cite').click();
    await el('#finding').fill('Keep this private');
    await el('#credit').fill('Private author');
    const draft = await el('#preview').inputValue();
    check(draft.includes('Keep this private') && draft.includes('1952, 1464, 96, 72') &&
      draft.includes('Vmenkov') && draft.includes('CC BY-SA 3.0') && draft.includes('&region='+prefix+corner),'Missing citation');
    await el('#close').click();
    await el('#lang').click();
    check(await coords()===corner,'Language reset selection');
    await el('#share').click();
    const text = await el('#preview').inputValue();
    const link = canonical+'en&region='+prefix+corner+'#'+q;
    check(text.includes(link),'Incorrect canonical link');
    // Wikimedia Commons uses /wiki/File: in the credit URL. A local path has a slash after the colon.
    check(!/private|omit|file:\/|\/Users\/|localhost|127\.0\.0/i.test(text),'Private details in share');
    await el('#close').click();
    await tab.evaluate(()=>{window.denyCopy=true});
    await el('#detail-copy').click();
    check(await el('#detail-url').inputValue()===link,'Manual copy');
    await open('en',q,'&region='+prefix+corner);
    check(await coords()===corner,'Reopening selection');
    await el('#detail-reset').click();
    check(await coords()===original,'Reset selection');
    await el('#next').click();
    await tab.waitForFunction(()=>document.title.startsWith('QN-006'));
    check(!await map.count(),'Selection crossed topics');
    const invalid = [prefix+'1.2.3.4',prefix+'-1.0.96.72',prefix+'1953.1464.96.72',prefix+'0.0.96.72.extra',
      prefix+'0.0.096.72','F127.old.'+original,'C33.000000000000.0.0.96.72',
      'I007.'+details.I007.version+'.0.0.96.72',prefix+original+'&region='+prefix+original,
      prefix+original+'&compare=upper.floor'];
    for (const token of invalid) {
      await open('zh',q,'&region='+token);
      check(!await map.count() && await el('#detail-warning').isVisible() && await el('.plate').count()===2,'Bad region accepted');
    }
    await tab.goto(base+'?lang=en');
    await el('[data-mode=photos]').click();
    await el('.inspect').first().click();
    if (!file) {
      check(new URL(tab.url()).hash==='#QN-001','Missing default topic');
      await tab.reload();
      check(await map.isVisible(),'Reload lost default topic');
    }
    await el('[data-mode=compare]').click();
    await el('#share').click();
    const comparison = await el('#preview').inputValue();
    check(comparison.includes('&compare=') && !comparison.includes('&region='),'Mixed reference types');
    check(!errors.length,errors.join('\n'));
    return {cases,invalid:invalid.length,clipboard:'OK',privacy:'OK',errors};
  } finally {await tab.close()}
}
