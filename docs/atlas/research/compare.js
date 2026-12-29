/* Compare reviewed model coordinates only. Published heights are read-only context. */
'use strict';
(() => {
  const {comparisons,refs} = window.OPEN_RESEARCH;
  const names = {
    ground:['地面零点','Ground'], lower:['下层坛面','Lower terrace'],
    middle:['中层坛面','Middle terrace'], upper:['上层坛面','Upper terrace'],
    floor:['柱础底','Column-base datum'], tread:['最上一级踏面','Top tread'], tip:['宝顶顶点','Finial tip']
  };
  const eaves = {lower:['下檐','Lower'],middle:['中檐','Middle'],upper:['上檐','Upper']};
  const initial = {'QN-001':'upper.floor','QN-002':'ground.upper','QN-003':'lower'};
  const metres = mm => (mm/1000).toFixed(mm%10===0 ? 2 : 3)+' m';
  function valid(id, choice) {
    const data = comparisons[id];
    if (!data || !choice) return false;
    const keys = choice.split('.');
    if (data.radii) return Object.hasOwn(data.radii,choice);
    return keys.length === 2 && keys[0] !== keys[1] && keys.every(k=>Object.hasOwn(data.levels,k));
  }
  function create(tag, label, cls) {
    const el=document.createElement(tag);
    if (cls) el.className=cls;
    if (label != null) el.textContent=label;
    return el;
  }

  function show(root, caption, q, en, choice, onChange, locate) {
    const pick = pair => pair[Number(en)];
    const t = (zh,english) => en ? english : zh;
    const data = comparisons[q.id], roof=!!data.radii, mound=q.id==='QN-002';
    const selected = valid(q.id,choice) ? choice : initial[q.id];
    const panel=create('div',null,'comparison'), controls=create('div',null,'pair-controls');
    const plate=create('div',null,'pair-plate'), result=create('div',null,'pair-result');
    const figure=create('div',null,'pair-figure');
    const context=create('div',null,'pair-context'), presets=create('div',null,'pair-presets');
    panel.append(figure,controls,context);
    figure.append(plate,presets);
    root.replaceChildren(panel);
    const output=create('output');
    output.id='pair-result';
    output.setAttribute('aria-live','polite');
    output.setAttribute('aria-atomic','true');
    const math=create('div',null,'pair-math'), direction=create('div',null,'pair-direction');
    result.append(output,math,direction);
    const citation = key => {
      const a=create('a',key+' · '+pick(refs[key].label)+' ↗','pair-cite');
      a.href=refs[key].url;
      a.rel='noreferrer';
      a.target='_blank';
      return a;
    };
    const title=create('h4',roof?t('同一檐层的两版半径','Two versions, one tier'):t('选择两个模型标高','Choose two model levels'));
    controls.append(title);
    const choices=[];
    const shortcuts=[];
    function shortcut(key,label) {
      const b=create('button',label);
      b.type='button';
      b.dataset.pair=key;
      b.onclick=()=>update(key);
      shortcuts.push(b);
      presets.append(b);
    }
    if (roof) {
      const versions=create('div',null,'pair-versions');
      for (const [i,text] of [t('原片','Film'),t('光影研究版','Lighting study')].entries()) {
        const row=create('div');
        row.append(create('b',i?'B':'A','endpoint'),create('span',text),create('strong'));
        choices.push(row.lastChild);
        versions.append(row);
      }
      controls.append(versions);
      for (const [key,name] of Object.entries(eaves)) shortcut(key,pick(name));
    } else {
      for (const id of ['a','b']) {
        const label=create('label');
        const select=create('select');
        select.id='point-'+id;
        select.setAttribute('aria-label',id==='a'?t('起点 A','Start A'):t('终点 B','End B'));
        for (const key of Object.keys(data.levels)) select.add(new Option(pick(names[key]),key));
        label.append(create('b',id.toUpperCase(),'endpoint'),select);
        controls.append(label);
        choices.push(select);
        select.onchange=()=>update(choices.map(el=>el.value).join('.'));
      }
      const reverse=create('button',t('交换起止点 ⇅','Swap endpoints ⇅'),'pair-reverse');
      reverse.type='button';
      reverse.onclick=()=>update(choices[1].value+'.'+choices[0].value);
      controls.append(reverse);
      if (mound) {
        shortcut('ground.upper',t('三层合计','All tiers'));
        shortcut('ground.lower',t('下层','Lower'));
        shortcut('lower.middle',t('中层','Middle'));
        shortcut('middle.upper',t('上层','Upper'));
      } else {
        shortcut('upper.floor',t('52 厘米','52 cm'));
        shortcut('floor.tread',t('2 毫米','2 mm'));
        shortcut('ground.upper',t('三层殿基','Terraces'));
        shortcut('upper.tip',t('殿高','Hall'));
        shortcut('ground.tip',t('通高','Overall'));
      }
    }
    controls.append(result);
    function report(span) {
      context.replaceChildren();
      const info=create('div',null,'pair-explain'), list=create('div',null,'pair-readings');
      context.append(info,list);
      // An open reading belongs beside the explanation, never in the measurement rows.
      const guide=roof ? locate?.('width-057') : span==='upper.floor' ? locate?.('levels-057') : null;
      if (roof) {
        info.append(create('h4',t('同一比例，俯视两条檐线','Two eave plans to the same scale')),
          create('p',t('实线为原片，虚线为研究版。半径从殿心量起。两版均为模型，不能据此认定实物出檐或修缮前后的变化。',
            'Solid circles show the film. Dashed circles show the lighting study. Both radii start at the hall axis. Neither establishes the actual overhang or a change to the building.')));
        if (guide) info.append(guide);
        list.append(citation('ROOF'),citation('STUDY'));
        return;
      }
      const rows=data.readings.filter(r=>r.span===span);
      info.append(create('h4',rows.length?t('对读原文','Compare the publications'):t('这段高差还缺直接证据','This interval needs direct evidence')));
      let note=t('所列原文谈及相应部位，起止点和取整口径仍需核对。','The sources discuss this part of the building. Their endpoints and rounding still need checking.');
      if (!rows.length) note=t('已核对的资料未单列这两个端点的高差。欢迎提供注明两端标高和统一零点的剖面。','The sources checked so far do not give this interval. A survey showing both levels against one datum would help.');
      if (!mound && span==='ground.upper') note=t('另有同一机构 2019 年 4 月的文章也写 6 米。重复刊载不能证明有多次独立测量。起止点和取整方式待核。','An April 2019 article by the same authority also gives 6 m. Repetition does not establish independent measurements. Endpoints and rounding remain open.');
      if (!mound && span==='ground.tip') note=t('天坛公园的约 38 米包括坛与殿。另一篇介绍写“殿高 38 米”，未说明从哪里量起，不能再加一次坛高。','The park’s estimate of 38 m includes the terraces. Another account gives 38 m for the hall without specifying a starting point. Adding the terraces again is unwarranted.');
      if (span==='floor.tread') note=t('2 毫米是两套建模取值之间的差距。最上一级踏面不含另绘的铺面。实物高差待测。','This 2 mm gap comes from separate modelling choices. The tread excludes the additional paving. The real rise is unknown.');
      if (mound && span==='ground.upper') note=t('两种通高相差 54 厘米。分层数值相加得到 5.17 米。转引的 5.71 米需复查《天坛志》2006 年版第 30–31 页。','The totals differ by 54 cm. The tiers add to 5.17 m. Check the quoted 5.71 m against the 2006 gazetteer, pp. 30–31.');
      info.append(create('p',note));
      if (guide) info.append(guide);
      if (!mound && ['ground.upper','ground.tip'].includes(span)) info.append(citation('APRIL'));
      for (const row of rows) {
        const item=create('div',null,'pair-row');
        const value=(row.type==='approximate'?'≈ ':'')+row.metres+' m';
        const label=create('div');
        label.append(create('span',pick(row.scope)),citation(row.source));
        item.append(create('strong',value),label);
        list.append(item);
      }
      if (!rows.length) list.append(...(mound?['MOUND']:['STEPS','HALL',...(span.endsWith('.tip')?['TIP']:[])]).map(citation));
    }
    function update(key) {
      if (!valid(q.id,key)) return;
      const ids=key.split('.');
      const numbers=roof?data.radii[key]:ids.map(k=>data.levels[k]);
      const [a,b]=numbers, change=b-a;
      const pair=roof?[t('原片','Film'),t('光影研究版','Lighting study')]:ids.map(k=>pick(names[k]));
      choices.forEach((el,i)=>{
        if (roof) el.textContent=metres(numbers[i]);
        else {
          el.value=ids[i];
          for (const option of el.options) option.disabled=option.value===ids[1-i];
        }
      });
      shortcuts.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.pair===key)));
      const diff=metres(Math.abs(change));
      const formula=metres(b)+' − '+metres(a)+' = '+(change<0?'−':'')+diff;
      const sign=roof?(change<0?t('半径减小','Radius decreases'):t('半径增加','Radius increases')):
        (change<0?t('从 A 到 B 下降','Drop from A to B'):t('从 A 到 B 上升','Rise from A to B'));
      const summary=(roof?pick(eaves[key])+' · ':'')+pair[0]+' → '+pair[1]+' · '+formula;
      output.replaceChildren(create('span',sign),create('strong',diff));
      math.textContent=formula;
      direction.textContent=t('模型参数 · 未经实测','Model values · unsurveyed');
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('viewBox','0 0 760 384');
      svg.setAttribute('role','img');
      svg.setAttribute('aria-label',summary);
      svg.innerHTML=window.comparisonPlate(q,ids,numbers.map(metres));
      plate.replaceChildren(svg);
      const span=change<0?[...ids].reverse().join('.'):key;
      report(span);
      caption.textContent=roof?t('从殿心量至最外瓦当。浅色圈为另外两层，选中层按同一比例叠合。','Radii run from the axis to the outer tile ends. Faint lines show the other tiers.'):
        mound?t('标高取自下方剖面。上方平面比例单独缩放，栏板和台阶仅示意。','Levels refer to the section below. The plan above uses a different scale. Stairs and railings are schematic.'):
        t('图上位置按模型标高绘制，细小差异请看读数。毫米只表示计算单位。','Positions follow model levels. Use the numbers for small differences. Millimetres denote calculation units only.');
      onChange(key,summary);
    }
    update(selected);
  }
  window.evidenceComparison = {show,valid};
})();
