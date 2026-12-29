/* Use integer pixels on the credited WebP. Never turn URL input into a filename. */
'use strict';
window.plateRegions = function ({photos, node, say, text}) {
  const details = window.OPEN_RESEARCH.details || {};
  const serialize = ({id, version, box}) => [id,version,...box].join('.');
  function example(id) {
    const row = details[id], im = photos.get(id)?.image;
    if (row && im && im.imagesHash.slice(0,12) === row.version) return {id,...row};
  }
  function read(q, value) {
    if (!value || value.length > 64) return;
    const [id, version, ...coords] = value.split('.');
    if (!q.plates.slice(0,2).includes(id) || example(id)?.version !== version || !version) return;
    const box = coords.map(Number), [x,y,w,h] = box;
    const [width,height] = photos.get(id).image.viewSize;
    if (box.length !== 4 || !box.every(Number.isSafeInteger) || w < 96 || w*3 !== h*4 ||
        x < 0 || y < 0 || x+w > width || y+h > height) return;
    const detail = {id, version, box};
    return serialize(detail) === value ? detail : undefined;
  }

  function citation({id, version, box}) {
    const {image:im, source} = photos.get(id);
    return [
      say('图版局部','Plate detail')+' · '+id+' · WebP '+im.viewSize.join(' × ')+' px · '+version,
      say('左上角为原点，向右、向下、宽、高','From top left, right / down / width / height')+
        ' · '+box.join(', ')+' px',
      im.author+' · '+im.license+' · '+source+' · '+im.licenseUrl,
      say('坐标只定位图册中的图像，不代表实物尺寸。','Coordinates locate the atlas preview only. They give no physical dimensions.')
    ].join('\n\n');
  }

  function show(host, region, {credit, back, change, url, contribute}) {
    const {id} = region, photo = photos.get(id), preset = example(id);
    const [width,height] = photo.image.viewSize;
    const root = node('div', null, 'detail');
    const main = node('figure'), crop = node('div', null, 'detail-crop');
    const enlarged = node('img');
    enlarged.alt = text(photo.title)+say(' · 所选局部',' · Selected detail');
    enlarged.src = '../images/'+id+'.webp';
    crop.append(enlarged);
    main.append(crop, credit(photo));

    const panel = node('div',null,'detail-panel');
    const bar = node('div',null,'detail-heading');
    const leave = node('button',say('← 双图对照','← Both plates'));
    leave.id = 'detail-back';
    leave.onclick = back;
    bar.append(node('strong',id+' · '+say('图版定位','Locate detail')),leave);
    const map = node('button');
    map.id = 'detail-map';
    map.setAttribute('aria-label',say('移动取景框','Move selection')+' · '+id);
    map.setAttribute('aria-describedby','detail-tip detail-coords');
    const thumbnail = enlarged.cloneNode(), frame = node('span');
    thumbnail.alt = '';
    thumbnail.draggable = false;
    // Fit the map to the full preview, including portrait images. No letterboxing.
    map.style.maxWidth = (240*width/height)+'px';
    map.append(thumbnail, frame);
    const tip = node('p',say('点小图移动选框，或用方向键微调。','Tap the overview or use arrow keys to move the box.'));
    tip.id = 'detail-tip';
    const line = node('label');
    const size = node('input');
    size.id = 'detail-zoom';
    size.type = 'range';
    size.min = 24;
    size.max = Math.floor(Math.min(width/4,height/3));
    line.append(say('放大','Zoom'),size);
    const coords = node('output');
    coords.id = 'detail-coords';
    const reset = node('button',say('还原示例 · ','Reset · ')+text(preset.label));
    reset.id = 'detail-reset';
    panel.append(bar,map,tip,line,coords,reset);

    const actions = node('div',null,'detail-actions');
    const note = node('button',say('引用这处细节','Cite this detail'),'primary');
    note.id = 'detail-cite';
    note.onclick = contribute;
    actions.append(note);
    const copy = node('button',say('复制定位链接','Copy link'),'secondary');
    copy.id = 'detail-copy';
    const fallback = node('input');
    fallback.id = 'detail-url';
    fallback.readOnly = true;
    fallback.setAttribute('aria-label',say('定位链接','Link to this detail'));
    const feedback = node('span');
    feedback.setAttribute('role','status');
    if (url) actions.append(copy, feedback, fallback);
    copy.onclick = async () => {
      const target = url();
      try {
        await navigator.clipboard.writeText(target);
        if (url() === target) feedback.textContent = say('已复制。','Copied.');
      } catch {
        if (url() !== target) return;
        fallback.hidden = false;
        fallback.value = target;
        fallback.select();
        feedback.textContent = say('请复制下方链接。','Copy the link below.');
      }
    };
    root.append(main,panel,actions);
    host.replaceChildren(root);

    let [x,y,w,h] = region.box;
    const pct = (n,d) => n*100/d+'%';
    function paint() {
      x = Math.max(0, Math.min(width-w, Math.round(x)));
      y = Math.max(0, Math.min(height-h, Math.round(y)));
      const box = [x,y,w,h];
      const next = {...region,box};
      Object.assign(frame.style,{left:pct(x,width),top:pct(y,height),width:pct(w,width),height:pct(h,height)});
      Object.assign(enlarged.style,{left:pct(-x,w),top:pct(-y,h),width:pct(width,w),height:pct(height,h)});
      size.value = Number(size.max)+Number(size.min)-w/4;
      size.setAttribute('aria-valuetext',w+' × '+h+' px');
      coords.textContent = 'x '+x+'   y '+y+'   ·   '+w+' × '+h+' px';
      reset.disabled = serialize(next) === serialize(preset);
      fallback.hidden = true;
      fallback.value = feedback.textContent = '';
      change(next);
    }
    map.onclick = event => {
      if (!event.detail) return;
      const rect = map.getBoundingClientRect();
      x = (event.clientX-rect.left)*width/rect.width-w/2;
      y = (event.clientY-rect.top)*height/rect.height-h/2;
      paint();
    };
    map.onkeydown = event => {
      const delta = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
      if (!delta || event.altKey || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      const step = event.shiftKey ? 10 : 1;
      x += step*delta[0];
      y += step*delta[1];
      paint();
    };
    size.oninput = () => {
      const unit = Number(size.max)+Number(size.min)-size.valueAsNumber;
      x += (w-4*unit)/2;
      y += (h-3*unit)/2;
      w = 4*unit;
      h = 3*unit;
      paint();
    };
    reset.onclick = () => {
      [x,y,w,h] = preset.box;
      paint();
      map.focus({preventScroll:true});
    };
    paint();
  }
  return {read, example, serialize, citation, show};
};
