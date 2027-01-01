// Draws a finished page onto a canvas at full size, word by word where the browser placed it
window.rasterise=async pg=>{
 await Promise.all([...pg.querySelectorAll('img')].map(i=>i.decode()));
 const o=pg.getBoundingClientRect(),c=document.createElement('canvas');c.width=Math.round(o.width);c.height=Math.round(o.height);
 const g=c.getContext('2d'),letters=new Intl.Segmenter(undefined,{granularity:'grapheme'}),clear=v=>v=='transparent'||/^rgba\(.*, 0\)$/.test(v);
 g.imageSmoothingQuality='high';g.textBaseline='alphabetic';
 function text(node,cs){
  g.font=`${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;g.fillStyle=cs.color;g.direction=cs.direction;g.textAlign='left';
  const m=g.measureText('x'),up=m.fontBoundingBoxAscent,down=m.fontBoundingBoxDescent,r=document.createRange();
  const box=(a,b)=>{r.setStart(node,a);r.setEnd(node,b);return[...r.getClientRects()].filter(q=>q.width>0)};
  const draw=(s,q)=>g.fillText(s,Math.min(...q.map(x=>x.left))-o.left,q[0].top-o.top+(q[0].height-up-down)/2+up);
  for(const w of node.data.matchAll(/\S+/g)){const q=box(w.index,w.index+w[0].length);if(!q.length)continue;
   if(q.every(x=>Math.abs(x.top-q[0].top)<2)){draw(w[0],q);continue}
   // a long word broken over several lines
   let run='',at=null;for(const l of letters.segment(w[0])){const i=w.index+l.index,b=box(i,i+l.segment.length);if(!b.length)continue;if(at&&Math.abs(b[0].top-at[0].top)>2){draw(run,at);run='';at=null}run+=l.segment;at=at?[...at,b[0]]:[b[0]]}
   if(at)draw(run,at)}}
 function walk(e){
  const cs=getComputedStyle(e),q=e.getBoundingClientRect(),x=q.left-o.left,y=q.top-o.top,w=q.width,h=q.height;
  if(e.tagName=='IMG'){const k=Math.max(w/e.naturalWidth,h/e.naturalHeight),sw=w/k,sh=h/k;g.drawImage(e,(e.naturalWidth-sw)/2,(e.naturalHeight-sh)/2,sw,sh,x,y,w,h);return}
  if(e.classList.contains('lift')){g.save();g.shadowColor='#0005';g.shadowBlur=40;g.shadowOffsetY=20;g.fillStyle='#000';g.fillRect(x,y,w,h);g.restore()}
  if(!clear(cs.backgroundColor)){g.fillStyle=cs.backgroundColor;g.fillRect(x,y,w,h)}
  const clip=e.classList.contains('cover');if(clip){g.save();g.beginPath();g.rect(x,y,w,h);g.clip()}
  for(const n of e.childNodes)n.nodeType==3?text(n,cs):n.nodeType==1&&walk(n);
  if(clip){g.restore();if(cs.outlineStyle!='none'){g.strokeStyle='#0000001f';g.lineWidth=1;g.strokeRect(x+.5,y+.5,w-1,h-1)}}}
 walk(pg);
 return new Promise((ok,no)=>c.toBlob(b=>b?ok(b):no(new Error('The image could not be drawn')),'image/png'))};
