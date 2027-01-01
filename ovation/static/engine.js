// Layout engine: arranges 3 to 10 items in two designs and six sizes
(()=>{
const SIZES={portrait:{w:1080,h:1350,t:72,b:72,s:64,h1:76,g:40},tall:{w:1080,h:1440,t:76,b:76,s:64,h1:80,g:44},square:{w:1080,h:1080,t:48,b:44,s:56,h1:60,g:28},
 story:{w:1080,h:1920,t:260,b:420,s:64,h1:84,g:36},pin:{w:1000,h:1500,t:80,b:80,s:60,h1:76,g:44},wide:{w:1920,h:1080,t:64,b:64,s:72,h1:72,g:32}};
const MINF=22;
const el=(tag,cls,parent,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null){e.textContent=txt;e.dir='auto'}parent&&parent.append(e);return e};
const place=(e,x,y,w,h)=>{Object.assign(e.style,{position:'absolute',left:x+'px',top:y+'px'});if(w!=null)e.style.width=w+'px';if(h!=null)e.style.height=h+'px';return e};
const H=e=>e.getBoundingClientRect().height;
// Shrink text until it fits its width and line count; only then shorten it with an ellipsis
function fit(e,max,min,lines,lh=1.12){e.style.cssText+=';overflow-wrap:normal;display:block';e.style.lineHeight=lh;const ok=()=>e.scrollWidth<=e.clientWidth+1&&H(e)<=parseFloat(e.style.fontSize)*lh*lines+2;
 let s=max;for(;s>=min;s-=Math.max(1,Math.round(s*.04))){e.style.fontSize=s+'px';if(ok())return s}
 e.style.fontSize=min+'px';e.style.overflowWrap='anywhere';if(!ok()||H(e)>min*lh*lines+2){const t=e.lastChild,all=t.data;let a=0,b=all.length;while(a<b){const m=(a+b+1)>>1;t.data=all.slice(0,m).trimEnd()+'…';ok()?a=m:b=m-1}t.data=all.slice(0,a).replace(/[\uD800-\uDBFF]$/,'').trimEnd()+'…';e.dataset.cut=1}return min}
let NUM=true;const rk=e=>{NUM||e.remove();return e};
const hash=s=>[...s].reduce((a,c)=>(a*31+c.codePointAt(0))>>>0,7);
const hueOf=d=>hash(d.title)%24*15;
function cover(d,w,h,parent,x,y){const c=el('div','cover',parent);place(c,x,y,w,h);if(d.img){const i=el('img','',c);i.alt='';i.draggable=false;i.src=d.img;return c}
 // No artwork: a typeset cover in a colour derived from the title
 const u=hueOf(d),p=w*.09;c.classList.add('made');c.style.background=`oklch(.42 .075 ${u})`;c.style.color=`oklch(.95 .025 ${u})`;
 const rule=el('div','',c);place(rule,p,p,w*.16,Math.max(1,w*.012));rule.style.background=`oklch(.8 .1 ${(u+150)%360})`;
 const t=el('div','pt',c,d.title);place(t,p,p+w*.07,w-2*p);fit(t,Math.max(9,w*.17),Math.max(8,w*.075),6,1.1);
 if(d.creator){const a=el('div','pa',c,d.creator);place(a,p,0,w-2*p);fit(a,Math.max(8,w*.065),Math.max(7,w*.05),2,1.25);a.style.top='auto';a.style.bottom=p+'px'}return c}
const pc={};
// The ground takes the cover's own hue. When that would hide the cover's edge, it moves to the neighbouring hue on the
// blue side, deeper or lighter, so it still belongs to the cover. edge holds the colours round the rim, as [L, a, b].
const lab=(l,c,h)=>[l,c*Math.cos(h*Math.PI/180),c*Math.sin(h*Math.PI/180)];
function groundFor(h,c,edge){const near=(h+(Math.sin((265-h)*Math.PI/180)<0?-45:45)+360)%360;
 const tries=[[.27,c,h],[.22,c*1.2,near],[.36,c*1.2,near],[.15,c*.8,near],[.4,c*1.2,near]].map(g=>{const q=lab(...g),far=edge.map(e=>Math.hypot(...e.map((v,i)=>v-q[i])));
  return{g,lost:far.filter(x=>x<.16).length/far.length,mean:far.reduce((s,x)=>s+x,0)/far.length}});
 return(tries.find(x=>x.lost<.3)||tries.sort((a,b)=>b.mean-a.mean)[0]).g} // nothing clears a mid-dark cover fully: take the furthest
async function palette(d){const key=d.img||'title:'+d.title;if(pc[key])return pc[key];
 const mk=(h1,h2,edge,c=.045)=>{const g=groundFor(h1,c,edge);return pc[key]={deep:`oklch(.5 ${c?.12:0} ${h2})`,bg:`oklch(${g[0]} ${+g[1].toFixed(3)} ${g[2]})`,text:`oklch(.94 ${c*.55} ${h2})`,muted:`oklch(.79 ${c*.65} ${h1})`,accent:`oklch(.79 ${c?.11:0} ${h2})`,line:`oklch(.94 .02 ${h2} / .18)`}};
 if(!d.img)return mk(hueOf(d),(hueOf(d)+150)%360,[lab(.42,.075,hueOf(d))]);
 const im=new Image();im.src=d.img;await im.decode();
 const c=document.createElement('canvas');c.width=60;c.height=90;const g=c.getContext('2d');g.drawImage(im,0,0,60,90);const p=g.getImageData(0,0,60,90).data,lin=v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4,area=Array(24).fill(0),viv=Array(24).fill(0),edge=[];
 for(let i=0;i<p.length;i+=4){const[R,G,B]=[lin(p[i]),lin(p[i+1]),lin(p[i+2])],l=Math.cbrt(.4122*R+.5363*G+.0514*B),m=Math.cbrt(.2119*R+.6807*G+.1074*B),s=Math.cbrt(.0883*R+.2817*G+.63*B),a=1.978*l-2.4286*m+.4506*s,b=.0259*l+.7828*m-.8087*s,x=i/4%60,y=i/240|0,C=Math.hypot(a,b),k=Math.floor(((Math.atan2(b,a)*180/Math.PI+360)%360)/15)%24;if(x<2||x>57||y<2||y>87)edge.push([.2105*l+.7936*m-.0041*s,a,b]);if(C>.02){area[k]+=Math.min(C,.1);viv[k]+=C>.09?C*C:0}}
 if(Math.max(...area)<5)return mk(80,80,edge,0); // a cover with no colour gives a neutral page
 const top=a=>a.indexOf(Math.max(...a)),h1=top(area)*15+7.5,far=viv.map((v,k)=>{const q=Math.abs(k*15+7.5-h1);return Math.min(q,360-q)>=45?v:0});return mk(h1,Math.max(...far)>.25?top(far)*15+7.5:h1,edge)}
const T=(cls,p,t,x,y,w)=>{const e=el('div',cls,p,t);e.dataset.t='';return place(e,x,y,w)};

/* ---------- Headliner ---------- */
function caption(p,d,x,y,w,fs,lines,numW=NUM?32:0){const a=rk(T('acc',p,d.rank,x,y));a.style.fontSize=fs+'px';a.style.lineHeight=1.17;const b=T('med',p,d.title,x+numW,y,w-numW);fit(b,fs,MINF,lines,1.17);let h=H(b);
 if(d.creator){const c=T('mut',p,d.creator,x+numW,y+h,w-numW);fit(c,MINF,MINF,1,1.27);h+=H(c)}return h}
function intro(p,d,x,y,w,h,max){ // large introduction for number 1: numeral at the top, words at the bottom
 const box=el('div','',p);place(box,x,y,w,h);const t=T('ser',box,d.title,0,0,w);let s=fit(t,max,34,3,1.06),k=[t];
 if(d.creator){const c=T('mut',box,d.creator,0,0,w);fit(c,28,MINF,2,1.3);k.push(c)}
 if(d.note){const n=T('',box,d.note,0,0,w);fit(n,28,MINF,4,1.3);n.style.textWrap='balance';k.push(n)}
 const gap=[0,14,20],tot=()=>k.reduce((q,e,i)=>q+H(e)+gap[i],0);
 while(k.length>2&&tot()>h-20)k.pop().remove();while(tot()>h-20&&s>34){s=fit(t,s-3,34,3,1.06)}
 const left=h-tot();let n=Math.min(232,(left-28)/.72);if(!NUM){}else if(n>=90){const a=T('acc ser num',box,1,-n*.07,0);a.style.fontSize=n+'px';a.style.lineHeight=.72}
 else{const a=document.createElement('span');a.className='acc';a.textContent='1';a.style.marginInlineEnd='.4em';t.prepend(a);fit(t,s,30,3,1.06)}
 let q=(h-tot())/(NUM?1:2);k.forEach((e,i)=>{q+=gap[i];e.style.top=q+'px';q+=H(e)})}
function headliner(pg,L,S,head){const N=L.length,[one,...rest]=L,W=S.w-2*S.s;
 const shadow=c=>c.classList.add('lift');
 if(S.w>S.h){ // landscape: number 1 at full height, everything else in a grid
  const A=S.h-S.t-S.b,hw=Math.min(A*one.r,S.w*.4),hh=hw/one.r;shadow(cover(one,hw,hh,pg,S.s,S.t+(A-hh)/2));const x=S.s+hw+72,w=S.w-S.s-x;
  const h1=T('ser h1',pg,head,x,S.t,w-130);fit(h1,S.h1,36,2,1.05);const wm=T('mut ser',pg,'Ovation',0,0);wm.style.cssText+=`;left:auto;right:${S.s}px;top:${S.t+S.h1*.32}px;font-size:24px`;
  const y0=S.t+H(h1)+S.g+8,rem=S.h-S.b-y0,k=rest.length,cap=104;let best=null;
  if(N>5){const g=12,sr=rest.reduce((q,d)=>q+d.r,0),hs=Math.min((w-g*(k-1))/sr,290),sg=(w-hs*sr)/(k-1),R=rem-hs-36-40,rows=Math.ceil(N/2),cw=(w-40)/2;let ol;
   for(const[fs,ln,cr]of[[34,2,1],[30,2,1],[28,2,1],[26,2,1],[24,2,1],[26,1,1],[24,1,1],[22,1,1],[22,1,0]]){ol&&ol.remove();ol=el('div','',pg);place(ol,x,y0,w,R);const rh=[],cells=L.map((d,i)=>{const c=Math.floor(i/rows),j=i%rows,e=el('div','',ol);place(e,c*(cw+40),0,cw);const nw=NUM?fs*1.9:0,a=rk(T('acc',e,d.rank,0,0));a.style.fontSize=fs+'px';a.style.lineHeight=1.17;const t=T('med',e,d.title,nw,0,cw-nw);fit(t,fs,fs,ln,1.17);let h=H(t);if(cr&&d.creator){const c2=T('mut',e,d.creator,nw,h,cw-nw);fit(c2,Math.max(MINF,fs-6),MINF,1,1.27);h+=H(c2)}rh[j]=Math.max(rh[j]||0,h);return{e,j,cut:!!t.dataset.cut}});
    const tot=rh.reduce((a,b)=>a+b,0),free=Math.min(52,(R-tot)/(rows-1)),cut=cells.some(c=>c.cut);if(free>=12&&(!cut||fs<=24)||fs==22&&!cr){const off=(R-tot-free*(rows-1))/2,ys=[];let y=off;rh.forEach((h,j)=>{ys[j]=y;y+=h+free});cells.forEach(c=>{c.e.style.top=ys[c.j]+'px';c.e.style.height=rh[c.j]+'px'});break}}
   let cx=x;rest.forEach(d=>{cover(d,hs*d.r,hs,pg,cx,y0+R+40);const n=rk(T('mut',pg,d.rank,cx,y0+R+40+hs+8));n.style.fontSize='22px';n.style.lineHeight=1.27;cx+=hs*d.r+sg});return}
  for(let r=1;r<=2;r++){const c=Math.ceil(k/r),cw=(w-24*(c-1))/c,ih=r==1?Math.max(210,rem*.34):200,hs=Math.min((rem-ih-40-(r-1)*28)/r-cap,cw/.72,430);if(!best||hs>best.hs*1.08)best={r,c,cw,hs}}
  const gh=best.r*(best.hs+cap)+(best.r-1)*28,gy=S.h-S.b-gh;intro(pg,one,x,y0,w,gy-40-y0,68);
  rest.forEach((d,i)=>{const cx=x+(i%best.c)*(best.cw+24),cy=gy+Math.floor(i/best.c)*(best.hs+cap+28),ch=Math.min(best.hs,best.cw/d.r);cover(d,ch*d.r,ch,pg,cx,cy+best.hs-ch);caption(pg,d,cx,cy+best.hs+14,best.cw,24,2)});return}
 const h1=T('ser h1',pg,head,S.s,S.t,W-130);fit(h1,S.h1,40,2,1.05);const wm=T('mut ser',pg,'Ovation',0,0);wm.style.cssText+=`;left:auto;right:${S.s}px;top:${S.t+Math.min(S.h1*.32,24)}px;font-size:24px`;
 const y0=S.t+H(h1)+S.g,A=S.h-S.b-y0,gap=S.w==S.h?32:44;
 if(N<=5){const k=rest.length,cw=(W-24*(k-1))/k,side=k==2,cap=side?0:100;let hs=side?A*.32:Math.min(A*.28,cw/.72),hh=A-gap-hs-cap,ss=Math.min(A-gap-hs-cap-Math.min(200,(A-gap-hs-cap)*.34)-24,W/one.r),stack=one.r>1&&ss>Math.min(hh,W*.56/one.r)*1.1;
  if(stack){const ih=Math.min(200,hh*.34),ch=Math.min(hh-ih-24,W/one.r);shadow(cover(one,ch*one.r,ch,pg,S.s,y0));intro(pg,one,S.s,y0+ch+24,W,hh-ch-24,60)}
  else{const hw=Math.min(hh*one.r,W*.56);const ch=hw/one.r;if(hh-ch>40&&side){hs+=Math.min(hh-ch,A*.08);hh=A-gap-hs}shadow(cover(one,hw,ch,pg,S.s,y0+(hh-ch)/2));intro(pg,one,S.s+hw+40,y0,W-hw-40,hh,68)}
  const gy=y0+hh+gap;rest.forEach((d,i)=>{const cx=S.s+i*(cw+24);if(side){const w=Math.min(hs*d.r,cw*.54),h=w/d.r;cover(d,w,h,pg,cx,gy+hs-h);const tx=cx+w+24,tw=cw-w-24,b=el('div','',pg);place(b,tx,gy,tw,hs);
    const t=T('med',b,d.title,0,0,tw);fit(t,28,MINF,4,1.15);let q=hs;if(d.creator){const c=T('mut',b,d.creator,0,0,tw);fit(c,MINF,MINF,2,1.27);q-=H(c);c.style.top=q+'px'}q-=H(t);t.style.top=q+'px';const a=rk(T('acc ser num',b,d.rank,0,q-58));a.style.fontSize='56px';a.style.lineHeight=1}
   else{const h=Math.min(hs,cw/d.r);cover(d,h*d.r,h,pg,cx,gy+hs-h);caption(pg,d,cx,gy+hs+14,cw,24,2)}});return}
 // six or more: list beside number 1, the rest in one strip
 const k=rest.length,g=N>8?8:12,sr=rest.reduce((s,d)=>s+d.r,0),full=(W-g*(k-1))/sr,hs=Math.min(full,A*.26),sg=(W-hs*sr)/(k-1),R=A-gap-hs-36,hw=Math.min(R*one.r,W*.6,W-380),hh=hw/one.r,sp=R-hh;
 const showNote=sp>90&&one.note;shadow(cover(one,hw,hh,pg,S.s,y0+(showNote||sp<90?0:sp/2)));if(showNote){const n=T('ser',pg,one.note,S.s,y0+hh+24,hw);fit(n,Math.min(48,sp*.3),MINF,Math.max(2,Math.floor((sp-30)/34)),1.2);while(H(n)>sp-24&&parseFloat(n.style.fontSize)>MINF)fit(n,parseFloat(n.style.fontSize)-2,MINF,Math.max(2,Math.floor((sp-30)/34)),1.2)}
 const x=S.s+hw+40,w=W-hw-40;let ol;
 for(const[fs,ln,cr]of[[28,2,1],[26,2,1],[24,2,1],[26,1,1],[24,1,1],[22,1,1],[24,1,0],[22,1,0]]){ol&&ol.remove();ol=el('div','',pg);place(ol,x,y0,w,R);const rows=L.map((d,i)=>{const r=el('div','',ol);place(r,0,0,w);const ix=NUM?48:0,a=rk(T(i?'acc':'acc ser num',r,d.rank,i?0:-4,0));a.style.fontSize=(i?fs:68)+'px';a.style.lineHeight=i?1.17:.8;
   const t=T('med',r,d.title,ix,0,w-ix);fit(t,fs,MINF,ln,1.17);let h=H(t);if(cr&&d.creator){const c=T('mut',r,d.creator,ix,h,w-ix);fit(c,MINF,MINF,1,1.27);h+=H(c)}return{r,h:i?h:Math.max(h,54)}});
  const tot=rows.reduce((s,q)=>s+q.h,0),free=(R-tot-20)/(N-1);if(free>=9||fs==22&&!cr){let y=0;rows.forEach((q,i)=>{q.r.style.top=y+'px';q.r.style.height=q.h+'px';y+=q.h+free;if(!i){const l=el('div','',ol);place(l,0,y-free/2+10,w,1);l.style.background='var(--line)';y+=20}});break}}
 let cx=S.s;rest.forEach(d=>{const c=cover(d,hs*d.r,hs,pg,cx,y0+R+gap);const n=rk(T('mut',pg,d.rank,cx,y0+R+gap+hs+8));n.style.fontSize='22px';n.style.lineHeight=1.27;cx+=hs*d.r+sg})}

/* ---------- Full House ---------- */
const splitMemo={};const splits=(k,max,rows)=>{const id=k+'_'+max+'_'+rows;return splitMemo[id]??=k?rows?Array.from({length:Math.min(k,max)},(_,i)=>i+1).flatMap(f=>splits(k-f,max,rows-1).map(s=>[f,...s])):[]:[[]]};
function textPanel(pg,L,x,y,w,h,head,dry){ // try several arrangements, keep the one with the largest complete text
 const N=L.length;let best=null;const modes=[];for(const cols of N>5?[2,1]:[1])for(const cr of['right','below','none'])for(const m of['side','stack'])modes.push([m,cols,cr]);
 const build=(m,cols,cr,fs,clamp)=>{const b=el('div','panel',pg);place(b,x,y,w,h);const tw=m=='side'?w*.3:w,lx=m=='side'?w*.3+36:0,lw=w-lx;if(lw<250||(cr=='right'&&(cols>1||lw<540))){b.remove();return null}
  const t=T('h1',b,head,0,0,tw);t.style.textWrap='balance';const mx=m=='side'?Math.min(72,h*.27):Math.min(96,h*.2);let hs=fit(t,mx,30,2,1.04);if(t.dataset.cut){t.textContent=head;delete t.dataset.cut;hs=fit(t,Math.max(22,Math.min(40,(h-44)/5.6)),22,5,1.08)}const wm=T('mut',b,'Ovation',0,0);wm.style.fontSize='22px';wm.style.lineHeight=1.27;const th=H(t)+12+28;
  const rows=Math.ceil(N/cols),cw=(lw-28*(cols-1))/cols,lh=1.2,rh=[];let over=false;const nw=NUM?fs*1.7:0;
  let wraps=0;const cells=L.map((d,i)=>{if(over)return;const c=Math.floor(i/rows),r=i%rows,e=el('div','',b);place(e,lx+c*(cw+28),0,cw);const n=rk(T('mut',e,d.rank,0,0));n.style.fontSize=fs+'px';n.style.lineHeight=lh;const aw=cr=='right'&&d.creator?cw*.36:0,q=T('',e,d.title,nw,0,cw-nw-aw-(aw?16:0));q.style.fontSize=fs+'px';
   if(clamp)fit(q,fs,fs,1,lh);else{q.style.lineHeight=lh;if(q.scrollWidth>q.clientWidth+1||H(q)>fs*lh*2+2)over=true}let hh=H(q);if(hh>fs*lh*1.5)wraps++;
   if(d.creator&&cr!='none'){const a=T('mut',e,d.creator,cr=='right'?cw-aw:nw,cr=='right'?0:hh,cr=='right'?aw:cw-nw);if(cr=='right')a.style.textAlign='right';fit(a,MINF,MINF,1,cr=='right'?fs*lh/MINF:1.27);if(a.dataset.cut&&!clamp)over=true;if(cr=='below')hh+=H(a)}rh[r]=Math.max(rh[r]||0,hh);return{e,r}});
  const minG=cr=='below'?10:5,lt=rh.reduce((a,c)=>a+c,0),need=(m=='side'?Math.max(th,lt+minG*(rows-1)):th+24+lt+minG*(rows-1));
  if(over||need>h){b.remove();return null}
  const g=Math.min(cr=='below'?fs*.9:fs*.6,((m=='side'?h:h-th-24)-lt)/Math.max(1,rows-1)),bl=lt+g*(rows-1),sg=m=='stack'?Math.min(44,h-th-bl):0,tot=m=='side'?Math.max(th,bl):th+sg+bl,y0=(h-tot)/2;
  let ty=m=='side'?(h-th)/2:y0;t.style.top=ty+'px';wm.style.top=ty+H(t)+12+'px';const ys=[];let yy=m=='side'?(h-bl)/2:y0+th+sg;rh.forEach((v,i)=>{ys[i]=yy;yy+=v+g});cells.forEach(c=>{c.e.style.top=ys[c.r]+'px';c.e.style.height=rh[c.r]+'px'});
  return{b,score:fs+(cr!='none'?7:0)+hs*.12-14*wraps/N+Math.min(0,tot/h-.6)*10}};
 for(const clamp of dry?[false]:[false,true]){for(const md of modes){let r=build(...md,MINF,clamp);if(!r)continue; // the smallest size doesn't fit, so no other will
   if(!clamp){let a=MINF,b=44;while(a<b){const m=a+Math.ceil((b-a)/4)*2,q=build(...md,m,false);if(q){r.b.remove();r=q;a=m}else b=m-2}}
   if(!best||r.score>best.score){best&&best.b.remove();best=r}else r.b.remove()}if(best)break}
 return best}
function fullHouse(pg,L,S,head){const N=L.length,[one,...rest]=L,G=6,sum=x=>x.reduce((s,d)=>s+d.r,0),wide=S.w>S.h,y0=S.t>200?S.t:0,bot=S.b>200?S.h-S.b:S.h;
 const need=N<=5?N*40+84:Math.ceil(N/2)*32+76;const all=[];
 const solve=(SR,BR,W)=>{const k=SR.reduce((s,r)=>s+1/sum(r),0),c=SR.reduce((s,r)=>s-G*(r.length-1)/sum(r),0)+G*(SR.length-1),w=(W-G-one.r*c)/(1+one.r*k),H1=w*k+c,bx=[[one,0,0,H1]];let y=0;
  const row=(r,x,ww)=>{const h=(ww-G*(r.length-1))/sum(r);for(const d of r){bx.push([d,x,y,h]);x+=h*d.r+G}y+=h+G};for(const r of SR)row(r,W-w,w);y=H1+G;for(const r of BR)row(r,0,W);return{bx,h:y-G,w}};
 const consider=(bx,text,extra=0)=>{const ar=bx.map(([d,,,h])=>h*h*d.r),tot=ar.reduce((a,b)=>a+b,0),area=S.w*(bot-y0);let c=2.2*(1-tot/area)+extra;for(let j=2;j<ar.length;j++){const q=ar[j]/ar[j-1];if(q>1.3)c+=(q-1.3)*.25}
  const mx=Math.max(...ar.slice(1));c+=Math.max(0,1.5-ar[0]/mx)*12+Math.min(.5,Math.max(0,ar[0]/mx-4.5)*.06);for(const[d,,,h]of bx){const m=Math.min(h,h*d.r);c+=Math.max(0,150-m)/90}if(ar[0]>=1.25*mx)all.push({c,bx,text})};
 const cut=(a,src)=>{let i=0;return a.map(n=>src.slice(i,i+=n))},k=rest.length;
 for(let side=1;side<=k;side++)for(const sr of splits(side,4,5)){const SR=cut(sr,rest.slice(0,side));for(const br of splits(k-side,6,2)){if(br.some(n=>n<2))continue;const BR=cut(br,rest.slice(side));
   if(!wide){const r=solve(SR,BR,S.w);const mxH=bot-y0-need;if(r.w>90&&r.h>mxH){ // too tall at full width: inset it on the ground with an even margin
     const top=y0?0:1;let a=S.w*.6,b=S.w-32;for(let i=0;i<24;i++){const m=(a+b)/2;solve(SR,BR,m).h+top*(S.w-m)/2<mxH?a=m:b=m}const q=solve(SR,BR,a),o=(S.w-a)/2;if(a>S.w*.72&&o>=15&&q.w>90)consider(q.bx.map(([d,x,y,h])=>[d,x+o,y+y0+top*o,h]),[Math.max(o,S.s/2),y0+top*o+q.h,S.w-2*Math.max(o,S.s/2),bot-y0-top*o-q.h],.12+Math.max(0,o-24)/50)}
    if(r.w>90&&r.h<=mxH)consider(r.bx.map(([d,x,y,h])=>[d,x,y+y0,h]),[S.s/2,y0+r.h,S.w-S.s,bot-y0-r.h])}
   else{let a=200,b=S.w*3;for(let i=0;i<26;i++){const m=(a+b)/2;solve(SR,BR,m).h<S.h?a=m:b=m}const r=solve(SR,BR,a);if(r.w>90&&a<=S.w-470)consider(r.bx,[a+48,40,S.w-a-96,S.h-80])}}
  // square: number 1 at full height, text above the other covers
  if(S.w==S.h&&side==k){const hw=S.h*one.r,w=S.w-hw-G;if(w>=330){let y=0;const bx=[[one,0,0,S.h]],hs=SR.map(r=>(w-G*(r.length-1))/sum(r)),tot=hs.reduce((p,q)=>p+q+G,-G),top=S.h-tot;if(top>=Math.max(300,N*34+150)){y=top;SR.forEach((r,i)=>{let x=hw+G;for(const d of r){bx.push([d,x,y,hs[i]]);x+=hs[i]*d.r+G}y+=hs[i]+G});consider(bx,[hw+32,28,w-58,top-56])}}}
 }
 // very wide number 1: reduce it and centre it on the ground
 {const avail=wide?S.h:bot-y0-need,H1=Math.min(avail*.58,(S.w*(wide?.58:1))/one.r),bw=wide?S.w*.6:S.w,h2=Math.min((bw-G*(k-1))/sum(rest),avail-H1-G),oy=wide?(S.h-H1-G-h2)/2:y0,bx=[[one,(bw-H1*one.r)/2,oy,H1]];let x=(bw-h2*sum(rest)-G*(k-1))/2;for(const d of rest){bx.push([d,x,oy+H1+G,h2]);x+=h2*d.r+G}
  consider(bx,wide?[bw+48,40,S.w-bw-96,S.h-80]:[S.s/2,y0+H1+G+h2,S.w-S.s,bot-y0-H1-G-h2],1.2);if(all.length)all[all.length-1].fb=1}
 all.sort((a,b)=>a.c-b.c);let done=null;
 for(const strict of[true,false]){for(const o of all.slice(0,60)){const[x,y,w,h]=o.text,p=wide||y<40?0:28;if(textPanel(pg,L,x,y+p,w,h-2*p,head,strict)){done=o;break}}if(done)break}
 if(!done){pg.dataset.notext=1;done=all[0];if(!done)return}
 done.bx.forEach(([d,x,y,h])=>cover(d,h*d.r,h,pg,x,y));pg.dataset.fallback=done.fb?1:''}

async function render(o,root=document.body){const S=SIZES[o.size||'portrait'],N=Math.min(10,o.list.length);NUM=o.num!==false;const L=o.list.slice(0,N).map((d,i)=>({...d,rank:i+1}));
 const head=o.head;
 root.querySelectorAll('.page').forEach(e=>e.remove());const pg=el('div','page '+o.d,root);pg.style.width=S.w+'px';pg.style.height=S.h+'px';
 const g=o.ground,own=await palette(L[0]),pal=g=='cover'?own:g=='dark'?{bg:'#101112',text:'#ededeb',muted:'#a0a19e',line:'#fff2',accent:own.accent}:{bg:'#f6f6f4',text:'#191a1a',muted:'#686a68',line:'#0002',accent:own.deep};pg.classList.toggle('on-light',g=='light');for(const k in pal)pg.style.setProperty('--'+k,pal[k]);
 (o.d=='headliner'?headliner:fullHouse)(pg,L,S,head);return audit(pg,S,N)}
function audit(pg,S,N){const e=[],o=pg.getBoundingClientRect(),rel=r=>({left:r.left-o.left,right:r.right-o.left,top:r.top-o.top,bottom:r.bottom-o.top}),cs=[...pg.querySelectorAll('.cover')].map(c=>rel(c.getBoundingClientRect())),ts=[...pg.querySelectorAll('[data-t]')];
 const hit=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1;
 const rs=ts.map(t=>{const b=rel(t.getBoundingClientRect()),r=document.createRange();r.selectNodeContents(t);const q=rel(r.getBoundingClientRect()),i=parseFloat(getComputedStyle(t).fontSize)*.18;return t.dataset.cut?b:{left:q.left,right:q.right,top:Math.max(q.top+i,b.top),bottom:Math.min(q.bottom-i,b.bottom+2)}});
 const safeT=S.t>200?S.t-4:0,safeB=S.b>200?S.h-S.b+4:S.h;
 cs.forEach((c,i)=>{if(c.left<-1||c.right>S.w+1||c.top<safeT-1||c.bottom>safeB+1)e.push('cover outside '+(i+1));if(Math.min(c.right-c.left,c.bottom-c.top)<45)e.push('cover tiny '+(i+1));cs.slice(i+1).forEach((d,j)=>hit(c,d)&&e.push(`covers overlap ${i+1}/${i+j+2}`))});
 rs.forEach((t,i)=>{const n=ts[i].textContent.slice(0,18);if(t.left<20||t.right>S.w-20||t.top<safeT||t.bottom>(S.b>200?safeB:S.h-16))e.push('text outside: '+n);if(cs.some(c=>hit(c,t)))e.push('text on cover: '+n);if(parseFloat(getComputedStyle(ts[i]).fontSize)<MINF)e.push('text small: '+n);rs.slice(i+1).forEach((u,j)=>hit(t,u)&&e.push(`text overlap: ${n} / ${ts[i+j+1].textContent.slice(0,18)}`))});
 const ar=cs.map(c=>(c.right-c.left)*(c.bottom-c.top));if(ar[0]<1.2*Math.max(...ar.slice(1)))e.push('number 1 not largest');if(cs.length!=N)e.push('cover count');if(pg.dataset.notext)e.push('no text');
 return{err:e,cut:ts.filter(t=>t.dataset.cut).length,fallback:!!+pg.dataset.fallback}}
window.render=render;window.coverArt=(d,w,h,p)=>cover(d,w,h,p,0,0)})();
