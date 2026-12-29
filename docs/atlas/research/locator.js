/* Offline source guide. Links go to the credited editions only on reader action. */
'use strict';
window.sourceGuide = function ({photos, refs, node, say, text, source, link, badge, atlasURL}) {
  const entries = q => window.OPEN_RESEARCH.locators?.[q.id] || [];
  function read(q, slug) {
    return entries(q).find(r => r.id === slug);
  }
  function scope(r) {
    if (r.columns) return say('仅限图十八「内里」之前所记的斗口。现存构件尺寸仍待实测。',
      'These are bracket modules before 內里 in figure 18. The standing brackets still need to be measured.');
    return r.limit ? text(r.limit) : '';
  }
  function citation(q, r) {
    const evidence = q.claims[r.claim];
    const sources = r.refs.map(k => {
      const record = refs[k] || photos.get(k);
      return '- '+k+' · '+text(record.label || record.title)+' <'+(record.url || record.source)+'>';
    });
    return [
      '## '+say('查原文','Source guide')+' · '+text(r.label),
      text(r.finding), text(r.where), scope(r),
      text(window.OPEN_RESEARCH.status[evidence.status])+' · '+text(evidence.heading),
      sources.join('\n'),
      say('仍待核对','Still needed')+' · '+text(r.ask)
    ].filter(Boolean).join('\n\n');
  }
  function columnKey(numbers) {
    const key = node('div',null,'column-key');
    const scale = node('div',null,'column-scale');
    scale.setAttribute('aria-hidden','true');
    // The column numbers locate text on the page. They encode no image or physical scale.
    for (let i = 9; i >= 1; i--) {
      const cell = node('span',String(i));
      if (numbers.includes(i)) cell.className = 'marked';
      scale.append(cell);
    }
    const range = numbers.length === 1 ? say('第 '+numbers[0]+' 栏','Column '+numbers[0]) :
      say('第 '+numbers.join('–')+' 栏','Columns '+numbers.join('–'));
    key.append(scale,node('p',range+' · '+say('自右向左，从「祈年殿」起数，略过「补建」。',
      'Count right to left from 祈年殿. Skip the short heading 補建.')));
    return key;
  }
  function show(visual, caption, q, active, actions) {
    const panel = node('div',null,'guide');
    const list = node('div',null,'guide-list');
    list.setAttribute('role','group');
    list.setAttribute('aria-label',say('选择原文位置','Select a source passage'));
    const page = node('div',null,'guide-page');
    page.id = 'entry-page';
    const head = node('div',null,'guide-head');
    head.append(node('b',active.refs[0]),badge(q.claims[active.claim].status));
    const finding = node('h3',text(active.finding));
    finding.id = 'entry-finding';
    page.setAttribute('role','region');
    page.setAttribute('aria-labelledby',finding.id);
    const place = node('p',text(active.where),'guide-locator');
    const sources = node('div',null,'guide-sources');
    page.append(head,finding);
    if (active.columns) page.append(columnKey(active.columns));
    page.append(place);
    const limit = scope(active);
    if (limit) page.append(node('p',limit,'guide-limit'));
    page.append(sources);
    for (const k of active.refs) {
      const a = source(k);
      a.target = '_blank';
      sources.append(a);
    }
    if (active.pair) {
      sources.append(link(atlasURL(active.pair.join('+')),
        say('并看火前与重建后旧影 →','Compare both historic views →'),'guide-pair'));
    }
    const ask = node('div',null,'guide-ask');
    ask.append(node('b',say('请帮忙查证','Help check this')),node('p',text(active.ask)));
    const controls = node('div',null,'guide-actions');
    const contribute = node('button',say('引用这条补证','Cite in a draft'),'primary');
    const share = node('button',say('分享这一条','Share this passage'),'secondary');
    contribute.id = 'entry-cite';
    share.id = 'entry-share';
    contribute.onclick = actions.contribute;
    share.onclick = actions.share;
    controls.append(contribute,share);
    page.append(ask,controls);
    for (const [i,r] of entries(q).entries()) {
      const b = node('button');
      b.dataset.entry = r.id;
      b.append(node('span',String(i+1).padStart(2,'0')),node('strong',text(r.label)));
      b.setAttribute('aria-pressed',String(active === r));
      b.setAttribute('aria-controls',page.id);
      b.onclick = () => {
        if (active !== r) actions.change(r);
      };
      list.append(b);
    }
    panel.append(list,page);
    visual.replaceChildren(panel);
    const note = node('span',say('标记只针对所引内容。外部原页需联网查阅。','Labels apply to the cited claims. Original pages require a connection.'));
    caption.replaceChildren(note);
    if (actions.supplement) {
      const more = link(actions.supplement,say('重建图档补编 ↗','Reconstruction records ↗'));
      more.target = '_blank';
      caption.append(' ',more);
    }
  }
  return {entries, read, show, citation};
};
