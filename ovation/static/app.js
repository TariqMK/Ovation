// The window: lists, item editor, search, covers, live preview and export. Every change saves itself
(()=>{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const P={side:'<rect x="2" y="3" width="12" height="10" rx="2"/><path d="M6.5 3v10"/>',undo:'<path d="M5.5 3 2.5 6l3 3M2.5 6H10a3.5 3.5 0 0 1 0 7H7"/>',redo:'<path d="m10.5 3 3 3-3 3M13.5 6H6a3.5 3.5 0 0 0 0 7h3"/>',plus:'<path d="M8 3v10M3 8h10"/>',minus:'<path d="M3 8h10"/>',find:'<circle cx="7" cy="7" r="4.5"/><path d="m10.5 10.5 3 3"/>',grip:'<path d="M3 6h10M3 10h10"/>',gear:'<path d="M2 5h6M12 5h2M2 11h2M8 11h6"/><circle cx="10" cy="5" r="2"/><circle cx="6" cy="11" r="2"/>',pen:'<path d="M3 13l.6-2.6L10.5 3.5l2 2-6.9 6.9z"/>',more:'<path d="M3.5 8h.01M8 8h.01M12.5 8h.01" stroke-width="2.5"/>',ok:'<path d="m3 8.5 3.2 3L13 4.5"/>'};
const ic=n=>`<svg class="i" viewBox="0 0 16 16" aria-hidden="true">${P[n]}</svg>`;
const SZ=[['portrait','Portrait','Instagram, Facebook',1080,1350],['tall','Tall','Instagram app',1080,1440],['square','Square','Any feed',1080,1080],['story','Story','Stories, Reels, TikTok',1080,1920],['pin','Pin','Pinterest',1000,1500],['wide','Landscape','Slides, desktop',1920,1080]];
const DS=[['headliner','Headliner'],['full-house','Full House'],['standing-room','Standing Room'],['line-up','Line-Up'],['box-seats','Box Seats'],['programme','Programme'],['grand-tier','Grand Tier'],['in-the-wings','In the Wings']];
const FN=[['original','Original'],['caslon','Caslon'],['fraunces','Fraunces'],['instrument','Instrument'],['figtree','Figtree'],['outfit','Outfit'],['grotesk','Grotesk'],['oswald','Oswald'],['courier','Courier']];
// Designs that work with covers alone. Line-Up was drawn that way, Grand Tier with its heading
const BARE={'line-up':true,'grand-tier':false},bare=(l,d=l.design)=>d in BARE&&(l.bare??BARE[d]);
const GR=[['cover','Cover'],['dark','Dark'],['light','Light']],MAC=/Mac/.test(navigator.platform),K=MAC?'⌘':'Ctrl+';
const newId=()=>[...crypto.getRandomValues(new Uint8Array(16))].map(b=>b.toString(16).padStart(2,'0')).join('');
const blank=()=>({id:newId(),name:'',items:[],design:'headliner',font:'original',bare:null,ground:'cover',size:'portrait',nums:true,top:10,created:new Date().toISOString(),fresh:true});
let lists=[],cur=0,sel=null,hist=[],fut=[],app={},seq=0,res=null,ri=0,part='',timer,asked=0;
const L=()=>lists[cur],clone=l=>({...l,items:l.items.map(d=>({...d}))}),shown=l=>l.items.slice(0,l.top),item=id=>L().items.find(d=>d.id===id);
const name=l=>l.name.trim()||'Untitled list';

/* ---- talk to the app ---- */
async function api(path,method='GET',body){let r;const raw=body instanceof Blob;
 try{r=await fetch('/api/'+path,{method,body:body===undefined?undefined:raw?body:JSON.stringify(body),headers:body===undefined?{}:{'Content-Type':raw?'application/octet-stream':'application/json'}})}catch{throw new Error('Ovation stopped responding. Close it and open it again')}
 const d=await r.json().catch(()=>({}));if(!r.ok){const e=new Error(d.error||'Something went wrong');e.code=d.error;throw e}return d}

/* ---- saving: each change goes to disk at once, newest version last ---- */
const waiting=new Map();let sending=null,failed=false;
function save(l=L()){if(l.fresh&&!l.name.trim()&&!l.items.length)return;delete l.fresh;waiting.set(l.id,JSON.stringify(l));if(!sending)sending=send().finally(()=>{sending=null})}
async function send(){while(waiting.size){const[id,body]=waiting.entries().next().value;waiting.delete(id);state('Saving');
 try{await api('lists/'+id,'PUT',JSON.parse(body));failed=false;state('Saved')}
 catch(e){if(!waiting.has(id))waiting.set(id,body);state('Not saved',true);if(!failed)toast(e.message);failed=true;await new Promise(r=>setTimeout(r,3000))}}}
const state=(t,bad)=>{const s=$('.state');s.textContent=t;s.classList.toggle('bad',!!bad)};
const settled=async()=>{while(sending)await sending};
const remember=()=>{if(!L().fresh)api('settings','PUT',{last_list:L().id}).catch(()=>{})};

/* ---- undo ---- */
const mark=()=>{hist.push([L().id,clone(L())]);fut=[];if(hist.length>100)hist.shift();undoButtons()};
const undoButtons=()=>{$('#undo').disabled=!hist.length;$('#redo').disabled=!fut.length};
function step(a,b){const h=a.pop(),i=h?lists.findIndex(l=>l.id===h[0]):-1;if(i<0)return undoButtons();cur=i;b.push([h[0],clone(L())]);lists[i]=h[1];if(!item(sel))sel=null;draw();save()}
// Something that arrives late, such as a cover, belongs in the undo history too
function patch(id,f){let hit=null;for(const l of[...lists,...hist.map(h=>h[1]),...fut.map(h=>h[1])])for(const d of l.items)if(d.id===id){Object.assign(d,f);if(lists.includes(l))hit=l}if(hit){save(hit);if(hit===L()){draw()}else drawSide()}}

/* ---- covers ---- */
const good=new Map();const check=c=>{if(!good.has(c)){const i=new Image();i.src='/covers/'+c;good.set(c,i.decode().then(()=>true,()=>false))}return good.get(c)};
const plain=(d,w,h)=>{const t=document.createElement('div'),W=240,H=W*h/w;$('#host').append(t);coverArt({title:d.title||'Untitled',creator:d.creator},W,H,t);const s=t.innerHTML;t.remove();return `<span class="ts" style="width:${w}px;height:${h}px"><span style="width:${W}px;height:${H}px;transform:scale(${w/W})">${s}</span></span>`};
const box=(d,w,h)=>{const k=Math.min(w/d.r,h);return[k*d.r,k]};
const art=(d,w,h,fit=true)=>{const[a,b]=fit?box(d,w,h):[w,h],lost=d.cover&&bad.has(d.cover);return `<span style="display:block;width:${a}px;height:${b}px;overflow:hidden;position:relative">${d.cover&&!lost?`<img src="/covers/${d.cover}" alt="" draggable="false">`:plain(d,a,b)}</span>`};
const bad=new Set();
const thumb=d=>`<span class="th">${art(d,32,48)}</span>`;
const line=d=>d.busy?'Getting the cover':d.creator||(d.type=='Film'?'No director':'No creator');

/* ---- draw ---- */
function draw(){drawSide();drawList();drawInsp();if($('#title').value!==L().name)$('#title').value=L().name;undoButtons();$('#export').disabled=shown(L()).length<3;preview()}
function drawSide(){$('.lists').innerHTML=lists.map((l,i)=>`<button data-l="${i}" aria-current="${i==cur}"><span class="chip">${l.items[0]?art(l.items[0],22,33,false):''}</span><span class="n"><b dir="auto">${esc(name(l))}</b><small>${l.items.length} ${l.items.length==1?'item':'items'}</small></span></button>`).join('')}
function drawList(){const l=L(),it=l.items,top=l.top,y=$('.rows').scrollTop;
 const row=(d,i)=>`${i==top?`<li class="rest">Saved here, not on the image</li>`:''}<li class="row ${d.id===sel?'on':''} ${i>=top?'below':''}" data-id="${esc(d.id)}"><div class="r">${l.nums?`<span class="rk">${i+1}</span>`:''}${thumb(d)}<span class="n"><b dir="auto">${esc(d.title||'Untitled')}</b><small dir="auto">${esc(line(d))}</small></span><span class="act"><button class="icon" data-a="edit" aria-label="Edit ${esc(d.title)}" title="Edit" aria-expanded="${d.id===sel}">${ic('pen')}</button><button class="icon grip" data-a="grip" aria-label="Move ${esc(d.title)}, position ${i+1}. Use the up and down arrow keys" title="Drag, or use the arrow keys">${ic('grip')}</button></span></div>${d.id===sel?editor(d,i):''}</li>`;
 $('.rows').innerHTML=it.map(row).join('')+Array.from({length:Math.max(0,3-it.length)},(_,k)=>`<li class="row seat"><div class="r"><span class="rk">${it.length+k+1}</span><span class="th"></span><span>${k==0&&!it.length?'Your favourite goes here':'Empty'}</span></div></li>`).join('');$('.rows').scrollTop=y}
const editor=(d,i)=>`<div class="ed"><label>Title on the image<input data-f="title" maxlength="400" value="${esc(d.title)}"></label><label>${d.type=='Film'?'Director':d.type=='Book'?'Author':'Creator'}<input data-f="creator" maxlength="400" value="${esc(d.creator)}"></label><label>Type<select data-f="type">${['Book','Film','TV Show','Other'].map(t=>`<option ${t==d.type?'selected':''}>${t}</option>`).join('')}</select></label><label>${i?'Note, not shown on the image':'Note, shown on Headliner and In the Wings when there is room'}<textarea data-f="note" rows="2" maxlength="600">${esc(d.note)}</textarea></label><div class="b"><button class="btn" data-a="cover">Change Cover…</button><button class="btn bad" data-a="remove">Remove</button></div></div>`;
const glyph=(w,h)=>{const k=24/Math.max(w,h);return `<span class="gl"><i style="width:${w*k}px;height:${h*k}px"></i></span>`};
function drawInsp(){const l=L(),n=shown(l).length,I=$('.insp'),old=$$('.thumb>.page',I),y=I.scrollTop;
 I.innerHTML=`<h2 id="h1">Design</h2><div class="designs" role="radiogroup" aria-labelledby="h1">${DS.map(([k,n])=>`<button role="radio" aria-checked="${l.design==k}" data-d="${k}"><span class="thumb"></span><span>${n}</span></button>`).join('')}</div>
 <h2 id="h5">Font</h2><div class="fonts" role="radiogroup" aria-labelledby="h5">${FN.map(([k,n])=>`<button role="radio" aria-checked="${l.font==k}" data-f="${k}" ${k=='original'?'title="The fonts each design was made with"':''}><b style="font-family:'${FONTS[k]?.[0]||'Baskervville'}'" aria-hidden="true">Ag</b><span>${n}</span></button>`).join('')}</div>
 <h2 id="h2">Background</h2><div class="seg" role="radiogroup" aria-labelledby="h2">${GR.map(([k,n])=>`<button role="radio" aria-checked="${l.ground==k}" data-g="${k}" ${k=='cover'?'title="A colour taken from your first cover"':''}>${n}</button>`).join('')}</div>
 <h2 id="h3">Size</h2><div class="sizes" role="radiogroup" aria-labelledby="h3">${SZ.map(([k,n,u,w,h])=>`<button role="radio" aria-checked="${l.size==k}" data-s="${k}">${glyph(w,h)}<span><b>${n}</b><small>${u}</small></span></button>`).join('')}</div>
 <div class="step"><span id="h4">Items on the image</span><div role="group" aria-labelledby="h4"><button class="icon" data-t="-1" aria-label="Fewer items" ${n<=3?'disabled':''}>${ic('minus')}</button><output>${n}</output><button class="icon" data-t="1" aria-label="More items" ${n>=10||n>=l.items.length?'disabled':''}>${ic('plus')}</button></div></div>
 ${l.design in BARE?`<button class="tog" role="switch" aria-checked="${bare(l)}" data-b title="Hide the title and the numbers"><span>Covers only</span><i></i></button>`:''}${l.design=='standing-room'||bare(l)?'':`<button class="tog" role="switch" aria-checked="${l.nums}" data-n><span>Show numbers</span><i></i></button>`}`;
 const s=SZ.find(x=>x[0]==l.size);$$('.thumb',I).forEach((t,i)=>{t.style.aspectRatio=s[3]+'/'+s[4];if(old[i]&&n>=3)t.append(old[i])});I.scrollTop=y}

/* ---- preview: one drawing at a time, newest wins ---- */
let busy=Promise.resolve();const lock=f=>{const p=busy.then(f);busy=p.catch(()=>{});return p};
async function options(l){const list=await Promise.all(shown(l).map(async d=>{const ok=d.cover&&await check(d.cover);if(d.cover&&!ok)bad.add(d.cover);return{title:d.title.trim()||'Untitled',creator:d.creator.trim(),note:d.note.trim(),r:d.r,img:ok?'/covers/'+d.cover:null}}));return{list,head:name(l),ground:l.ground,num:l.nums,font:l.font,bare:l.bare}}
async function make(o){o.bare=bare({bare:o.bare},o.d);const r=await render(o,$('#host'));return{p:$('#host>.page'),...r}}
function preview(){const my=++seq;return lock(()=>my==seq&&paint(my)).catch(e=>tell('Preview: '+(e.stack||e)))}
async function paint(my){const l=clone(L()),n=shown(l).length,c=$('.canvas'),s=SZ.find(x=>x[0]==l.size),v=$('.view');
 const k=Math.min((c.clientWidth-64)/s[3],(c.clientHeight-48)/s[4]);Object.assign(v.style,{width:s[3]*k+'px',height:s[4]*k+'px',transform:'translate(-50%,-50%)'});
 const px=`<span>${s[3]} × ${s[4]} px</span>`;
 if(n<3){v.innerHTML=`<div class="empty"><div><b>${n?'Almost there':'What were your favourites?'}</b>${n?`Add ${3-n} more to see your image`:'Add 3 or more books, films or TV shows to see your image'}</div></div>`;$$('.thumb').forEach(t=>t.replaceChildren());$('.cap').innerHTML=px;return}
 const o=await options(l),m=await make({...o,d:l.design,size:l.size});if(my!=seq)return m.p.remove();m.p.style.transform=`scale(${k})`;v.replaceChildren(m.p);
 v.setAttribute('aria-label',`Preview of ${name(l)}, ${n} items`);$('.cap').innerHTML=px+(m.cut?'<span>Some text is shortened to fit. Edit an item to choose a shorter title</span>':'');
 for(const t of $$('.designs button')){const q=await make({...o,d:t.dataset.d,size:l.size});if(my!=seq)return q.p.remove();const h=$('.thumb',t);q.p.style.transform=`scale(${h.clientWidth/s[3]})`;h.replaceChildren(q.p)}}

/* ---- search ---- */
const WHY={offline:'No connection',busy:"isn't answering. Try again in a moment",key:"didn't accept your key. Check it in Settings",missing:"isn't answering. Try again in a moment"};
const PARTS=[['','All'],['books','Books','Open Library'],['films','Films','TMDB'],['shows','TV shows','TMDB']],low=n=>n.replace(/^[BF]/,c=>c.toLowerCase());
const inPart=()=>app.film_key?part:'books'; // without a key there is only one section, so it gets the long list
function setPart(k){part=k;$('#q').focus();find($('#q').value)}
const has=d=>d.source&&L().items.some(x=>x.source==d.source);
function find(q){clearTimeout(timer);q=q.trim();const my=++asked;if(!q){res=null;return drawPop()}res={q,hits:[],wait:true};drawPop();if(q.length<2)return;
 const only=inPart();timer=setTimeout(async()=>{let r;try{r=await api('search?q='+encodeURIComponent(q)+'&in='+only)}catch(e){r={books:[],films:[],shows:[],errors:{[only||'books']:'busy'}}}if(my!=asked)return;
  const some=k=>only?r[k]:r[k].slice(0,4),groups=PARTS.slice(1).filter(([k])=>r[k].length).map(([k,n,src])=>({k,n,src,hits:some(k),more:!only&&r[k].length>4}));
  res={q,groups,hits:groups.flatMap(g=>g.hits),errors:r.errors,key:r.needs_key};ri=res.hits.findIndex(d=>!has(d));if(ri<0)ri=res.hits.length;drawPop()},350)}
function drawPop(){const p=$('.pop');p.hidden=!res;$('#q').setAttribute('aria-expanded',!!res);if(!res)return;const h=res.hits,er=res.errors||{},only=inPart(),[,title,src]=PARTS.find(x=>x[0]==only);let out='';
 if(res.wait)out=`<div class="msg" role="status"><span class="spin"></span>Searching ${src||'Open Library and TMDB'}</div>`;
 else{const off=Object.values(er).every(e=>e=='offline')&&Object.keys(er).length;
  if(off)out=`<div class="msg" role="status"><b>No connection</b>Search needs the internet. Everything else in Ovation works offline.</div>`;
  else{let i=-1;for(const g of res.groups){out+=`<h3><span>${g.n} from ${g.src}</span>${g.more?`<button class="link" data-part="${g.k}">More ${low(g.n)}</button>`:''}</h3>`;for(const d of g.hits){i++;const on=has(d);out+=`<button class="res" role="option" id="o${i}" aria-selected="${i==ri}" data-r="${i}" ${on?'disabled':''}><span class="th">${d.image?`<img src="/api/thumb?src=${encodeURIComponent(d.image)}" alt="">`:plain(d,32,48)}</span><span class="n"><b dir="auto">${esc(d.title)}</b><small dir="auto">${esc([d.creator,d.year].filter(Boolean).join(', '))}</small></span>${on?'<em>In this list</em>':d.image?'':'<em>No cover found</em>'}</button>`}}
   if(!h.length&&!Object.keys(er).length)out=`<div class="msg" role="status"><b>No ${only?low(title):'books, films or TV shows'} match “${esc(res.q)}”</b>Check the spelling, or add it by hand.</div>`;
   const why=Object.entries(er).map(([k,e])=>(k=='books'?'Open Library':'TMDB')+(e=='offline'?': no connection':' '+WHY[e]));out+=[...new Set(why)].map(t=>`<div class="msg" role="status">${t}</div>`).join('')}}
 if(!res.wait&&res.key)out+=`<div class="hint"><span>Films and TV shows need a free TMDB key</span><button class="link" data-key>Open Settings</button></div>`;
 if(app.film_key)out=`<div class="parts"><div class="seg" role="radiogroup" aria-label="Search in">${PARTS.map(([k,n])=>`<button role="radio" aria-checked="${k==part}" data-part="${k}">${n}</button>`).join('')}</div></div>`+out;
 out+=`<div class="hand"><button data-r="${h.length}" id="o${h.length}" aria-selected="${!res.wait&&ri==h.length}">${ic('plus')}<span>Add “${esc(res.q)}” by hand</span></button></div>`;p.innerHTML=out;$('#q').setAttribute('aria-activedescendant','o'+ri);$('[aria-selected=true]',p)?.scrollIntoView({block:'nearest'})}
const closePop=()=>{clearTimeout(timer);asked++;res=null;$('#q').value='';drawPop()};
function pick(i){if(!res)return;const d=res.hits[i],q=res.q;if(d&&has(d))return;mark();
 const n={id:newId(),title:d?d.title:q,creator:d?d.creator:'',year:d?d.year:'',type:d?d.type:'Book',note:'',cover:null,r:2/3,source:d?d.source:'',added:new Date().toISOString()};
 L().items.push(n);sel=d?null:n.id;closePop();draw();save();$('.rows').scrollTop=1e6;if(d)$('#q').focus();else $('[data-f=creator]').focus();say(`${n.title} added at number ${L().items.length}`);if(d)complete(n.id,d)}
async function complete(id,d){ // the item is already saved; its cover and director or creator follow
 const who=d.type!='Book';if(!d.image&&!who)return;patchQuiet(id,{busy:true});
 const[c,w]=await Promise.allSettled([d.image?api('covers/fetch','POST',{src:d.image}):{},who?api('creator?source='+encodeURIComponent(d.source)):{}]);
 const f={};if(c.value?.cover)Object.assign(f,c.value);const now=lists.flatMap(l=>l.items).find(x=>x.id===id);if(w.value?.creator&&now&&!now.creator)f.creator=w.value.creator;
 patch(id,{...f,busy:undefined});if(c.status=='rejected')toast(`The cover for ${d.title} couldn't be downloaded`)}
function patchQuiet(id,f){const d=item(id);if(d){Object.assign(d,f);drawList()}}

/* ---- edit ---- */
const say=t=>{$('#live').textContent=t};
let tt,undoer;function toast(t,undo){undoer=undo;$('.toast').innerHTML=`<span>${esc(t)}</span>${undo?'<button>Undo</button>':'<span></span>'}`;$('.toast').hidden=false;clearTimeout(tt);tt=setTimeout(()=>$('.toast').hidden=true,8000);say(t)}
function move(id,to){const a=L().items,f=a.findIndex(d=>d.id===id);to=Math.max(0,Math.min(a.length-1,to));if(f<0||f==to)return;mark();a.splice(to,0,a.splice(f,1)[0]);draw();save();say(`${a[to].title} moved to number ${to+1}`)}
function remove(id){const a=L().items,i=a.findIndex(d=>d.id===id);mark();const[d]=a.splice(i,1);sel=null;draw();save();toast(`Removed ${d.title||'Untitled'}`,()=>step(hist,fut))}
function open(i){cur=i;sel=null;part='';closePop();$('.rows').scrollTop=0;draw();remember()}
function newList(){if(L().fresh&&!L().items.length&&!L().name)return $('#title').focus();lists.unshift(blank());open(0);$('#title').focus()}
function duplicate(){const c=clone(L());Object.assign(c,{id:newId(),name:name(c)+' copy',created:new Date().toISOString()});c.items.forEach(d=>d.id=newId());lists.unshift(c);open(0);save();$('#title').focus();$('#title').select()}
async function removeList(){const l=L(),i=cur;await settled();try{if(!l.fresh)await api('lists/'+l.id,'DELETE')}catch(e){return toast(e.message)}
 lists.splice(i,1);hist=hist.filter(h=>h[0]!=l.id);fut=fut.filter(h=>h[0]!=l.id);if(!lists.length)lists.push(blank());open(Math.min(i,lists.length-1));
 if(!l.fresh)toast(`Moved ${name(l)} to the ${app.trash}`,async()=>{try{await api(`lists/${l.id}/restore`,'POST')}catch(e){return toast(e.message)}lists=lists.filter(x=>!x.fresh);lists.splice(i,0,l);open(Math.min(i,lists.indexOf(l)))})}

/* ---- sheets ---- */
const dlg=()=>$('#dlg');function sheet(html){dlg().innerHTML=html;if(!dlg().open)dlg().showModal()}
let picks,job=null;function exportSheet(){if(shown(L()).length<3)return;picks=new Set([L().size]);drawExport()}
function drawExport(err=''){const one=picks.size==1;sheet(`<div class="sh"><h1>Export images</h1><p>Choose every size you need. Each one is laid out separately.</p></div><div class="bd">${SZ.map(([k,n,u,w,h])=>`<button class="ck" role="checkbox" aria-checked="${picks.has(k)}" data-x="${k}"><span class="box">${ic('ok')}</span>${glyph(w,h)}<span class="n"><b>${n}</b><small>${u}</small></span><em>${w} × ${h}</em></button>`).join('')}${err?`<p class="err" role="alert">${esc(err)}</p>`:''}</div><div class="ft"><button class="btn l" data-copy ${one?'':'disabled'}>Copy Image</button><button class="btn" data-close>Cancel</button><button class="btn pri" data-save ${picks.size?'':'disabled'}>${picks.size>1?`Save ${picks.size} Images…`:'Save Image…'}</button></div>`)}
const draw1=(l,size)=>lock(async()=>{const m=await make({...await options(l),d:l.design,size});try{return await rasterise(m.p)}finally{m.p.remove()}});
const progress=(t,i,n)=>sheet(`<div class="sh"><h1>Saving images</h1></div><div class="bd" role="status"><div class="prog"><i style="width:${i/n*100}%"></i></div>${esc(t)}</div><div class="ft"><button class="btn" data-close>Cancel</button></div>`);
async function saveImages(){const l=clone(L()),a=SZ.map(s=>s[0]).filter(k=>picks.has(k)),me=job={};
 try{const t=await api('export/choose','POST',{name:name(l),sizes:a});if(t.cancelled||job!=me)return;const done=[];
  for(const[i,k]of a.entries()){progress(`Saving ${SZ.find(s=>s[0]==k)[1]}, ${i+1} of ${a.length}`,i,a.length);const b=await draw1(l,k);if(job!=me)return toast(done.length?`Stopped. ${done.length} of ${a.length} images were saved`:'Stopped. No images were saved');done.push((await api(`export/${t.id}/${k}`,'POST',b)).name)}
  if(job==me)sheet(`<div class="sh"><h1>${a.length>1?a.length+' images saved':'Image saved'}</h1><p>${done.map(esc).join('<br>')}</p></div><div class="ft"><button class="btn" data-show="${t.id}">Show in ${esc(app.files)}</button><button class="btn pri" data-close>Done</button></div>`)}
 catch(e){if(job==me)drawExport(e.message)}}
async function copyImage(){const l=clone(L()),[k]=picks;try{
  if(app.native_copy)await api('copy','POST',await draw1(l,k));else await navigator.clipboard.write([new ClipboardItem({'image/png':draw1(l,k)})]);dlg().close();toast('Image copied')}catch(e){drawExport("The image couldn't be copied. Save it instead")}}

let cv=null;
async function coverSheet(){const d=item(sel);if(!d)return;const me=cv={id:d.id,d,i:0,opt:[...(d.cover&&!bad.has(d.cover)?[{cover:d.cover,r:d.r,name:'Current'}]:[]),{none:true,name:'Title only'}],wait:!!d.source,err:''};drawCover();
 if(!d.source)return;try{const more=await api('editions?source='+encodeURIComponent(d.source));if(cv!=me)return;me.opt.push(...more.map(src=>({src,name:''})));if(!more.length)me.note='No other covers were found'}catch(e){me.note=e.code=='offline'?'No connection, so other covers can’t be shown':'Other covers couldn’t be loaded'}me.wait=false;if(cv==me&&dlg().open)drawCover()}
function drawCover(){const{d,opt,i}=cv;const y=$('.covers')?.scrollTop||0;sheet(`<div class="sh"><h1>Choose a cover</h1><p dir="auto">${esc(d.title)}</p></div><div class="bd"><div class="covers" role="radiogroup" aria-label="Covers">${opt.map((o,k)=>`<button role="radio" aria-checked="${k==i}" data-c="${k}" aria-label="${o.name||'Cover '+(k+1)}"><span class="w" style="aspect-ratio:${o.cover?o.r:2/3}">${o.none?plain(d,96,144):`<img src="${o.cover?'/covers/'+o.cover:'/api/thumb?src='+encodeURIComponent(o.src)}" alt="" loading="lazy">`}</span><small>${o.name}</small></button>`).join('')}</div>
 <p class="more" role="status">${cv.wait?'<span class="spin"></span>Looking for other covers':esc(cv.note||'')}</p><div class="dropz"><span>Drop or paste an image here</span><button class="btn" data-file>Choose File…</button><input type="file" accept="image/*" hidden></div>${cv.err?`<p class="err more" role="alert">${esc(cv.err)}</p>`:''}</div><div class="ft"><button class="btn" data-close>Cancel</button><button class="btn pri" data-usecover ${cv.saving?'disabled':''}>${cv.saving?'Getting Cover':'Use This Cover'}</button></div>`);$('.covers').scrollTop=y}
async function ownCover(file){if(!cv||!file)return;const me=cv;try{const c=await api('covers','POST',file);if(cv!=me)return;me.opt=[{...c,name:'Yours'},...me.opt.filter(o=>o.name!='Yours')];me.i=0;me.err=''}catch(e){me.err=e.message}if(cv==me){drawCover();$('.covers').scrollTop=0}}
async function useCover(){const me=cv,o=me.opt[me.i];let f;if(o.none)f={cover:null,r:2/3};else if(o.cover)f={cover:o.cover,r:o.r};else{me.saving=true;me.err='';drawCover();try{f=await api('covers/fetch','POST',{src:o.src})}catch(e){me.saving=false;me.err=e.code=='offline'?'No connection':'That cover couldn’t be downloaded. Choose another';if(cv==me)drawCover();return}}
 if(cv!=me)return;dlg().close();const d=item(me.id);if(!d)return;mark();Object.assign(d,f);draw();save()}
function settings(){sheet(`<div class="sh"><h1>Settings</h1></div><div class="bd set"><div><h2>Film and TV search</h2><p>Searching for films and TV shows needs your own free TMDB key. Create one in your account on themoviedb.org. Book search works without one.</p><label><span class="sr">TMDB key</span><input type="password" id="key" autocomplete="off" placeholder="${app.film_key?'Key saved. Paste a new one to replace it':'Paste your TMDB key'}"></label><span class="b"><button class="btn" data-key-save>Save Key</button>${app.film_key?'<button class="btn bad" data-key-remove>Remove Key</button>':''}</span><p class="more" role="status" id="keymsg"></p></div>
 <div><h2>Your data</h2><p>Lists and covers stay on this computer, in the Ovation-data folder next to the app. Only searches, cover downloads and the update check go online.</p><span class="b"><button class="btn" data-folder>Show in ${esc(app.files)}</button></span></div>
 <div><h2>About Ovation</h2><p>Version ${esc(app.version)}. Book data and covers come from Open Library.</p><p class="tmdb"><img src="/static/tmdb.svg" alt="TMDB"><span>This product uses the TMDB API but is not endorsed or certified by TMDB.</span></p><span class="b"><button class="btn" data-logs title="Show the log file in ${esc(app.files)}">View Logs</button><button class="btn" data-report>Report a Problem…</button><button class="btn" data-licences>Licences</button></span></div></div><div class="ft"><button class="btn pri" data-close>Done</button></div>`)}
async function setKey(v){try{await api('settings','PUT',{tmdb_key:v});app.film_key=!!v;settings();$('#keymsg').textContent=v?'Key saved':'Key removed'}catch(e){$('#keymsg').textContent=e.message}}

/* ---- help ---- */
const note=(title,body,buttons='')=>sheet(`<div class="sh"><h1>${esc(title)}</h1></div><div class="bd">${body}</div><div class="ft">${buttons}<button class="btn ${buttons?'':'pri'}" data-close>Close</button></div>`);
async function update(){const b=$('#ver');if(b.disabled)return;b.disabled=true;b.textContent='checking…';let r;try{r=await api('update','POST')}catch(e){r={title:'Check for updates',detail:'The check failed: '+e.message}}b.textContent=app.version;b.disabled=false;
 if(r.newer){b.classList.add('newer');b.title=`${r.latest} is available. Click for details.`}
 if(dlg().open)return;note('Check for updates',`<p><b>${esc(r.failed?'':r.title)}</b></p><p>${esc(r.detail)}</p>${r.notes?`<details><summary>Release notes</summary><pre>${esc(r.notes)}</pre></details>`:''}`,r.offer?'<button class="btn pri" data-open="release">Open release page</button>':'')}
async function viewLogs(){let r;try{r=await api('logs','POST')}catch(e){r={path:e.message}}if(!r.ok)note('View Logs',`<p>The folder couldn't be opened. The log file is here:</p><p class="path">${esc(r.path)}</p>`,'<button class="btn pri" data-copypath>Copy Path</button>')}
async function report(){const r=await api('open/report','POST').catch(()=>({}));if(!r.ok)note('Report a Problem',`<p>Your browser couldn't be opened. Go to this address:</p><p class="path">${esc(r.url)}</p>`)}
async function licences(){const r=await api('licences').catch(e=>({text:e.message}));note('Licences',`<pre class="lic" tabindex="0">${esc(r.text)}</pre>`)}
let told=0;const tell=t=>{if(told++<20)api('log','POST',{text:String(t)}).catch(()=>{})};
addEventListener('error',e=>tell(e.error?.stack||e.message));addEventListener('unhandledrejection',e=>tell(e.reason?.stack||e.reason));

/* ---- markup ---- */
document.body.insertAdjacentHTML('beforeend',`<div id="app"><nav class="side" aria-label="Lists"><h2>Lists<button class="icon" id="new" aria-label="New list" title="New list (${K}N)">${ic('plus')}</button></h2><div class="lists"></div><div id="notices"></div><div class="sfoot"><button id="set" title="Settings (${K},)">${ic('gear')}Settings</button></div></nav>
<header class="bar"><button class="icon tgl" id="tgl" aria-label="Show or hide lists" title="Show or hide lists">${ic('side')}</button><button class="icon" id="undo" aria-label="Undo" title="Undo (${K}Z)">${ic('undo')}</button><button class="icon" id="redo" aria-label="Redo" title="Redo (${MAC?'⇧⌘':'Ctrl+Shift+'}Z)">${ic('redo')}</button><button class="icon" id="more" aria-label="List actions" title="List actions" aria-haspopup="menu" aria-expanded="false">${ic('more')}</button><div class="menu" role="menu" hidden><button role="menuitem" data-m="duplicate">Duplicate List</button><button role="menuitem" data-m="delete">Delete List</button></div><span class="sp"></span><span class="name">Ovation</span><button class="ver" id="ver" title="Check for updates" aria-description="Check GitHub for a newer release."></button><span class="sp"></span><span class="state" role="status"></span><button class="btn pri" id="export" title="Export (${K}E)">Export…</button></header>
<section class="edit" aria-label="List"><div class="head"><input id="title" aria-label="Title of the list and image" placeholder="Name your list" maxlength="300" spellcheck="false"></div><div class="add"><div class="sf">${ic('find')}<input id="q" role="combobox" aria-expanded="false" aria-controls="pop" aria-label="Add a book, film or TV show" placeholder="Add a book, film or TV show" autocomplete="off" spellcheck="false" maxlength="200"></div><div class="pop" id="pop" role="listbox" aria-label="Search results" hidden></div></div><ol class="rows"></ol></section>
<main class="stage" aria-label="Preview"><div class="canvas"><div class="view" role="img"></div></div><div class="cap"></div></main><aside class="insp" aria-label="Design options"></aside></div><dialog id="dlg"></dialog><div class="toast" hidden></div><div id="host"></div><div id="live" class="sr" aria-live="polite"></div>`);

/* ---- events ---- */
const on=(s,e,f)=>$(s).addEventListener(e,f);
const COMMANDS={new:newList,duplicate,delete:removeList,export:exportSheet,settings,add:()=>$('#q').focus(),lists:()=>$('#tgl').click(),logs:viewLogs,report};
window.ovation={command(c){if(!dlg().open&&COMMANDS[c])COMMANDS[c]()},settled,idle:()=>busy};
on('#ver','click',update);on('#new','click',newList);on('#set','click',settings);on('#export','click',exportSheet);on('#undo','click',()=>step(hist,fut));on('#redo','click',()=>step(fut,hist));
on('.lists','click',e=>{const b=e.target.closest('[data-l]');if(b){$('#app').classList.remove('over');open(+b.dataset.l);$(`[data-l="${cur}"]`).focus()}});
on('#tgl','click',()=>{if(innerWidth<=1180)$('#app').classList.toggle('over');else{$('#app').classList.toggle('noside');preview()}});
const menu=o=>{$('.menu').hidden=!o;$('#more').setAttribute('aria-expanded',o);if(o)$('.menu button').focus()};on('#more','click',()=>menu($('.menu').hidden));
on('.menu','keydown',e=>{const b=$$('.menu button');if(/^Arrow/.test(e.key)){e.preventDefault();b[1-b.indexOf(e.target)].focus()}else if(e.key=='Escape'){menu(false);$('#more').focus()}});
on('.menu','click',e=>{const m=e.target.dataset.m;if(m){menu(false);COMMANDS[m]()}});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.menu,#more'))menu(false);if(!e.target.closest('.side,#tgl'))$('#app').classList.remove('over');if(res&&!e.target.closest('.add')){clearTimeout(timer);asked++;res=null;drawPop()}});
let typing=null;const typed=k=>{if(typing!==k){mark();typing=k}};document.addEventListener('focusout',()=>typing=null);
let pv;const later=()=>{clearTimeout(pv);pv=setTimeout(preview,180)};
on('#title','input',e=>{typed('name');L().name=e.target.value;drawSide();later();save()});on('#title','change',remember);
on('#q','input',e=>find(e.target.value));on('#q','focus',e=>{if(!res&&e.target.value.trim())find(e.target.value)});
on('#q','keydown',e=>{if(e.key=='Escape')return closePop();if(!res||e.isComposing)return;if(res.wait)return;const n=res.hits.length+1;if(e.key=='ArrowDown'||e.key=='ArrowUp'){e.preventDefault();let g=0;do ri=(ri+(e.key=='ArrowDown'?1:n-1))%n;while(res.hits[ri]&&has(res.hits[ri])&&g++<n);drawPop()}else if(e.key=='Enter'){e.preventDefault();pick(ri)}});
on('.pop','click',e=>{const b=e.target.closest('button');if(!b)return;if('key'in b.dataset){closePop();settings()}else if('part'in b.dataset)setPart(b.dataset.part);else if(b.dataset.r)pick(+b.dataset.r)});
const R=$('.rows');let dragged=false;
R.addEventListener('click',e=>{if(dragged){dragged=false;return}const row=e.target.closest('.row[data-id]');if(!row)return;const id=row.dataset.id,a=e.target.closest('[data-a]')?.dataset.a;if(a=='remove')remove(id);else if(a=='cover')coverSheet();else if(a!='grip'&&!e.target.closest('.ed')){sel=sel===id?null:id;drawList();if(sel)$('.ed input').focus()}});
const edit=e=>{const f=e.target.dataset.f,d=item(sel);if(!f||!d||d[f]===e.target.value)return;typed(f+sel);d[f]=e.target.value;const r=e.target.closest('.row');$('b',r).textContent=d.title||'Untitled';$('small',r).textContent=line(d);if(f=='type')drawList();later();save()};
R.addEventListener('input',edit);
R.addEventListener('keydown',e=>{const g=e.target.closest('[data-a=grip]');if(g&&/^Arrow(Up|Down)$/.test(e.key)){e.preventDefault();const id=g.closest('.row').dataset.id;move(id,L().items.findIndex(d=>d.id===id)+(e.key=='ArrowUp'?-1:1));const b=$(`.row[data-id="${CSS.escape(id)}"] [data-a=grip]`);b.focus();b.scrollIntoView({block:'nearest'})}});
// Drag to reorder, with the list scrolling near its edges
R.addEventListener('pointerdown',e=>{const row=e.target.closest('.row[data-id]');dragged=false;if(!row||e.button||e.target.closest('.ed,[data-a=edit]'))return;const id=row.dataset.id,y0=e.clientY;let live=false,to=null,y=y0,raf;
 const mark2=()=>{$$('.drop,.after',R).forEach(x=>x.classList.remove('drop','after'));const rows=$$('.row[data-id]',R);to=rows.findIndex(r=>{const q=$('.r',r).getBoundingClientRect();return y<q.top+q.height/2});if(to<0){to=rows.length;rows.at(-1).classList.add('after')}else rows[to].classList.add('drop')};
 const tick=()=>{const q=R.getBoundingClientRect();R.scrollTop+=y<q.top+40?-8:y>q.bottom-40?8:0;mark2();raf=requestAnimationFrame(tick)};
 const mv=m=>{y=m.clientY;if(!live&&Math.abs(y-y0)>5){live=true;row.classList.add('drag');document.body.classList.add('dragging');raf=requestAnimationFrame(tick)}if(live)mark2()};
 const end=ok=>{removeEventListener('pointermove',mv);removeEventListener('pointerup',up);removeEventListener('pointercancel',no);removeEventListener('keydown',esc2,true);cancelAnimationFrame(raf);document.body.classList.remove('dragging');$$('.drag,.drop,.after',R).forEach(x=>x.classList.remove('drag','drop','after'));if(live){dragged=true;setTimeout(()=>dragged=false);const f=L().items.findIndex(d=>d.id===id);if(ok&&to!=null)move(id,to>f?to-1:to)}};
 const up=()=>end(true),no=()=>end(false),esc2=k=>{if(k.key=='Escape'&&live){k.stopPropagation();end(false)}};addEventListener('pointermove',mv);addEventListener('pointerup',up);addEventListener('pointercancel',no);addEventListener('keydown',esc2,true)});
on('.insp','click',e=>{const b=e.target.closest('button');if(!b)return;const s=b.dataset,l=L();if(s.d==l.design&&s.d||s.g==l.ground&&s.g||s.f==l.font&&s.f||s.s==l.size&&s.s)return;mark();if(s.d)l.design=s.d;if(s.g)l.ground=s.g;if(s.f)l.font=s.f;if('b'in s)l.bare=!bare(l);if(s.s)l.size=s.s;if('n'in s)l.nums=!l.nums;if(s.t)l.top=Math.max(3,Math.min(10,shown(l).length+ +s.t));
 const q=s.d?`[data-d="${s.d}"]`:s.g?`[data-g="${s.g}"]`:s.s?`[data-s="${s.s}"]`:s.f?`[data-f="${s.f}"]`:s.t?`[data-t="${s.t}"]`:'b'in s?'[data-b]':'[data-n]';draw();save();$(q,$('.insp')).focus({preventScroll:true})});
on('.insp','keydown',e=>{const g=e.target.closest('[role=radiogroup]');if(!g||!/^Arrow/.test(e.key))return;e.preventDefault();const b=$$('[role=radio]',g),n=(b.indexOf(e.target)+(/Down|Right/.test(e.key)?1:b.length-1))%b.length;b[n].click()});
dlg().addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;const s=b.dataset;if('close'in s)dlg().close();else if(s.x){picks.has(s.x)?picks.delete(s.x):picks.add(s.x);drawExport();$(`[data-x="${s.x}"]`).focus()}else if('save'in s){b.disabled=true;await saveImages();if(b.isConnected)b.disabled=false}else if('copy'in s){b.disabled=true;copyImage()}else if(s.c){cv.i=+s.c;drawCover();$(`[data-c="${s.c}"]`).focus()}else if('usecover'in s)useCover();else if('file'in s)$('[type=file]').click();else if(s.show)api(`export/${s.show}/reveal`,'POST').catch(()=>{});else if('logs'in s)viewLogs();else if('report'in s)report();else if('licences'in s)licences();else if(s.open){api('open/'+s.open,'POST').catch(()=>{});dlg().close()}else if('copypath'in s)navigator.clipboard.writeText($('.path').textContent).catch(()=>{});else if('folder'in s)api('reveal-data','POST').catch(()=>{});else if('keySave'in s){const v=$('#key').value.trim();v?setKey(v):$('#key').focus()}else if('keyRemove'in s)setKey('')});
dlg().addEventListener('close',()=>{cv=null;job=null});
dlg().addEventListener('change',e=>{if(e.target.type=='file')ownCover(e.target.files[0])});
document.addEventListener('paste',e=>{if(!cv)return;const f=[...e.clipboardData.files].find(f=>f.type.startsWith('image/'));if(f){e.preventDefault();ownCover(f)}});
for(const t of['dragenter','dragover','dragleave','drop'])document.addEventListener(t,e=>{e.preventDefault();$('.dropz')?.classList.toggle('over',!!cv&&t!='drop'&&t!='dragleave');if(t=='drop'&&cv)ownCover([...e.dataTransfer.files].find(f=>f.type.startsWith('image/'))||e.dataTransfer.files[0])});
on('.toast','click',e=>{if(e.target.closest('button')){$('.toast').hidden=true;undoer?.()}});
addEventListener('keydown',e=>{if(e.key=='Escape')$('#app').classList.remove('over');if(!(MAC?e.metaKey:e.ctrlKey)||dlg().open)return;const k=e.key.toLowerCase();if(k=='z'&&e.target.id=='q')return;const f={z:()=>e.shiftKey?step(fut,hist):step(hist,fut),y:()=>step(fut,hist),e:exportSheet,n:newList,f:()=>$('#q').focus(),',':settings}[k];if(f){e.preventDefault();typing=null;f()}});
addEventListener('resize',later);

/* ---- start ---- */
(async()=>{try{app=await api('state')}catch(e){document.body.textContent=e.message;return}
 lists=app.lists.length?app.lists:[blank()];cur=Math.max(0,lists.findIndex(l=>l.id==app.last));$('#ver').textContent=app.version;$('#ver').setAttribute('aria-label','Version '+app.version);if(app.lists.length)state('Saved');
 $('#notices').innerHTML=app.notices.map(n=>`<p class="notice" role="alert">${esc(n)}</p>`).join('');
 const used=[...new Set(lists.flatMap(l=>l.items.map(d=>d.cover)).filter(Boolean))];draw();await Promise.all(used.map(async c=>{if(!await check(c))bad.add(c)}));if(bad.size)draw();await busy;document.documentElement.dataset.ready=1})();
})();
