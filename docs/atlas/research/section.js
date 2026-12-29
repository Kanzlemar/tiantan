/* The ruled section uses model levels. The cutaway details are illustrative. */
'use strict';
(() => {
  const series = (count, fn) => Array.from({length:count}, (_,i) => fn(i)).join('');
  const path = (d, fill='none', stroke='#254854', width=1) =>
    `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  function box(x,y,w,h,fill,line='#284e54',size=.8) {
    return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${line}" stroke-width="${size}"/>`;
  }
  function dot(x,y,r,fill) {
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  }
  function label(x,y,value,cls='dimension',anchor='start') {
    return `<text x="${x}" y="${y}" text-anchor="${anchor}" class="${cls}">${value}</text>`;
  }
  const gold='#ddad5d', blue='#174861', red='#a94730', ink='#1c414c';
  const grid = `<defs>
    <pattern id="minor" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M0 20V0H20" fill="none" stroke="#a6bdb6" stroke-opacity=".38"/></pattern>
    <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5L5 0" stroke="#829a95" stroke-width=".6"/></pattern>
    <linearGradient id="glaze" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#1e4e64"/><stop offset="1" stop-color="#367a8b"/></linearGradient>
  </defs><rect width="760" height="384" fill="url(#minor)"/>`;
  const mirror = shape => shape+'<g transform="translate(760 0) scale(-1 1)">'+shape+'</g>';
  function platforms(radii,heights,base,scale,active) {
    let z=base;
    return radii.map((r,i)=>{
      const extent=r*scale, h=heights[i]*scale, x=380-extent;
      z-=h;
      const count=Math.round(extent/14);
      return box(x,z,extent*2,h,'#e2e4d9')+box(x,z+2,extent*2,h-4,'url(#hatch)')+
        mirror(series(count,k=>{
          const s=x+k*extent/count;
          return box(s,z-7,extent/count,6,'#f7f3e5','#537074',.6)+
            box(s+2,z-9,2,10,'#d5dbd3')+dot(s+3,z-10,1.55,ink);
        }))+box(x,z-1,extent*2,2,active===i?red:'#f9f7ea',active===i?red:ink)+
        box(352,z,56,h,'#f8f7e9')+series(8,j=>path(`M352 ${z+(j+1)*h/9}h56`,'none','#789190',.6));
    }).join('');
  }
  function hall(profile, dims, base, scale, active=-1) {
    const y=z=>base-scale*(dims.floor+z);
    const lower=y(0);
    const post = (radius,width,h) => {
      const x=380+scale*radius;
      return box(x-width/2,y(h),width,h*scale,red,'#703e30')+
        box(x-width/2-2,lower-3,width+4,3,'#e3e0cb')+
        box(x-width/2,y(h)+4,width,5,gold)+
        series(3,i=>box(x-width/2-1-3*i,y(h)-3*i-3,width+2+6*i,3,i===1?gold:'#2d6769'));
    };
    const frame = post(3.56,8,19.2)+post(8.22,5,11.9)+post(12.1,5,5.87)+
      [[5.87,12.1],[11.9,8.22],[19.2,5.5],[21.7,4.6],[24.6,2.7]].map(([h,r])=>
        box(380,y(h),scale*r,4,blue)+path(`M380 ${y(h)+1.5}h${scale*r}`,'none',gold,.8)).join('')+
      path(`M380 ${y(26.6)}L${380+scale*5.5} ${y(19.2)}H380Z`,'#e8d8b7')+
      box(380,lower-4,13.6*scale,4,'#dedacc');
    const lattice = [5.87,11.9,19.2].map((h,i)=>{
      const bottom=y([0,9,14.7][i]),top=y(h)+5,width=[12.08,9.8,6.72][i]*scale;
      const n=[6,5,4][i], step=width/n;
      return box(380-width,top,width,bottom-top,red)+series(n,j=>{
        const x=380-(j+1)*step;
        return box(x+2,top+2,step-4,(bottom-top)*.6,gold,'#7a3f31',.5)+
          box(x+3,top+3,step-6,(bottom-top)*.6-2,'#24525c')+
          series(3,k=>path(`M${x+3} ${top+6+k*3}h${step-6}`,'none','#ebd9a1',.58))+
          box(x+2,bottom-8,step-4,6,red,'#e5b66b',.6);
      });
    }).join('');
    const roofs = profile.map(([ro,ri,h0,h1,exponent],level)=>{
      const X=r=>380+r*scale, width=ro*scale;
      const curve = u=>[X(ro+(ri-ro)*u),y(h0+(h1-h0)*(.39*u+.61*Math.pow(u,exponent)))];
      const line=series(20,k=>'L'+curve((k+1)/20).join(' '));
      const edge = `M${X(ro)} ${y(h0)}${line}`;
      const accent=active===level?'#a84123':ink;
      const section = path(edge+`v4L${X(ro)} ${y(h0)+5}Z`,'#e5b96e',accent,1.15)+
        path(`M380 ${y(h1)+4}H${X(ri)}L${X(ro)} ${y(h0)+6}l-10 3L${X(ri)} ${y(h1)+8}H380`,'#ae6240')+
        series(10,k=>dot(...curve(k/10),1.28,ink));
      const fill = path(edge+`H380V${y(h0)}Z`,'url(#glaze)',accent)+
        series(21,k=>{
          const f=(k+.4)/21;
          const pts = series(18,j=>{
            const [x,cy]=curve((j+1)/18);
            return `L${380+(x-380)*f} ${cy}`;
          });
          return path(`M${380+f*width} ${y(h0)}${pts}`,'none','#9ac6c4',.67);
        });
      const trim = box(380-width,y(h0),width*2,4,blue,accent)+
        path(`M${380-width} ${y(h0)+4}h${2*width}`,'none',gold,1.6)+
        series(7,k=>box(380-(k+1)*width/8-6,y(h0)+5,12,4,'#326363')+
          box(380-(k+1)*width/8-3,y(h0)+9,6,4,gold));
      return section+'<g transform="translate(760 0) scale(-1 1)">'+fill+'</g>'+trim;
    }).join('');
    const cap=base-dims.tip*scale;
    const capScale=(y(profile[2][3])-cap)/29;
    return mirror(frame)+lattice+roofs+
      `<g transform="translate(380 ${cap}) scale(${capScale})">`+
      path('M0 0c-4 3-9 7-7 13l4 5-7 4-3 7h26l-3-7-7-4 4-5c2-6-3-10-7-13Z',gold)+
      path('M-10 22h20m-18 3h16','none',ink,1)+'</g>'+
      path(`M380 ${cap-13}V${base}`,'none','#557678',.75);
  }
  function stairDetail(dims, en) {
    const x=34,y=108;
    const a=dims.tiers.reduce((s,h)=>s+h,0);
    return box(x,y,190,113,'#f9f7ed','#a3b9b0')+
      label(x+12,y+22,en?'RISERS  /  DETAIL':'殿前踏跺  /  局部放大','tiny')+
      path('M43 198h34v-14h25v-14h25v-14h83v50H43Z','#dae3db')+
      path('M43 198h34v-14h25v-14h25v-14h83','none',red,2.5)+
      path('M52 156h15m-7.5 0v42m-7.5 0h15','none',ink)+
      label(71,151,'≈ '+(dims.floor-a).toFixed(2)+' m','dimension')+
      label(205,191,'3 × '+dims.step+' m','tiny','end');
  }

  function plan(radii, scale, active) {
    const cx=380,cy=134;
    const circles=radii.map((r,i)=>{
      const size=r*scale;
      return `<circle cx="380" cy="134" r="${size}" stroke="${i===active?red:ink}" stroke-width="${i===active?2:1}" fill="#eef0e7"/>`+
        series(4,j=>`<g transform="rotate(${j*90} 380 134)">${box(cx-9,cy-size-12,18,13.5,'#edeee6')}${
          series(8,k=>path(`M371 ${cy-size-12+1.5*(k+1)}h18`,'none',ink,.53))}</g>`);
    }).join('');
    return circles+dot(cx,cy,3,ink)+path('M380 22v224M267 134h226','none','#7c8f91',.7);
  }
  function pointer(x,y,ty,value) {
    return path(`M${x} ${y}H${Math.max(545,x+12)}L628 ${ty}H720`,'none',red,1.3)+
      dot(x,y,5,'#fff')+dot(x,y,3.3,red)+label(720,ty-7,value,'dimension','end');
  }
  // The comparison reuses the model section. A and B labels stay on opposite
  // sides, even when the endpoints are closer than a single screen pixel.
  window.comparisonPlate = (q, keys, labels) => {
    const {profile,comparisons} = window.OPEN_RESEARCH;
    const {levels,radii} = comparisons[q.id];
    const colors=['#086365','#a43b21'];
    function pin(i,x,y,cy) {
      const right=i===1, edge=right?650:110, color=colors[i];
      const cy1=cy+18;
      return path(`M${edge} ${cy1}V${y}H${x}`,'none','#fffef7',5)+
        path(`M${edge} ${cy1}V${y}H${x}`,'none',color,2.3)+
        dot(x,y,7,'#fff')+dot(x,y,4.8,color)+
        box(edge-100,cy-21,200,42,color,color)+
        label(edge,cy+8,(right?'B':'A')+'  '+labels[i],'pin','middle');
    }
    let art=grid;
    if (radii) {
      const cy=190, scale=.0098;
      // A common plan scale, one film circle and one fitted circle per tier.
      for (const [key,pair] of Object.entries(radii)) {
        for (const [i,r] of pair.entries()) {
          const focus=keys[0]===key;
          art+=`<circle cx="380" cy="${cy}" r="${r*scale}" fill="none" stroke="${focus?colors[i]:'#afc1b9'}"
            stroke-width="${focus?4:1.35}" stroke-dasharray="${i?'9 5':'none'}"/>`;
        }
      }
      const [a,b] = radii[keys[0]].map(x=>x*scale);
      return art+path('M380 15V365','none','#5c797a')+
        path(`M${380-a} ${cy}H380`,'none',colors[0],3)+
        path(`M380 ${cy}H${380+b}`,'none',colors[1],3)+dot(380,cy,6,ink)+
        pin(0,380-a,cy,94)+pin(1,380+b,cy,94);
    }
    const mound=q.id==='QN-002', scale=mound?11.5:7.65, base=mound?294:330;
    const sizes=mound?profile.mound:profile.altar;
    const radiiAt={ground:sizes[0]+1,lower:(sizes[0]+sizes[1])/2,
      middle:(sizes[1]+sizes[2])/2,upper:mound?sizes[2]*.64:22,floor:12.1,tread:12.95,tip:0};
    if (mound) art+='<g transform="translate(0 -24)">'+plan(sizes,3.05,-2)+'</g>';
    art+=platforms(sizes,q.dimensions.tiers,base,scale,-2);
    if (!mound) art+=hall(profile.roofs,q.dimensions,base,scale);
    const grade=scale*(sizes[0]+1.9);
    art+=path(`M${380-grade} ${base}h${grade*2}`,'none',ink,1.6);
    return art+keys.map((key,i)=>pin(i,380+(i?1:-1)*scale*radiiAt[key],
      base-scale*levels[key]/1000,mound?126:144)).join('');
  };

  window.drawSection = (root,caption,q,en,questions) => {
    const {profile}=window.OPEN_RESEARCH;
    const say=(z,e)=>en?e:z;
    const mound=q.id==='QN-002', roof=q.id==='QN-003';
    const dims=questions.find(r=>r.id==='QN-001').dimensions;
    const d=q.dimensions;
    const lower = d.tiers?.[0], middle = lower + d.tiers?.[1];
    const rows = roof ? [
      [say('上檐半径','Upper radius'),d.radii[2],2],
      [say('中檐半径','Middle radius'),d.radii[1],1],
      [say('下檐半径','Lower radius'),d.radii[0],0]
    ] : [
      ...(mound ? [] : [[say('宝顶','Finial'), d.tip, 4],[say('殿坪基准','Floor datum'),d.floor,3]]),
      [say('上层坛面','Upper terrace'),middle+d.tiers[2],2],
      [say('中层坛面','Middle terrace'),middle,1],
      [say('下层坛面','Lower terrace'),lower,0],
      [say('地面零点','Ground'),0,-1]
    ];
    const title=say('模型剖面示意','Model section');
    const control=say('点选标高，查看位置','Choose a level');
    root.innerHTML=`<div class="drawing"><div class="sheet"><svg viewBox="0 0 760 384" role="img"></svg></div>
      <div class="levels"><strong>${roof?say('选取瓦当半径','Choose a radius'):control}</strong></div></div>`;
    const svg=root.querySelector('svg'), sheet=svg.parentElement, levels=root.querySelector('.levels');
    // Small screens can inspect the fine detail without widening the whole page.
    const zoom=document.createElement('button');
    zoom.setAttribute('class','zoom');
    zoom.setAttribute('aria-pressed','false');
    zoom.textContent=say('放大图解','Enlarge');
    zoom.onclick=()=>{
      const large=sheet.classList.toggle('large');
      zoom.setAttribute('aria-pressed',String(large));
      zoom.textContent=large?say('适合屏幕','Fit to screen'):say('放大图解','Enlarge');
      sheet.scrollLeft=large?(sheet.scrollWidth-sheet.clientWidth)/2:0;
      if (large) sheet.tabIndex=0;
      else sheet.removeAttribute('tabindex');
    };
    sheet.after(zoom);
    const desc = document.createElement('span');
    caption.replaceChildren(desc);
    function activate(index) {
      const [name,value,level]=rows[index],text=value.toFixed(2)+' m';
      levels.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
      let art=grid;
      if (mound) {
        const base=340, scale=10.2;
        art+=plan(profile.mound,3.64,level)+platforms(profile.mound,d.tiers,base,scale,level)+
          label(30,51,say('平面 / 三成','PLAN / THREE TIERS'),'tiny')+
          label(30,88,d.tiers.map(n=>n.toFixed(2)).join(' + '),'dimension')+
          label(30,119,'= '+(lower+d.tiers[1]+d.tiers[2]).toFixed(2)+' m','dimension')+
          label(30,250,say('剖面 / 模型','SECTION / MODEL'),'tiny')+
          pointer(500,base-value*scale,230,text);
      } else if (roof) {
        const base=387, scale=9.5, r=profile.roofs[level];
        const x=380+value*scale, y=base-(dims.floor+r[2])*scale;
        art+=hall(profile.roofs,dims,base,scale,level)+
          path(`M380 ${y}H${x}`,'none','#fff',5)+path(`M380 ${y}H${x}`,'none',red,2)+
          dot(380,y,3,red)+pointer(x,y,y-28,'R '+text)+
          label(30,52,say('殿心至最外瓦当','AXIS TO OUTER TILE END'),'tiny');
      } else {
        const base=347, scale=7.57;
        art+=platforms(profile.altar,d.tiers,base,scale,level)+hall(profile.roofs,d,base,scale)+
          stairDetail(d,en)+label(35,52,say('南向  /  立面与剖面','SOUTH  /  ELEVATION + SECTION'),'tiny');
        const x=level===4?380:level===3?467:level===-1?590:568;
        art+=pointer(x,base-value*scale,[283,263,238,215,185,51][level+1],text);
      }
      svg.innerHTML=art;
      svg.setAttribute('aria-label',title+' · '+name+' '+text);
      desc.textContent=name+' '+text+'  ·  '+(mound?
        say('模型按三层合计取高。引文另记 5.71 米。平面与剖面比例不同，栏板和台阶仅示意。','The model sums the tiers. The quotation gives 5.71 m. Plan and section use different scales. Stair and railing details are schematic.') :
        roof?say('从殿心量至瓦当，不等于从柱心起算的出檐。','Measured from the building axis. Overhang starts at the supporting column.') :
        say('模型柱础底在 5.72 米，最上一级踏面在 5.722 米。构造仅作示意，踏跺局部已放大。','Model column bases start at 5.72 m. The top tread reaches 5.722 m. Construction is schematic. Step detail enlarged.'));
    }
    rows.forEach(([name,value],index)=>{
      const b=document.createElement('button');
      b.innerHTML=`<span>${name}</span><b>${value.toFixed(2)} m</b>`;
      b.onclick=()=>activate(index);
      levels.append(b);
    });
    desc.setAttribute('role','status');
    activate(roof?2:mound?0:2);
  };
})();
