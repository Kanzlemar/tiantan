// Run on the research reader. This never follows an external link or submits a draft.
async page => {
  const base=page.url().split(/[?#]/)[0], local=base.startsWith('file:');
  const tab=await page.context().newPage(), errors=[];
  tab.on('pageerror',e=>errors.push(e.message));
  tab.on('request',r=>{
    if (r.method()!=='GET' || (/^https?:/.test(r.url()) && !r.url().startsWith(base.split('/research/')[0]+'/')))
      errors.push(r.url());
  });
  const el=s=>tab.locator(s);
  const check=(ok,msg)=>{if(!ok)throw new Error(msg+' at '+tab.url())};
  const open=(lang,id,pair='')=>tab.goto(base+'?lang='+lang+(pair?'&compare='+pair:'')+'#QN-00'+id);
  const fits=async()=>check(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Horizontal overflow');
  const tests=[
    [1,{ground:0,lower:1690,middle:3380,upper:5200,floor:5720,tread:5722,tip:36800}],
    [2,{ground:0,lower:1670,middle:3300,upper:5170}]
  ];
  let tested=0;
  try {
    for (const lang of ['zh','en']) {
      const width=lang==='zh'?1366:320;
      await tab.setViewportSize({width,height:860});
      for (const [id,levels] of tests) {
        await open(lang,id);
        await el('[data-mode=compare]').click();
        const count=await tab.evaluate(({levels,local})=>{
          const find=s=>document.querySelector(s);
          const selects=['#point-a','#point-b'].map(find);
          const mm=n=>(n/1000).toFixed(n%10===0?2:3)+' m';
          let n=0;
          for (const [left,a] of Object.entries(levels)) {
            for (const [right,b] of Object.entries(levels)) {
              if (a===b) continue;
              selects[0].value=left;
              selects[1].value=right;
              selects[1].dispatchEvent(new Event('change'));
              const formula=mm(b)+' − '+mm(a)+' = '+(b<a?'−':'')+mm(Math.abs(b-a));
              const valid=find('.pair-math').textContent===formula &&
                find('#pair-result strong').textContent===mm(Math.abs(b-a)) &&
                find('.pair-plate svg').getAttribute('aria-label').includes(formula) &&
                selects.every((sel,i)=>sel.querySelector('option:disabled')?.value===selects[1-i].value) &&
                (local || new URL(location.href).searchParams.get('compare')===left+'.'+right);
              if (!valid) throw new Error(left+' to '+right+' '+formula);
              n++;
            }
          }
          return n;
        },{levels,local});
        tested+=count;
        await el('[data-pair="ground.upper"]').click();
        const readings=await el('.pair-row strong').allTextContents();
        check(readings.join('|')===(id===1?'5.2 m|6 m|5.6 m':'5.17 m|5.71 m'),'Reported values');
        await el('.pair-reverse').click();
        check((await el('.pair-row strong').allTextContents()).join('|')===readings.join('|'),'Reversed sources');
        await fits();
        if (id===2) continue;
        await el('[data-pair="ground.tip"]').click();
        check((await el('.pair-row strong').allTextContents()).join('|')==='36.8 m|≈ 38 m','Estimated height');
        await el('#point-a').selectOption('upper');
        check(await el('.pair-row strong').textContent()==='31.6 m','Hall height');
        await el('[data-pair="floor.tread"]').click();
        check(await el('.pair-math').innerText()==='5.722 m − 5.72 m = 0.002 m','Tread vs datum');
        check(await el('.pair-row').count()===0,'Invented survey');
        await el('.pair-reverse').click();
        await el('#lang').click();
        check(await el('#point-a').inputValue()==='tread','Language reset');
        await el('#contribute').click();
        await el('#finding').fill('Private draft 9581');
        const draft=await el('#preview').inputValue();
        check(draft.includes('−0.002 m') && draft.includes('compare=tread.floor#QN-001'),'Draft interval');
        await el('#close').click();
        await el('#share').click();
        const share=await el('#preview').inputValue();
        check(share.includes('compare=tread.floor#QN-001') && !/Private draft|file:|localhost|127\.0/.test(share),'Share contents');
        await el('#close').click();
        await el('[data-mode=photos]').click();
        check(await el('.pair-controls').count()===0,'Photo switch');
        await el('#share').click();
        check(!(await el('#preview').inputValue()).includes('compare='),'Stale link');
        await el('#close').click();
        await el('[data-mode=compare]').click();
        check(await el('#point-a').inputValue()==='tread','Mode reset');
      }
      await open(lang,3,'middle');
      for (const [key,value] of [['lower','1.97 m'],['middle','1.24 m'],['upper','1.078 m']]) {
        await el('[data-pair="'+key+'"]').click();
        check(await el('#pair-result strong').textContent()===value,'Roof difference');
        check(await el('.pair-plate circle[stroke-dasharray]').count()===6,'Three roof pairs');
        await fits();
        tested++;
      }
      await open(lang,1,'ground.__proto__');
      check(await el('.levels').isVisible() && !await el('.pair-controls').count(),'Invalid interval');
      await open(lang,4,'upper.floor');
      check(!await el('[data-mode=compare]').count() && await el('.photos').isVisible(),'Wrong topic');
    }
    await open('zh',1,'upper.floor');
    check(await el('#pair-result strong').textContent()==='0.52 m','Deep link');
    if (!local) {
      await el('#next').click();
      check(!await el('.comparison').count(),'Leaked interval to next topic');
      await tab.goBack();
      await el('#point-a').waitFor();
      check(await el('#point-a').inputValue()==='upper','History lost interval');
    }
    check(tested===114 && !errors.length,errors.join(', '));
    return {cases:tested, languages:2, share:'OK', errors};
  } finally {
    await tab.close();
  }
}
