// Run against the public reader, a local server, or a file extracted from the atlas ZIP.
async page => {
  const base = page.url().split(/[?#]/)[0], file = base.startsWith('file:');
  const tab = await page.context().newPage(), errors = [];
  const el = s => tab.locator(s);
  const check = (ok,label) => { if (!ok) throw Error(label+' at '+tab.url()); };
  const active = '[data-entry][aria-pressed=true]';
  const canonical = 'https://kelaocai.github.io/tiantan/research/?lang=';
  const open = (lang,id,query='') => tab.goto(base+'?lang='+lang+query+'#'+id);
  const secret = 'local-draft-sentinel';
  tab.on('pageerror',e=>errors.push(e.message));
  tab.on('response',r=>{if (r.status()>=400) errors.push(r.status()+' '+r.url());});
  tab.on('request',r=>{
    if (r.method()!=='GET' || (/^https?:/.test(r.url()) && !r.url().startsWith(base.split('/research/')[0]+'/')))
      errors.push(r.url());
  });
  try {
    const {questions,locators,status,urls} = await page.evaluate(()=>{
      const {questions,locators,status,refs} = window.OPEN_RESEARCH;
      const urls = Object.fromEntries(window.QINIAN_ATLAS.items.map(r=>[r.id,r.source]));
      for (const [k,r] of Object.entries(refs)) urls[k] = r.url;
      return {questions,locators,status,urls};
    });
    let cases=0;
    for (const [i,lang,width] of [[0,'zh',1280],[1,'en',320]]) {
      await tab.setViewportSize({width,height:880});
      for (const q of questions) {
        const entries=locators[q.id];
        check(entries?.length,'Empty source guide');
        await open(lang,q.id);
        const first = q.dimensions ? 'diagram' : 'photos';
        check(await el('#modes [aria-pressed=true]').getAttribute('data-mode')===first,'Changed default');
        const mode=el('[data-mode=sources]');
        await mode.click();
        check(await mode.evaluate(b=>b===document.activeElement),'Mode lost focus');
        for (const r of entries) {
          const query = '&entry='+r.id;
          const url = canonical+lang+query+'#'+q.id;
          await el('[data-entry="'+r.id+'"]').click();
          check(await el(active).getAttribute('data-entry')===r.id,'Selection');
          if (!file) check(new URL(tab.url()).searchParams.get('entry')===r.id,'History');
          check(await el('#entry-finding').textContent()===r.finding[i],'Reading');
          check(await el('.guide-locator').textContent()===r.where[i],'Locator');
          check(await el('.guide-ask p').textContent()===r.ask[i],'Open question');
          check(await el('#entry-page .badge').textContent()===status[q.claims[r.claim].status][i],'Status');
          const links=await el('.guide-sources .cite').evaluateAll(aa=>aa.map(a=>a.getAttribute('href')));
          check(links.join('|')===r.refs.map(k=>urls[k]).join('|'),'Sources');
          const cols=await el('.column-scale .marked').allTextContents();
          check(cols.reverse().join(',')===(r.columns||[]).join(','),'Reading order');
          if (r.pair) check((await el('.guide-pair').getAttribute('href')).endsWith('#'+r.pair.join('+')),'Old views');
          check(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Horizontal overflow');
          await el('#entry-cite').click();
          await el('#origin').fill(secret);
          const preview=await el('#preview').inputValue();
          check([secret,r.finding[i],r.where[i],r.ask[i],...links].every(k=>preview.includes(k)),'Missing citation');
          check(preview.includes(url)===!!q.issue,'Publication state');
          check(await el('#open-thread').getAttribute('href')===(q.issue?'https://github.com/kelaocai/tiantan/issues/'+q.issue:null),'Thread');
          await el('#close').click();
          await el('#entry-share').click();
          const share=await el('#preview').inputValue();
          check(!share.includes(secret) && !/file:|localhost|127\.0\.0\.1/.test(share),'Private draft leaked');
          check(share.includes(url)===!!q.issue && share.includes(r.where[i]),'Shared passage');
          if (r.limit) check(share.includes(r.limit[i]),'Missing scope');
          await el('#close').click();
          // Open a fresh URL as a reader following a link from the discussion.
          await open(lang,q.id,query+'&test=reload');
          check(await el(active).getAttribute('data-entry')===r.id,'Deep link');
          check(!await el('#entry-warning').isVisible(),'Unexpected fallback');
          check(await el('#entry-finding').textContent()===r.finding[i],'Wrong language');
          cases++;
        }
        await el('#lang').click();
        check(await el('#entry-finding').textContent()===entries.at(-1).finding[1-i],'Language switch');
        await el('[data-mode='+first+']').click();
        check(!await el('#entry-page').count(),'Stale entry');
        if (!file) check(!new URL(tab.url()).searchParams.has('entry'),'Stale URL');
        await el('.passages button').first().click();
        check(await el(active).count()===1,'Claim shortcut');
      }
    }
    const invalid = [
      ['QN-001','&entry=lower'],['QN-001','&entry='],['QN-001','&entry=constructor'],
      ['QN-001','&entry=steps&entry=steps'],['QN-001','&entry=steps&compare=upper.floor'],
      ['QN-004','&entry=lower&region=bad'],['QN-004','&entry=../lower'],
      ['QN-999','&entry=steps'],['','&entry=steps']
    ];
    for (const [id,query] of invalid) {
      await open('zh',id,query);
      check(await el('#entry-warning').isVisible() && !await el('#entry-page').count(),'Invalid link accepted');
      if (!file) check(!new URL(tab.url()).searchParams.has('entry'),'Invalid URL retained');
      await el('#share').click();
      check(!/[?&](entry|compare|region)=/.test(await el('#preview').inputValue()),'Invalid link copied');
      await el('#close').click();
    }
    await tab.setViewportSize({width:1190,height:864});
    await open('zh','QN-001','&entry=steps&unknown='+secret);
    await el('#share').click();
    check(!(await el('#preview').inputValue()).includes(secret),'Unknown parameter copied');
    await el('#close').click();
    await el('[data-mode=compare]').click();
    check(await el('#pair-result strong').textContent()==='0.52 m','Height comparison');
    await el('[data-mode=sources]').click();
    await el('#entry-cite').click();
    check(!(await el('#preview').inputValue()).includes('&compare='),'Stale model reading');
    await el('#close').click();
    await el('[data-question=QN-004]').first().click();
    await el('[data-mode=photos][aria-pressed=true]').waitFor();
    check(!await el('#entry-warning').isVisible(),'Cross-topic warning');
    if (!file) {
      await tab.goBack();
      check(await el(active).getAttribute('data-entry')==='steps','Back navigation');
    }
    await tab.goto(new URL('../index.html?lang=zh#M05',base).href);
    const plate=el('#panes .question[href$="QN-004"]');
    check((await plate.getAttribute('href')).includes('&entry=lower#'),'Atlas route');
    await plate.click();
    check(await el(active).getAttribute('data-entry')==='lower','Atlas to figure');
    for (const lang of ['en','zh']) {
      for (const [id,slug] of [['QN-001','levels-057'],['QN-003','width-057']]) {
        await tab.goto(new URL('../index.html?lang='+lang+'#M06',base).href);
        check(!await el('#panes img').count(),'Restricted plate embedded');
        const route=el('#panes .question[href$="'+id+'"]');
        check((await route.getAttribute('href')).endsWith('lang='+lang+'&entry='+slug+'#'+id),'Page 057 route');
        await route.click();
        check(await el(active).getAttribute('data-entry')===slug,'Wrong reading of page 057');
        check(await el('#entry-page .badge.open').count()===1,'Reading must stay open');
        check((await el('#caption a').getAttribute('href')).endsWith(
          'QING-REBUILD'+(lang==='en'?'.en':'')+'.md'+(file?'':'#hall-057')),'Supplement link');
        await el('[data-mode=compare]').click();
        check(!await el('.pair-row').count(),'Provisional value in measurement rows');
        if (id==='QN-001') {
          await el('[data-pair="floor.tread"]').click();
          check(!await el('.pair-explain .passages').count(),'Unrelated reading');
          await el('[data-pair="upper.floor"]').click();
          await el('.pair-reverse').click();
          check(await el('#pair-result strong').textContent()==='0.52 m','Model rise changed');
        }
        await el('.pair-explain .passages button').click();
        check(await el(active).getAttribute('data-entry')===slug,'Comparison to source');
        await el('#entry-share').click();
        const citation=await el('#preview').inputValue();
        check(citation.includes('&entry='+slug+'#'+id) && !citation.includes('&compare='),'Mixed source and model');
        await el('#close').click();
      }
    }
    check(!errors.length,errors.join(', '));
    return {cases,invalid:invalid.length,privacy:'OK',errors};
  } finally { await tab.close(); }
}
