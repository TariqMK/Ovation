// Stress lists. All titles and names are invented.
const ph=(t,c,x={})=>({title:t,creator:c,note:x.note??'A note about why it is here',r:x.r||2/3,missing:true,...x});
const own=i=>({...items[i],r:400/items[i].h});
const block=(t,c,r,bg,fg)=>{const W=Math.round(600*r);return{title:t,creator:c,note:'An unusual shape',r,h:400/r,svg:`<svg viewBox="0 0 ${W} 600" preserveAspectRatio="none" style="display:block;width:100%;height:100%"><rect width="${W}" height="600" fill="${bg}"/><circle cx="${W/2}" cy="300" r="${Math.min(W,600)*.34}" fill="none" stroke="${fg}" stroke-width="12"/><circle cx="${W/2}" cy="300" r="${Math.min(W,600)*.1}" fill="${fg}"/></svg>`}};
const SETS={
normal:()=>items.map((_,i)=>own(i)),
missing_first:()=>items.map((_,i)=>i%3==0?{...own(i),svg:null,missing:true,r:2/3}:own(i)),
missing_all:()=>items.map((_,i)=>({...own(i),svg:null,missing:true,r:2/3})),
long_titles:()=>{const T=['The Improbable and Largely Undocumented Voyages of Captain Philomena Ashgrove-Whittle, Volume Two: The Southern Ice','Everything I Meant to Tell You Before the Lighthouse Closed for the Winter and the Ferries Stopped','Donaudampfschifffahrtsgesellschaft','A Short History of Nearly Every Garden Wall in the County','What the River Carried Past Our House in the Year My Brother Learned to Swim'];
 return items.map((_,i)=>({...own(i),title:T[i%5],creator:i%2?'Maximiliana Featherstonehaugh-Oyelaran and Bartholomew Vandersteen':own(i).creator,note:'It took me most of the spring, two train journeys and one very long bath, and I would happily start it again tomorrow'}))},
long_missing:()=>SETS.long_titles().map(d=>({...d,svg:null,missing:true,r:2/3})),
shapes:()=>[block('Square Record','The Halden Trio',1,'#26324a','#f0c36a'),block('Wide Box','Pell and Marsh',1.5,'#7c2f2a','#f4dcc0'),own(0),block('Narrow Atlas','Ivo Lindqvarn',.48,'#dfe3d6','#2d4a3a'),own(6),block('Tape Case','Nila Ostergard',1,'#e8b23a','#2b2110'),own(3),block('Wide Poster','Corin Bexley',1.78,'#1f4f52','#efe3c8'),own(4),block('Slim Poems','Una Farrow',.55,'#30263a','#e7a58c')],
wide_first:()=>[SETS.shapes()[1],...SETS.normal()],
narrow_first:()=>[SETS.shapes()[3],...SETS.normal()],
grey:()=>[['Plain White','#ffffff','#dcdcdc'],['Plain Black','#000000','#222222'],['Fog','#8c8c8c','#b5b5b5'],['Ash','#3b3b3b','#555555'],['Chalk','#f2f2f2','#cfcfcf'],['Slate','#555555','#777777'],['Salt','#fafafa','#e6e6e6'],['Coal','#101010','#2c2c2c'],['Pewter','#9a9a9a','#777777'],['Lead','#444444','#8a8a8a']].map(([t,b,f])=>block(t,'Anon',2/3,b,f)),
scripts:()=>{const T=[['خاموش دریا کی کہانی','نادیہ فرحان'],['雨の図書館と青い傘','水野はるか'],['Μια βάρκα στο χιόνι','Ελένη Βαρδάκη'],['سیب کا باغ اور چاند','سلیم راہی'],['Тихий вокзал','Вера Лунёва'],['नमक का घर','मीरा सोलंकी'],['Żółta łódź','Zdzisława Żółć'],['비 오는 정거장','한서윤'],['مدينة من ورق','ليلى الحداد'],['Đường về phía biển','Nguyễn Hải Yên']];return items.map((_,i)=>({...own(i),title:T[i][0],creator:T[i][1],note:i?'':'ایک خوبصورت کتاب',...(i%2?{svg:null,missing:true,r:2/3}:{})}))},
sparse:()=>items.map((_,i)=>({...own(i),creator:'',note:''})),
long_heading:()=>SETS.normal(),
unnumbered:()=>SETS.normal()};
