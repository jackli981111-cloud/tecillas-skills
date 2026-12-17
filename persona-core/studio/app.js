"use strict";
(() => {
const L=window.MLB,T=L.t;
// These four identifiers are part of the existing book export protocol.
const styleKeys=['原话','按时间讲','写给家人','回头看变化'];
const singular=(n,key,one)=>n+(L.lang==='en'&&n===1?one:T(key));
const cjk=()=>['zh-CN','zh-TW','ja'].includes(L.lang);
const separator=()=>cjk()?'、':L.lang==='ar'?'، ':', ';
function endQuote(){
 if(cjk())return '」。';
 if(L.lang==='en')return '.” ';
 if(L.lang==='fr')return ' ». ';
 const open=T('Saved in “').trim().slice(-1);
 return ({'«':'». ','„':'“. ','‘':'’. ','“':'”. ','「':'」。','"':'". '})[open]||'” '
}
const $=id=>document.getElementById(id);
function el(type,cls,...children){
 const n=document.createElement(type);if(cls)n.className=cls;
 n.append(...children.flat().filter(t=>t!==null&&t!==false&&t!==undefined));return n
}
const div=(c,...kids)=>el('div',c,...kids),row=(...kids)=>div('row',...kids),stack=(...kids)=>div('stack',...kids),
 card=(...kids)=>div('card',...kids),grid=(...kids)=>div('grid',...kids),spread=(...kids)=>div('spread',...kids),
 sm=s=>div('small',s),note=s=>div('note',s),tag=s=>el('span','tag',s),accent=s=>div('eyebrow',s),
 h=s=>el('h2','',s),h3=s=>el('h3','',s),p=s=>el('p','',s),copy=i=>i.draft||i.text,
 brief=(s,n=140)=>s.length>n?s.slice(0,n)+'…':s,more=(name,...kids)=>el('details','',el('summary','',name),...kids);
const dlg=$('dialog'),inside=$('inside'),view=$('view'),toast=$('toast');
let current='home',st,items,visible,byID,serial=0,busy=0,timer,question,sessionSkip=new Set();
const pending=new Map();
function tell(s){clearTimeout(timer);(dlg.open?inside:document.body).append(toast);toast.textContent=s;toast.hidden=false;timer=setTimeout(()=>toast.hidden=true,6300)}
function error(e){tell(e.message||T("Something went wrong. Please try again."))}
function rpc(op,fields={}){
 return new Promise((resolve,reject)=>{
  if(!window.webkit?.messageHandlers?.tecillas)return reject(new Error(T("On your Mac, open Studio.command to start mylifebook.")));
  const token=++serial;
  pending.set(token,{resolve,reject});
  try{window.webkit.messageHandlers.tecillas.postMessage({token,request:{op,...fields}})}
  catch(e){pending.delete(token);reject(new Error(T("Try a smaller file.")))}
 })
}
window.tecillasReply=(token,result)=>{
 const job=pending.get(token);if(!job)return;
 pending.delete(token);
 if(!result||result.error)job.reject(new Error(L.problem(result?.error)||T("No response from the local app.")));else job.resolve(result)
};
function btn(text,fn,cls=''){
 const b=el('button',cls,text);b.type='button';
 b.onclick=async e=>{
  if(b.disabled||busy)return;
  try{
   const task=fn(e);
   if(task&&task.then){busy++;b.disabled=true;const msg=setTimeout(()=>tell(T("Working on your device…")),1200);
    try{await task}finally{clearTimeout(msg);busy--;b.disabled=false}}
  }catch(e){error(e)}
 };return b
}
const light=(t,f)=>btn(t,f,'light'),ghost=(t,f)=>btn(t,f,'ghost');
function field(title,control){return el('label','field',title,control)}
function input(hint='',value='',max=240){
 const t=el('input');t.dir='auto';t.type='text';t.value=value;t.placeholder=hint;t.maxLength=max;t.autocomplete='off';t.spellcheck=false;return t
}
function area(hint,txt='',lines=4,max=65536){
 const t=el('textarea');t.dir='auto';t.rows=lines;t.placeholder=hint;t.value=txt;t.maxLength=max;
 t.spellcheck=false;t.autocomplete='off';t.setAttribute('autocorrect','off');t.setAttribute('aria-label',hint);return t
}
function check(s,value=false){
 const box=el('input');box.type='checkbox';box.checked=value;return [el('label','check',box,s),box]
}
function choose(choices,selected){
 const n=el('select');for(const entry of choices){let [id,name]=Array.isArray(entry)?entry:[entry,entry];
 const opt=el('option','',name);opt.value=id;n.append(opt)}if(selected!==undefined)n.value=selected;return n
}
function close(){dlg.close();inside.replaceChildren()}
function modal(title,...parts){
 const head=spread(h(title),ghost(T("Close ×"),close));inside.replaceChildren(head,...parts.filter(Boolean));
 if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
dlg.oncancel=e=>{e.preventDefault();close()};
function verify(parent,label,fn){
 const box=div('note',p(label),row(btn(T("Confirm"),fn,'danger'),ghost(T("Cancel"),()=>box.remove())));
 parent.append(box);box.scrollIntoView({block:'nearest'})
}
function empty(title,body,...buttons){return div('empty',h(title),p(body),row(...buttons))}
const addButton=()=>btn(T("Write a memory"),()=>editor()),importButton=()=>light(T("Import"),()=>go('import'));
const find=ids=>ids.map(id=>byID.get(id)).filter(Boolean);
const dateOf=i=>i.dateLabel||T("Date unknown");
const titleOf=i=>[dateOf(i),i.chapter].join('　·　');
function group(arr,fn){
 const m=new Map();for(const i of arr)for(const n of fn(i)){if(!m.has(n))m.set(n,[]);m.get(n).push(i)}return m
}
function page(items,render,limit=18){
 let n=0;const list=stack(),next=light(T("Show more"),append);
 function append(){
  next.remove();list.append(...items.slice(n,n+limit).map(render));n+=limit;if(n<items.length)list.append(next)
 }
 append();return list
}
function chips(i){
 return row(tag(i.chapter),i.star?accent(T("★ Favorite")):null,...i.persons.map(tag),i.hidden?accent(T("Archive only")):null,
 i.quiz?accent(T("Confirmed answer")):null,i.mime?accent(i.mime.startsWith('image')?T("Photo"):T("Audio")):null)
}
function story(i){
 return div('card mini',spread(chips(i),sm(dateOf(i))),div('prose',brief(copy(i),245)),
  i.why?note(T("Why I chose this · ")+brief(i.why)):null,
  spread(sm(i.origin+'　·　'+(i.inBook?T("In my book"):T("In my archive"))),row(
  !i.hidden&&!i.quiz&&!i.related.length?ghost(T("Add a detail"),()=>follow(i)):null,light(T("View or edit"),()=>editor(i)))))
}
function directory(arr){return arr.length?page(arr,story):empty(T("No memories yet"),T("Write about a moment you remember, or import a file from your device."),addButton(),importButton())}
function mediaNode(v){const node=el(v.mime.startsWith('image/')?'img':'audio','media');
 if(node.tagName==='AUDIO'){node.controls=true;node.preload='none'}else node.alt=T("Photo on this device");
 node.src='data:'+v.mime+';base64,'+v.data;return node
}
function editor(i){
 const existing=!!i,body=area(T("What do you remember most clearly?"),i?copy(i):'',5,existing?16777216:65536);
 const when=input(T("2008 or 2008-06-18"),i?.when||'',10),persons=input(T("Separate names with commas"),i?.people.join(separator())||'');
 const reason=area(T("What led you to that decision?"),i?.reason||'',2,4000);
 const [hide,hidden]=check(T("Keep in my private archive only. Exclude from books and exports."),!!i?.hidden),[important,star]=check(T("★ Favorite"),!!i?.star);
 const attachment=stack(),preview=div('prose'),actions=row();let asset;
 const update=()=>{preview.textContent=body.value.trim()||T("Write a few words to preview this page.")};body.oninput=update;update();
 function show(v){attachment.replaceChildren(mediaNode(v),ghost(T("Remove attachment"),()=>{asset=null;attachment.replaceChildren()}))}
 if(i?.mime)attachment.append(light(i.mime.startsWith('image')?T("View photo"):T("Play recording"),async()=>show(await rpc('getMedia',{id:i.id}))));
 async function pick(){
  const v=await rpc('pickMedia');if(v.cancelled)return;asset=v;show(v);
  if(v.date&&!when.value)attachment.append(light(T("Use photo date · ")+v.date,()=>{when.value=v.date}))
 }
 const save=btn(existing?T("Save changes"):T("Save memory"),async()=>{
  const payload={when:when.value.trim(),people:persons.value.split(/[,，、\n]/).map(s=>s.trim()).filter(Boolean),reason:reason.value.trim(),hidden:hidden.checked,star:star.checked};
  if(asset!==undefined)payload.attachment=asset;
  if(existing){payload.id=i.id;payload.draft=body.value.trim()===i.text.trim()?'':body.value.trim()}
  else payload.text=body.value;
  if(!body.value.trim())throw new Error(T("Write something first."));
  const r=await rpc(existing?'edit':'save',payload);
 if(!existing&&!r.duplicate)journalID=r.id;
  if(r.duplicate){tell(T("You’ve already saved this memory. Open All memories to edit it."));return}
  await refresh();const a=byID.get(r.id);close();go(existing?current:'home');
  tell(a?.inBook?T("Saved in “")+a.chapter+endQuote():T("Saved to your private archive."))
 });
 actions.append(save,light(T("Cancel edit"),close));
 if(i)actions.append(btn(T("Delete memory"),()=>verify(inside,T("Delete the original, linked answers and attachment, and update your book? Copies you’ve already exported will stay as they are."),async()=>{
    await rpc('delete',{id:i.id});await reload('all',T("Memory deleted and book updated."))}),'warn'));
 const related=i?[...find(i.related),...items.filter(x=>x.related.includes(i.id))]:[];
 const src=i?[i.origin,T("Original date · ")+(i.source_date||T("Unknown")),T("Added · ")+(i.added||T("Unknown")),'#'+i.id].join('　·　'):'';
 modal(existing?T("Memory"):T("Write a memory"),i&&sm(src),
   i&&more(T("View the original. Your edits leave it intact."),div('quote',i.text),light(T("Restore original wording"),()=>{body.value=i.text;update()})),
   field(i?T("Book text"):T("What happened?"),body),
   i?.quiz?note(T("This confirmed answer is for reflection only. It won’t appear in your book.")):null,
   grid(field(T("When did it happen? (optional)"),when),field(T("Who was there? (optional)"),persons)),
   field(T("Why it mattered to you (private)"),reason),row(important,hide),
   row(light(T("Add or replace a photo or recording"),pick),sm(T("One attachment per memory. Save to keep changes."))),attachment,
   related.length?more(T("Linked memories and answers · ")+related.length,...related.map(a=>div('note',a.text))):null,
   more(T("Preview this page"),preview,sm(T("Tasks, reference numbers and notes without a story may stay in your private archive."))),
   div('sticky',actions));

}
function answerPanel(container,prompt,options,apply,skip){
 const reply=area(T("Pick an answer or write your own"), '',2,120);
 const buttons=row();for(const option of options)buttons.append(light(option,()=>{reply.value=option;reply.focus()}));
 const reason=area(T("Anything else behind your choice? (optional)"),'',2,120);
 container.append(h3(prompt),buttons,reply,reason,row(btn(T("Save my answer"),async()=>{
  if(!reply.value.trim())throw new Error(T("Pick an answer or write your own."));
  await apply(reply.value.trim(),reason.value.trim())}),ghost(T("Skip"),skip)))
}
function follow(i){
 const box=stack();modal(T("One more detail"),div('prose',brief(i.text,600)),box);
 answerPanel(box,i.prompt,i.options,async(text,reason)=>{
  await rpc('save',{text:T("When asked “")+i.prompt+T("”, I answered “")+text+endQuote()+(reason?T("My reason was “")+reason+endQuote():''),reason,related:[i.id],hidden:true});
  await reload(current,T("Your answer is linked to the original in All memories."))
 },()=>{sessionSkip.add(i.id);close();go(current)})
}
// Decorative journal illustrations. The map is a motif, never a recorded location.
function tripArt(type) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const canvas = {bridge:'0 0 480 270', map:'0 0 500 200'};
  svg.setAttribute('viewBox', canvas[type]);
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  svg.setAttribute('width', '100%');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('stroke-linecap', 'round');
  const shape = (name, attrs) => {
    const n = document.createElementNS(svg.namespaceURI, name);
    for (const key of Object.keys(attrs)) n.setAttribute(key, attrs[key]);
    svg.appendChild(n);
  };
  const path = (d, fill, stroke = 'none', width = 1, extra = {}) =>
    shape('path', {d, fill, stroke, 'stroke-width':width, ...extra});
  const line = (d, stroke, width = 1, extra) => path(d, 'none', stroke, width, extra);
  const dot = (cx, cy, r, fill) => shape('circle', {cx, cy, r, fill});
  const sienna = '#b14c31', ink = '#49352b';
  if (type === 'map') {
    svg.setAttribute('overflow', 'visible');
    let blocks = '';
    for (let i = 0; i < 9; i++) {
      const x = i * 53;
      blocks += 'M'+(x+26)+' 0l-18 55 32 24 -16 48 46 73';
    }
    for (let j = 0; j < 4; j++) {
      blocks += 'M0 '+(33+j*42)+'l112 -20 45 13 68 -8 104 22 171 -32';
    }
    path(blocks, 'none', '#dfc49f', 2, {opacity:'.58'});
    line('M0 140C94 141 114 36 191 50S279 147 310 148C350 153 380 120 499 99', '#92a699',16,{'stroke-linecap':'butt'});
    line('M36 90C100 133 128 17 191 18S281 109 345 108Q376 109 406 74',sienna,3.2,{'stroke-dasharray':'6 10','stroke-linecap':'butt'});
    dot(36,90,8,sienna);
    path('M406 74C401 66 389 55 389 44A17 17 0 1 1 423 44C423 54 410 67 406 74Z',sienna);
    dot(406,44,7,'#ffefce');
    const x = 435, y = -28;
    for (const r of [55,52]) shape('circle', {cx:x,cy:y,r,fill:'none',stroke:sienna,'stroke-width':r===55?1.6:1,opacity:.82});
    line('M-58 -14H58M-58 14H58',sienna,1.8,{transform:'translate('+x+' '+y+') rotate(12)'});
    return svg;
  }

  svg.setAttribute('preserveAspectRatio','xMidYMid slice');
  path('M0 0H480V270H0Z','#ebd9b3');
  dot(239,91,47,'#c8693c');
  path('M0 81L112 52 239 122 405 73 480 41V180H0Z','#b0b38f');
  path('M0 135L103 116 204 147 355 104 480 133V183H0Z','#888f79');
  path('M0 165H480V270H0Z','#9da98f');
  let water = '';
  for (let i=0;i<61;i++) {
    const x=(131*i+25)%474, y=177+(i*37%90);
    const w=18+i*17%69;
    water += 'M'+x+' '+y+'h'+w;
  }
  line(water,'#e7d4ac',1.6,{opacity:'.83'});
  path('M0 206Q73 207 133 270H0ZM352 270Q398 241 480 222V270Z','#566153');

  // Three stone spans, with the sun seen through the centre span.
  path('M-2 120Q240 -8 482 120V170H429C419 118 341 118 330 170H317C296 62 183 62 162 170H150C139 119 61 119 49 170H-2Z','#78634d',ink,3);
  line('M0 131Q240 2 480 131M154 171C174 52 304 52 325 171',ink,2.4);
  line('M0 102Q240 -29 480 102',ink,3.1);
  let posts='';
  for(let i=0;i<24;i++){
    const x=10+i*20, y=36.5+.001137*(x-240)**2;
    posts+='M'+x+' '+(y-4)+'v23';
    dot(x,y-4,3.5,ink);
  }
  line(posts,ink,3.6);
  // A willow branch in the near foreground.
  path('M0 45Q46 41 108 -5H136Q53 51 0 55Z','#515137');
  for(let i=0;i<24;i++){
    const x=(i*37)%126, y=47-.0019*x*x-.183*x, h=46+i*13%49;
    const d='M'+x+' '+y+'q-7 '+h*.44+' 3 '+h;
    line(d,i%2?'#555439':'#717049',i%3?1.6:2);
    if(i%3)line(d+'q-8 -9 -7 -23', '#484d35',1);
  }
  // A ferry in the reflection.
  path('M200 198H311L294 210H218Z',ink);
  path('M218 194L230 178H269L281 194Z','#d9aa70',ink,2.8);
  line('M236 184L233 191M245 184V191M255 184V191M265 184L268 191',ink,4.8);
  line('M255 177V161M289 174L321 214',ink,2.5);
  line('M218 216H291M233 221H281M243 226H273','#f6d79d',1.8);
  return svg;
}

function journalDate(label){
 const parts=/^(\d{4})-(\d{2})-(\d{2})$/.exec(label);
 if(!parts)return {date:label||T("Date unknown"),stamp:label&&/^\d{4}/.test(label)?label.slice(0,4):'LOCAL'};
 const [,y,m,d]=parts;
 const prefix=d+' '+'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ')[Number(m)-1]+' ';
 const fmt=new Intl.DateTimeFormat(L.lang,{dateStyle:'full',timeZone:'UTC',calendar:'gregory'});
 return {date:fmt.format(new Date(label+'T00:00:00Z')),stamp:prefix+y.slice(-2)}
}
// Use only an explicit short first line as a title. Preserve prose as written.
function journalText(i){
 const text=copy(i).trim(),split=text.indexOf('\n');
 if(split>0&&split<=22&&text.slice(split).trim())
  return [text.slice(0,split).trim(),text.slice(split).trim()];
 return [i.chapter||T("My memories"),text]
}
function journalLeft(i,num){
 const img=div('trip-image',tripArt('bridge'));
 const caption=div('trip-caption',i?(i.topic||i.chapter):T("My first memory"));
 const polaroid=div('trip-photo',img,caption);
 if(i?.mime?.startsWith('image/')){
  // Keep private attachments behind an explicit action. Never fetch on page load.
  const reveal=btn(T("Show photo"),async()=>{
   const data=await rpc('getMedia',{id:i.id});
   if(!img.isConnected||!data.mime.startsWith('image/'))return;
   const photo=mediaNode(data);photo.alt=T("Photo from this memory");
   img.replaceChildren(photo);
   const hide=ghost(T("Hide photo"),()=>{img.replaceChildren(tripArt('bridge'));caption.replaceChildren(reveal)});
   caption.replaceChildren(hide)
  },'ghost');
  caption.replaceChildren(reveal)
 }
 const map=tripArt('map');
 // Place the date and postmark in the same coordinate system at every width.
 const seal=document.createElementNS(map.namespaceURI,'g');
 seal.setAttribute('class','trip-stamp');
 seal.setAttribute('transform','translate(435 -28) rotate(12)');
 for(const [y,size,label] of [[-23,13,T("PRIVATE")],[5,15,journalDate(i?.dateLabel).stamp],[31,10,'MYLIFEBOOK']]){
  const mark=document.createElementNS(map.namespaceURI,'text');
  mark.setAttribute('y',y);mark.setAttribute('font-size',Math.min(size,124/Math.max(1,label.length)));
  mark.textContent=label;seal.append(mark)
 }
 map.append(seal);
 const route=div('trip-route',map);
 route.setAttribute('aria-hidden','true');
 return div('trip-left',div('trip-legend',el('span','',st.title||T("My Life")),el('b','','NO. '+String(num).padStart(2,'0'))),polaroid,route)
}
function binding(){
 const rings=div('trip-rings',...Array.from({length:9},()=>el('i')));
 rings.setAttribute('aria-hidden','true');return rings
}
function spreadBook(left,right){return div('journal',left,binding(),right)}
let journalID;
function journal(featured){
 const pages=visible;
 let pos=pages.findIndex(i=>i.id===journalID);
 if(pos<0)pos=pages.indexOf(featured);
 const chapters=new Set(pages.filter(i=>i.inBook).map(i=>i.chapter)).size;
 const photos=pages.filter(i=>i.mime?.startsWith('image/')).length;
 const shell=div('journal-shell');
 function show(){
  const i=pages[pos],num=pages.length-pos;journalID=i.id;
  const [headline,body]=journalText(i),date=journalDate(i.dateLabel);
  const detail=btn(T("Read more"),()=>editor(i),'ghost');
  const lines=div('trip-lines',brief(body,800));lines.dir='auto';
  const ticket=div('trip-ticket',
    btn('',()=>go('all',{journal:true}),'trip-stat'),btn('',()=>rpc('readBook'),'trip-stat'),
    btn('',()=>go('all',{attachments:true}),'trip-stat'),btn(T("Open\nbook"),()=>rpc('readBook'),'trip-stub'));
  [[pages.length,T("Memories")],[chapters,T("Chapters")],[photos,T("Photos")]].forEach(([n,label],j)=>{
   ticket.children[j].append(el('b','',String(n)),n===1&&L.lang==='en'?T(['@memory-single','Chapter','@photo-single'][j]):label)
  });
  const right=div('trip-right',div('trip-calendar',date.date),h(headline),lines,
   div('trip-by',detail,st.author?el('span','','— '+st.author):null),ticket);
  right.querySelector('h2').dir='auto';
  const prev=ghost(T("← Previous"),()=>turn(1)),next=ghost(T("Next →"),()=>turn(-1));
  function turn(step){
   pos+=step;show();
   const controls=shell.querySelectorAll('.trip-turn button');
   const preferred=controls[step===1?0:1];(preferred.disabled?controls[step===1?1:0]:preferred).focus({preventScroll:true})
  }
  prev.disabled=pos===pages.length-1;next.disabled=pos===0;
  const count=div('trip-counter',num+'　/　'+pages.length);
  count.setAttribute('aria-live','polite');
  shell.replaceChildren(spreadBook(journalLeft(i,num),right),
   div('trip-bottom',div('trip-turn',prev,count,next),row(importButton(),light(T("All memories"),()=>go('all')))))
 }
 show();return shell
}
function first(){
 const sample=T("When I was little, Dad and I floated paper boats down the street every time it rained.");
 const field=area(T("Start with one small detail you remember."),'',4);field.className='big';
 const prose=div('prose',sample),preview=div('book',prose,div('foot'));
 const flag=preview.querySelector('.foot');flag.textContent=T("Example · Not saved");
 let delay;
 field.oninput=()=>{
  clearTimeout(delay);
  const value=field.value.trim();
  prose.textContent=value||sample;flag.textContent=value?T("Your first page · Not saved"):T("Example · Not saved");
  if(value)delay=setTimeout(async()=>{
   if(!field.isConnected||field.value.trim()!==value)return;
   try{
    const r=await rpc('sample',{texts:[value]});
    if(field.value.trim()!==value)return;
    if(r.page)prose.textContent=r.page;
    flag.textContent=r.chapter?L.label(r.chapter)+' · '+L.label(r.section)+T(" / Not saved"):T("No chapter yet · Not saved")
   }catch(e){/* Live preview is optional. Saving always checks the original text. */}
  },480)
 };
 view.append(spreadBook(journalLeft(null,1),div('trip-right trip-empty',
  div('trip-calendar',T("MY LIFEBOOK　 /　PAGE ONE")),h(T("What’s your earliest memory?")),field,
 row(btn(T("Save this page"),async()=>{
   if(!field.value.trim())throw new Error(T("Write your own memory first. The example won’t be saved."));
   const r=await rpc('save',{text:field.value});await reload('home',r.duplicate?T("Already in your archive."):T("Saved on this device."))
 }),importButton()),sm(T("In a connected chat, end a message with -t to keep it. Import private files directly here.")))),preview,
  card(h(T("Start anywhere")),p(T("Save a moment in your own words. When you have two memories about the same thing, compare what mattered to you then and now."))))
}
function askDaily(q){
 const container=stack();modal(T("Question of the day"),container);
 answerPanel(container,q.prompt,q.options.map(a=>a.text),async(text,reason)=>{
  const result=await rpc('answer',{id:q.id,text,reason});question=null;
  if(result.status==='pending')await rpc('confirm',{id:result.id});
  await reload('home',T("Answer saved to your private archive."))
 },async()=>{await rpc('skip',{id:q.id});question=null;await reload('home',T("Skipped. No answer was saved."))})
}
function home(){
 const answered=new Set(items.flatMap(i=>i.related));
 const candidate=visible.find(i=>i.inBook&&!i.related.length&&!sessionSkip.has(i.id)&&!answered.has(i.id));
 const featured=visible[0];
 if(!items.length&&st.enabled)first();
 else if(featured){
 const rel=st.pairs[0];
 view.append(journal(featured),
 grid(card(accent(T("How I’ve changed")),h(rel?T("Two decisions about ")+rel.topic+T("@decision-end"):T("What mattered to you then?")),
 rel?div('quote',brief(byID.get(rel.left).text,72)):p(T("Add the reason behind a decision, then compare it with another moment in your life.")),
 light(rel?T("Compare the originals"):T("Choose two memories"),()=>go('changes'))),
 card(accent(T("Last 7 days")),h(T("New memories · ")+st.week.length+(L.lang.startsWith('zh')?T(" memories"):'')),p(st.anniversary.length?T("On this day · ")+singular(st.anniversary.length," memories from earlier years."," memory from a previous year."):T("See what you’ve saved recently and revisit the same day in years past.")),light(T("View highlights"),()=>go('recap')))))
 }else view.append(empty(T("Private archive · ")+singular(items.length," entries"," entry"),T("Memories marked as private stay off this page."),light(T("Open private archive"),()=>go('all'))));
 if(question&&st.enabled)view.append(card(accent(T("Question of the day")),h(question.prompt),row(btn(T("Answer"),()=>askDaily(question)),ghost(T("Skip"),async()=>{await rpc('skip',{id:question.id});question=null;go('home')}))));
 if(candidate&&st.enabled)view.append(card(accent(T("Add a detail to this memory")),h3(candidate.prompt),sm(brief(candidate.text,110)),
 row(light(T("Tell me more"),()=>follow(candidate)),ghost(T("Another memory"),()=>{sessionSkip.add(candidate.id);go('home')}))));
 view.append(card(spread(h(T("About me")),light(T("My profile"),()=>go('profile'))),row(light(T("Skills"),()=>go('skills')),light(T("Make a social card"),()=>go('social')),light(T("Create a résumé"),()=>go('resume')))));
 if(st.letters.some(l=>l.body))view.append(light(T("A letter from your past self is ready →"),()=>go('letters')))
}
function all(opts={}){
 const q=input(T("Search words, people, reasons or #ID")),list=stack();
 const filter=choose([T("All"),T("Favorites"),T("With reasons"),T("Private only"),T("Attachments"),T("In my book"),T("Follow-up answers"),T("Confirmed questions")]);
 if(opts.attachments||opts.journal){
  const choice=el('option','',opts.journal?T("Journal entries"):T("Journal photos"));
  filter.append(choice);choice.selected=true
 }
 const paint=()=>{
  const word=q.value.toLowerCase().trim();
  const source=filter.selectedIndex===8?visible:items;
  const out=source.filter(i=>[true,i.star,i.why,i.hidden,i.mime,i.inBook,i.related.length,i.quiz,
   opts.journal||i.mime?.startsWith('image/')][filter.selectedIndex])
   .filter(i=>word.startsWith('#')?'#'+i.id===word:[i.text,i.draft,i.origin,i.why,i.dateLabel,i.topic,i.chapter,...i.persons].join(' ').toLowerCase().includes(word));
  list.replaceChildren(sm(T("Results · ")+out.length+(filter.selectedIndex===8?T("@results-end"):T(" · Includes private entries."))),out.length?directory(out):p(T("No matches.")))
 };
 q.oninput=paint;filter.onchange=paint;view.append(grid(q,filter),list);paint()
}
function timeline(){
 if(!visible.length){view.append(directory([]));return}
 const years=Object.keys(st.years).sort().reverse(),list=stack(),strip=div('strip');
 const unknown=visible.filter(i=>!i.year);
 function show(y){
  const ids=y===T("Date unknown")?unknown:find(st.years[y]);
  list.replaceChildren(spread(h(y+(y===T("Date unknown")?'':T("@year-unit"))),sm(singular(ids.length," memories"," memory"))),directory(ids));
  for(const b of strip.children)b.classList.toggle('on',b.textContent===y)
 }
 if(unknown.length)years.push(T("Date unknown"));
 for(const y of years)strip.append(light(y,()=>show(y)));
 view.append(note(T("Memories are grouped by the year they happened. If you only mentioned an age, add the year in View or edit.")),strip,list);
 show(years[0])
}
function people(){
 const m=group(visible,i=>i.persons),names=Array.from(m.keys()).sort((a,b)=>m.get(b).length-m.get(a).length);
 if(!names.length){view.append(empty(T("Who do you want to remember?"),T("Try writing “Dad and I…” or add names to a memory."),addButton(),light(T("Browse memories"),()=>go('all'))));return}
 const list=stack(),strip=div('strip'),filter=input(T("Find a person or nickname"));
 function show(name){
  const rows=m.get(name).slice().sort((a,b)=>(b.year||'').localeCompare(a.year||''));
  const other=Array.from(group(rows,i=>i.persons).keys()).filter(n=>n!==name);
  list.replaceChildren(spread(h(T("Me and ")+name),light(T("Make a book"),()=>go('export',{pick:rows,title:T("Me and ")+name}))),
   sm(T("Results · ")+rows.length+(L.lang==='en'?'. ':T(" memories. "))+(other.length?T("Also mentioned · ")+other.join(separator()):'')),directory(rows));
  for(const b of strip.children)b.classList.toggle('on',b.textContent===name)
 }
 function paint(){
  const out=names.filter(n=>n.toLowerCase().includes(filter.value.trim().toLowerCase()));
  strip.replaceChildren(...out.map(n=>light(n,()=>show(n))));
  if(out.length)show(out[0]);else list.replaceChildren(sm(T("No one matches that search.")))
 }
 filter.oninput=paint;
 view.append(sm(T("Two people can share a name. Edit their tags to tell them apart.")),filter,strip,list);paint()
}
function compare(a,b,label=T("Two memories"),question=T("Looking back, what mattered most each time?")){
 if(!a||!b||a.id===b.id)throw new Error(T("Choose two different memories."));
 const box=stack(),record=i=>card(accent(dateOf(i)),div('quote',i.text),i.why?note(T("Reason · ")+i.why):sm(T("You didn’t record a reason.")));
 const answers=items.filter(i=>i.related.includes(a.id)&&i.related.includes(b.id));
 modal(label,grid(record(a),record(b)),...answers.map(i=>note(T("My thoughts · ")+i.text)),box);
 answerPanel(box,question,[T("I changed my mind"),T("The circumstances were different"),T("Some things stayed the same"),T("I’m not sure yet")],async(text,reason)=>{
  await rpc('save',{text:T("Looking at both memories, I’d say “")+text+endQuote()+(reason?T("@choice-reason")+reason+endQuote():''),reason,related:[a.id,b.id],hidden:true});
  await reload('changes',T("Your reflection is linked to both originals. Neither was changed."))
 },close);
 box.append(sm(T("This answer stays in your archive. Deleting either memory also deletes the linked answer.")))
}
function changes(){
 const existing=items.filter(i=>i.related.length===2);
 if(existing.length)view.append(more(T("My comparisons · ")+existing.length,directory(existing)));
 const chooseFrom=visible.filter(i=>!i.related.length);
 if(chooseFrom.length<2){
  view.append(empty(T("Would you make the same choice today?"),T("Save two memories to compare your reasons. You might start with a move, a job, a family moment or a difficult decision."),addButton(),importButton()));return
 }
 const choices=chooseFrom.map(i=>[i.id,dateOf(i)+' · '+brief(i.text,42)]);
 const a=choose(choices),b=choose(choices);b.selectedIndex=1;
 view.append(card(h(T("Choose your own pair")),grid(field(T("First memory"),a),field(T("Second memory"),b)),row(btn(T("Compare"),()=>compare(byID.get(+a.value),byID.get(+b.value))))));
 if(st.pairs.length){
 view.append(h(T("Memories with something in common")),sm(T("These are your own words. You decide what changed.")),
 page(st.pairs,pair=>{
 const left=byID.get(pair.left),right=byID.get(pair.right);
 const part=i=>stack(accent(dateOf(i)),div('prose',brief(i.text,125)),i.why?note(brief(i.why,86)):null);
 return card(spread(h3(pair.topic),light(T("Look back"),()=>compare(left,right,pair.topic,pair.question))),grid(part(left),part(right)))
 }))
 }
}
function recap(){
 const tabs=div('strip'),list=stack(),years=Object.keys(st.years).sort().reverse();
 const options=[T("Added this week"),T("On this day"),...years];
 function show(option){
  const weekly=option===options[0],anniversary=option===options[1];
  const rows=find(weekly?st.week:anniversary?st.anniversary:st.years[option]);
  for(const b of tabs.children)b.classList.toggle('on',b.textContent===option);
  if(!rows.length){list.replaceChildren(empty(T("No memories for this period"),weekly?T("Upgrading won’t make older entries count as new this week."):T("Only memories with a specific date appear here."),addButton()));return}
  const title=weekly?T("My week"):anniversary?T("On this day"):option+T(" in review");
  const themes=Array.from(group(rows,i=>[i.topic])).sort((a,b)=>b[1].length-a[1].length).slice(0,4);
  const who=Array.from(group(rows,i=>i.persons).keys()).slice(0,10);
  const reasons=rows.filter(i=>i.why);
  const out=[div('hero',accent(weekly?T("Date added"):T("Date of event")),h(title),p(T("Results · ")+singular(rows.length," memories · Favorites · "," memory · Favorites · ")+rows.filter(i=>i.star).length+T(" · With reasons · ")+reasons.length+T("@summary-end")),
    p(themes.map(([n,v])=>n+' '+v.length).join('　')),who.length?p(T("People mentioned · ")+who.join(separator())):null,
    row(light(T("Make a book"),()=>go('export',{pick:rows,title}))))];
  if(reasons.length)out.push(more(T("Why I made these choices"),...reasons.slice(0,20).map(i=>div('note',brief(i.why,220),ghost(T("View original"),()=>editor(i))))));
  list.replaceChildren(...out,directory(rows))
 }
 for(const option of options)tabs.append(light(option,()=>show(option)));view.append(tabs,list);
 show(st.week.length?options[0]:st.anniversary.length?options[1]:years[0]||options[0])
}
function letters(){
 const date=input();date.type='date';date.min=st.today;
 const text=area(T("What do you want your future self to remember?"),'',5,20000);
 view.append(card(h(T("Write a letter to yourself")),field(T("When would you like to open it?"),date),text,
 sm(T("Stays on this device, outside your book. You can read it here on the date you choose. The text is hidden until then, but it isn’t encrypted.")),
 row(btn(T("Save for that day"),async()=>{
  await rpc('letter',{due:date.value,text:text.value});await reload('letters',T("Saved to your local mailbox."))
 }))));
 for(const l of st.letters)view.append(card(spread(h3(l.due),tag(l.body?T("Ready to open"):T("Not yet due"))),l.body?more(T("Open letter"),div('prose',l.body)):null,
 row(ghost(T("Delete"),e=>verify(e.target.parentNode,T("Delete permanently? This can’t be undone."),async()=>{await rpc('removeLetter',{id:l.id});await reload('letters',T("Letter deleted."))})))))
}
function selectable(arr,label,initial=[],limit=60){
 const picks=new Set(initial),list=stack(),count=accent(''),search=input(T("Search these entries")),head=row();
 function update(){count.textContent=T("Selected · ")+picks.size+' / '+arr.length}
 function paint(){
  const q=search.value.trim().toLowerCase();
  const rows=q?arr.filter(i=>label(i).join(' ').toLowerCase().includes(q)):arr;
  list.replaceChildren(rows.length?page(rows,i=>{
    const [title,body]=label(i),box=el('input');box.type='checkbox';box.checked=picks.has(i);
    box.onchange=()=>{if(box.checked)picks.add(i);else picks.delete(i);update()};
    return el('label','checkbox',box,div('',accent(title),el('span','text',body)))
  },limit):sm(T("No matching entries.")));update()
 }
 search.oninput=paint;
 head.append(count,ghost(T("Clear selection"),()=>{picks.clear();paint()}));paint();
 return {head,search,list,rows:()=>[...picks],add:(filter)=>{for(const item of arr)if(filter(item))picks.add(item);paint()}}
}
function imports(){
 const prior=stack();
 for(const batch of st.batches){
  const bar=card(spread(h3(batch.added+'　·　'+singular(batch.count," entries"," entry")),row(light(T("View batch"),()=>modal(T("Imported entries"),directory(items.filter(i=>i.batch===batch.batch)))),
  btn(T("Undo import"),()=>verify(bar,T("Remove everything added by this import, including edits, attachments and linked answers? Earlier records will stay intact."),async()=>{
   const r=await rpc('undo',{batch:batch.batch});await reload('import',T("Import undone. Entries removed · ")+r.removed+T("@results-end"))
  }),'warn'))));prior.append(bar)
 }
 view.append(div('hero',h(T("Bring in your writing")),p(T("Choose a file on this device. Review the original words and select what to keep. The file stays out of your chat.")),
 row(light(T("Choose a file"),async()=>{
  if(!st.enabled)throw new Error(T("Resume capture in Settings first."));
  const out=await rpc('pick');if(!out.cancelled)preview(out)
 }))),card(h3(T("What can I import?")),
 p(T("Chats · A ChatGPT or Claude conversations.json file or the ZIP that contains it.")),
 p(T("Writing and journals · TXT, Markdown, DOCX or a PDF with selectable text. Convert scans to text first.")),
 p(T("Your posts · JSON or JSONL with text or content fields.")),
 sm(T("One file at a time, up to 32 MB. Review up to 5,000 entries or 4 MiB of text. Only text is imported. Check authors, quotes, reposts and dates."))),
 h(T("Import history")),st.batches.length?prior:sm(T("You can undo a whole import here.")))
}
function preview({items:rows,skipped}){
 if(!rows.length){modal(T("Nothing to import"),p(T("Skipped · ")+skipped+T(" entries. These may be duplicates, deleted items, someone else’s words, messages marked -n or entries without readable text.")));return}
 const sel=selectable(rows,i=>[[L.origin(i.origin),i.source_date,L.label(i.warning)].filter(Boolean).join('　·　'),i.text],rows.filter(i=>i.selected));
 const [line,ack]=check(T("I wrote the selected text and checked quotes, reposts and personal details."));
 const save=btn(T("Import selected"),async()=>{
  const picked=sel.rows();if(!picked.length||!ack.checked)throw new Error(T("Select entries and confirm you wrote them."));
  const r=await rpc('import',{items:picked.map(i=>({text:i.text,origin:i.origin,source_date:i.source_date||'',selected:true}))});
  await reload('home',T("@batch-added")+r.inserted+T(" · Skipped · ")+r.skipped+T(". You can undo this in Import."))
 });
 const sample=stack();
 sel.head.append(ghost(T("Select entries identified as mine"),()=>sel.add(i=>i.selected)),light(T("Preview first page"),async()=>{
   const picked=sel.rows();if(!picked.length)throw new Error(T("Select something you wrote first."));
   const result=await rpc('sample',{texts:picked.slice(0,150).map(i=>i.text)});
   sample.replaceChildren(result.page?card(accent(L.label(result.chapter)+' · '+L.label(result.section)+T(" / Preview only")),
     div('prose',result.page),sm(T("Previewing up to 150 selected entries. After import, they’ll be organized alongside your other memories."))):note(T("These entries don’t fit a chapter yet. You can still search for them in your archive after import.")));
   sample.scrollIntoView({block:'nearest'})
 }));
 sel.list.addEventListener('change',()=>sample.replaceChildren());
 sel.head.addEventListener('click',()=>sample.replaceChildren());
 modal(T("Review original text"),sm(T("@preview-skipped")+skipped+T(". Select entries with unknown authors yourself. Dates refer to the source records.")),sel.search,sel.head,
 sample,sel.list,div('sticky',line,row(save,ghost(T("Cancel edit"),close))))
}
function exportPage(opts={}){
 if(!visible.length){view.append(empty(T("Save a story first"),T("Choose memories for a separate book. Private-only entries are excluded."),addButton()));return}
 const title=input(T("My Story"),opts.title||T("My Story"),48);
 const style=choose([T("Original wording"),T("Chronological"),T("For family"),T("Compare over time")].map((label,i)=>[styleKeys[i],label]));
 const [hide,hideBox]=check(T("Mask recognizable personal details"),true),[media,mediaBox]=check(T("Include attachments from selected memories"));
 const sel=selectable(visible,i=>[titleOf(i)+(i.mime?T(" · Attachment"):''),copy(i)],opts.pick||[]);
 const goCheck=btn(T("Review and preview"),async()=>{
  const rows=sel.rows();if(!rows.length)throw new Error(T("Select the memories to include."));
  const args={title:title.value.trim()||T("My Story"),style:style.value,ids:rows.map(i=>i.id),media:mediaBox.checked,redact:hideBox.checked};
  const scan=await rpc('scan',args);
  if(!scan.stamp)throw new Error(T("Couldn’t check this copy."));
  const [line,ok]=check(T("I checked the title, selected text and attachments. This copy is ready to save."));
  const list=page(scan.preview.items,i=>card(sm(i.date||T("Undated")),div('quote',i.text),args.media&&byID.get(i.id)?.mime?light(T("Check attachment"),async e=>{
   const v=await rpc('getMedia',{id:i.id});e.target.replaceWith(mediaNode(v))
  }):null));
  modal(T("Review before saving"),h(scan.preview.title),p(style.selectedOptions[0].textContent+' · '+singular(rows.length," memories · "," memory · ")+singular(scan.mediaCount," attachments"," attachment")),
   note(T("Potentially sensitive passages · ")+scan.total+T(". ")+(args.redact?T("The preview shows masked text. "):T("Masking is off. "))+T("Check images and audio yourself. Their contents aren’t masked automatically.")),
   scan.total?more(T("Show potential privacy issues (up to 100)"),...scan.issues.map(s=>sm((s.id?'#'+s.id:T("Cover"))+' · '+s.kind+'　'+s.value))):null,
   list,div('sticky',line,row(btn(T("Save offline book"),async()=>{
     if(!ok.checked)throw new Error(T("Confirm that you reviewed the copy first."));
     const out=await rpc('export',{...args,stamp:scan.stamp});if(out.saved){close();tell(T("Saved locally. Open it in a browser to print or save as PDF."))}
   }),light(T("Back to editing"),close))))
 });
 view.append(card(grid(field(T("Book title"),title),field(T("Story order"),style)),row(hide,media),
 sm(T("Entries follow the order you select them. Deselect and select again to reorder. Chronological uses dates you confirmed. Compare groups memories in pairs. Private-only entries and quiz answers stay out.")),
 sel.search,spread(sel.head,goCheck)),sel.list,light(T("Review selection"),()=>goCheck.click()))
}
function settings(){
 const daily=choose([['0',T("Off")],['1',T("Up to one a day")],['2',T("Up to two a day")]],String(st.daily));
 const title=input(T("My Life"),st.title,24),author=input(T("Leave blank to stay anonymous"),st.author,14);
 const mark=st.enabled?T("Pause capture"):T("Resume capture");
 view.append(card(spread(h(T("Local capture")),btn(mark,async()=>{await rpc(st.enabled?'pause':'resume');await reload('settings',T("Settings updated."))})),
 sm(T("Pausing also disables -t, writing, imports and new answers. You can still read, search and delete."))),
 card(h(T("Question of the day")),p(T("When enabled, questions appear when you open or refresh your journal, at least four hours apart. They won’t interrupt your AI chats.")),daily,
 row(btn(T("Save frequency"),async()=>{await rpc('daily',{n:+daily.value});await reload('home',daily.value==='0'?T("Questions off."):T("Questions on. Check your journal when the next question is due."),true)}),
 light(T("Review suggestions"),async()=>{
   const list=await rpc('review');
   const decide=async(op,id)=>{await rpc(op,{id});await reload('settings',T("Done."))};
   modal(T("Waiting for my review"),list.candidates.length?page(list.candidates,i=>card(p(i.statement),
      row(btn(T("Approve"),()=>decide('confirm',i.id)),light(T("Dismiss"),()=>decide('dismiss',i.id))))):sm(T("Nothing to review. Dismissing a suggestion doesn’t delete it.")))
 }))),
 card(h(T("Book cover")),grid(field(T("Book title"),title),field(T("Author"),author)),
 row(btn(T("Update cover"),async()=>{await rpc('cover',{title:title.value,author:author.value});await reload('settings',T("Cover updated."))}),
 light(T("Rebuild book"),async()=>{await rpc('card');await reload('settings',T("Rebuilt your book from the local archive."))}))),
 note(T("Your book and archive are stored on this computer without a separate password. Protect your device, backups and exported copies. Save changes before closing.")),
 more(T("Shortcuts"),p(T("In connected chats, append -t to remember or -n to skip. Your chat provider still receives the message. Supported sites and Codex-Tab.command can complete -t with Tab. In a regular terminal, Tab may send the message.")),
 p(T("Open Recall.command or the extension to search locally. Keep private searches out of your chat."))))
}
const personal = window.createPersonalPages({el,div,row,stack,card,grid,spread,sm,note,tag,accent,h,h3,p,brief,more,btn,light,ghost,
 field,input,area,check,choose,close,modal,verify,empty,tell,error,view,rpc,go,lookup:id=>byID.get(id)});
let paths;
function refreshLabels(){
 paths=[
 ['home',T("My journal"),home],['all',T("All memories"),all],['timeline',T("Timeline"),timeline],['people',T("People"),people],
 ['changes',T("How I’ve changed"),changes],['recap',T("Highlights"),recap],['export',T("Create a book"),exportPage],['letters',T("Letters to myself"),letters],
 ['profile',T("My profile"),personal.profile],['skills',T("Skills"),personal.skills],
 ['social',T("Social card"),personal.social],['resume',T("Résumé"),personal.resume],
 ['import',T("Import"),imports],['settings',T("Settings"),settings]];
 $('nav').replaceChildren();$('quick').replaceChildren();
for(const [index,[id,name]] of paths.entries()){
 if([0,2,6,8,12].includes(index))$('nav').append(div('group',({0:T("Start"),2:T("Review"),6:T("Create"),8:T("About me"),12:T("Manage")})[index]));
 const b=btn('',()=>go(id));b.append(el('small','',String(index+1).padStart(2,'0')),name);b.dataset.route=id;$('nav').append(b)
}
for(const [id,label] of [['home',T("@my-journal")],['timeline',T("Timeline")],['people',T("People")],['profile',T("Profile")]]){
 const jump=btn(label,()=>go(id));jump.dataset.jump=id;$('quick').append(jump)
}
 $('brand').ariaLabel='Tecillas mylifebook · '+T(T("@my-journal"));
 $('nav').ariaLabel=T('All pages');$('quick').ariaLabel=T('Quick links');
 $('drawer').querySelector('summary').textContent=T('Menu');
 $('new').textContent='＋ '+T(T("Write a memory"));
 $('refresh').textContent=T('Refresh');picker.value=st?.languagePreference||'auto';
 followAI.textContent=L.follow()+' · '+L.lang.toUpperCase();
 picker.title=T('Language')+' · '+(L.languages.find(([code])=>code===L.lang)[1]);
 picker.setAttribute('aria-label',T('Language'));
 document.title='Tecillas mylifebook · '+paths[0][1]
}
function go(route,opts={}){
 dirty=false;
 if(!st)return;
 $('drawer').open=false;
 document.body.dataset.place=route;
 for(const button of $('quick').children){
  if(button.dataset.jump===route)button.setAttribute('aria-current','page');
  else button.removeAttribute('aria-current')
 }
 current=route;const idx=paths.findIndex(x=>x[0]===route),[,title,fn]=paths[idx];
 $('title').textContent=title;$('kicker').textContent='MY LIFEBOOK　 /　'+String(idx+1).padStart(2,'0');
 for(const entry of $('nav').querySelectorAll('button')){if(entry.dataset.route===route){entry.setAttribute('aria-current','page');}else entry.removeAttribute('aria-current')}
 $('commands').replaceChildren(...(route==='home'?[importButton()]:[]),light(T("Open book ↗"),()=>rpc('readBook')));
 $('mode').textContent=st.enabled?T("● On this device"):T("○ Capture paused");
 view.replaceChildren();
 if(!st.enabled)view.append(spread(note(T("Capture is paused. You can still read your entries.")),light(T("Resume capture"),async()=>{await rpc('resume');await reload(current,T("Capture resumed."))})));
 fn(opts);
 window.scrollTo(0,0)
}
async function refresh(offer=false){
 const state=await rpc('state');
 if(!state.items)throw new Error(T("Your archive isn’t ready. Run Install.command again."));
 L.set(state.language);refreshLabels();
 // Only generated metadata is localized. The editable text, names and attachment data stay intact.
 const names=new Set(state.items.flatMap(i=>i.people||[]));
 state.pairs=state.pairs.map(p=>({...p,topic:names.has(p.topic)?p.topic:L.label(p.topic),question:L.label(p.question)}));
 st=state;items=st.items.slice().reverse().map(i=>({...i,
  chapter:L.label(i.chapter),topic:L.label(i.topic),origin:L.origin(i.origin),dateLabel:L.label(i.dateLabel),
  prompt:L.label(i.prompt),options:i.options.map(L.label),persons:i.people?.length?i.persons:i.persons.map(L.label)
 }));visible=items.filter(i=>!i.hidden&&!i.quiz);
 byID=new Map(items.map(i=>[i.id,i]));
 if(!st.enabled||!st.daily)question=null;
 else if(offer)question=(await rpc('offer')).question
}
async function reload(route,message,offer=false){await refresh(offer);close();go(route);if(message)tell(message)}
const picker=$('language');
const followAI=new Option('Follow AI','auto');
picker.append(followAI);
for(const [code,name] of L.languages){
 const option=new Option(name,code);option.lang=code;option.dir='auto';picker.append(option)
}
refreshLabels();
let dirty=false;
view.addEventListener('input',()=>{dirty=true});
picker.onchange=()=>{
 const language=picker.value;picker.value=st?.languagePreference||'auto';
 if(busy||dlg.open||!st||language===st.languagePreference)return;
 async function apply(){
  close();picker.disabled=true;busy++;
  try{
   await rpc('language',{language});
   await refresh();go(current)
  }catch(e){error(e)}
  finally{busy--;picker.disabled=false;picker.value=st?.languagePreference||'auto'}
 }
 if(dirty)modal(T('Language'),p(T("Switching languages will discard unsaved edits on this page. Continue?")),row(btn(T("Confirm"),apply),light(T("Cancel edit"),close)));
 else apply()
};
$('brand').onclick=()=>{if(!busy)go('home')};
document.addEventListener('click',e=>{if(!$('drawer').contains(e.target))$('drawer').open=false});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('drawer').open){$('drawer').open=false;$('drawer').querySelector('summary').focus()}});
$('new').onclick=()=>{if(st&&!busy)editor()};
$('refresh').onclick=()=>{if(!busy)reload(current,T("Refreshed."),true).catch(error)};
window.addEventListener('keydown',e=>{if(e.metaKey&&e.key==='n'&&st&&!dlg.open){e.preventDefault();editor()}});
reload('home','',true).catch(e=>view.replaceChildren(empty(T("Couldn’t open your journal"),e.message,light(T("Try again"),()=>reload('home','',true)))));
})();
