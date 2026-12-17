"use strict";
(() => {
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
function error(e){tell(e.message||'未能完成，请重试。')}
function rpc(op,fields={}){
 return new Promise((resolve,reject)=>{
  if(!window.webkit?.messageHandlers?.tecillas)return reject(new Error('请在 Mac 上双击 Studio.command 打开书房。'));
  const token=++serial;
  pending.set(token,{resolve,reject});
  try{window.webkit.messageHandlers.tecillas.postMessage({token,request:{op,...fields}})}
  catch(e){pending.delete(token);reject(new Error('请缩小资料后再试。'))}
 })
}
window.tecillasReply=(token,result)=>{
 const job=pending.get(token);if(!job)return;
 pending.delete(token);
 if(!result||result.error)job.reject(new Error(result?.error||'未收到本机回复。'));else job.resolve(result)
};
function btn(text,fn,cls=''){
 const b=el('button',cls,text);b.type='button';
 b.onclick=async e=>{
  if(b.disabled||busy)return;
  try{
   const task=fn(e);
   if(task&&task.then){busy++;b.disabled=true;const msg=setTimeout(()=>tell('正在本机处理，请稍候…'),1200);
    try{await task}finally{clearTimeout(msg);busy--;b.disabled=false}}
  }catch(e){error(e)}
 };return b
}
const light=(t,f)=>btn(t,f,'light'),ghost=(t,f)=>btn(t,f,'ghost');
function field(title,control){return el('label','field',title,control)}
function input(hint='',value='',max=240){
 const t=el('input');t.type='text';t.value=value;t.placeholder=hint;t.maxLength=max;t.autocomplete='off';t.spellcheck=false;return t
}
function area(hint,txt='',lines=4,max=65536){
 const t=el('textarea');t.rows=lines;t.placeholder=hint;t.value=txt;t.maxLength=max;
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
 const head=spread(h(title),ghost('关闭 ×',close));inside.replaceChildren(head,...parts.filter(Boolean));
 if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
dlg.oncancel=e=>{e.preventDefault();close()};
function verify(parent,label,fn){
 const box=div('note',p(label),row(btn('确认操作',fn,'danger'),ghost('算了',()=>box.remove())));
 parent.append(box);box.scrollIntoView({block:'nearest'})
}
function empty(title,body,...buttons){return div('empty',h(title),p(body),row(...buttons))}
const addButton=()=>btn('写一段回忆',()=>editor()),importButton=()=>light('导入资料',()=>go('import'));
const find=ids=>ids.map(id=>byID.get(id)).filter(Boolean);
const dateOf=i=>i.dateLabel||'时间待补';
const titleOf=i=>[dateOf(i),i.chapter].join('　·　');
function group(arr,fn){
 const m=new Map();for(const i of arr)for(const n of fn(i)){if(!m.has(n))m.set(n,[]);m.get(n).push(i)}return m
}
function page(items,render,limit=18){
 let n=0;const list=stack(),next=light('查看更多',append);
 function append(){
  next.remove();list.append(...items.slice(n,n+limit).map(render));n+=limit;if(n<items.length)list.append(next)
 }
 append();return list
}
function chips(i){
 return row(tag(i.chapter),i.star?accent('★ 重要'):null,...i.persons.map(tag),i.hidden?accent('仅存档'):null,
 i.quiz?accent('已确认答题'):null,i.mime?accent(i.mime.startsWith('image')?'有照片':'有原声'):null)
}
function story(i){
 return div('card mini',spread(chips(i),sm(dateOf(i))),div('prose',brief(copy(i),245)),
  i.why?note('当时的理由　'+brief(i.why)):null,
  spread(sm(i.origin+'　·　'+(i.inBook?'入书素材':'留在档案')),row(
  !i.hidden&&!i.quiz&&!i.related.length?ghost('补一句',()=>follow(i)):null,light('查看 / 编辑',()=>editor(i)))))
}
function directory(arr){return arr.length?page(arr,story):empty('这里还没有回忆','写一段自己的经历，或从本机选择旧资料。',addButton(),importButton())}
function mediaNode(v){const node=el(v.mime.startsWith('image/')?'img':'audio','media');
 if(node.tagName==='AUDIO'){node.controls=true;node.preload='none'}else node.alt='本机照片';
 node.src='data:'+v.mime+';base64,'+v.data;return node
}
function editor(i){
 const existing=!!i,body=area('记得最清楚的是哪一幕？',i?copy(i):'',5,existing?16777216:65536);
 const when=input('如 2008 或 2008-06-18',i?.when||'',10),persons=input('用逗号分开',i?.people.join('，')||'');
 const reason=area('是什么让你做了这个决定？',i?.reason||'',2,4000);
 const [hide,hidden]=check('只存档，不入书或导出',!!i?.hidden),[important,star]=check('★ 重要',!!i?.star);
 const attachment=stack(),preview=div('prose'),actions=row();let asset;
 const update=()=>{preview.textContent=body.value.trim()||'写下几句话，就能预览这一页。'};body.oninput=update;update();
 function show(v){attachment.replaceChildren(mediaNode(v),ghost('移除附件',()=>{asset=null;attachment.replaceChildren()}))}
 if(i?.mime)attachment.append(light(i.mime.startsWith('image')?'查看照片':'播放原声',async()=>show(await rpc('getMedia',{id:i.id}))));
 async function pick(){
  const v=await rpc('pickMedia');if(v.cancelled)return;asset=v;show(v);
  if(v.date&&!when.value)attachment.append(light('使用拍摄日期 '+v.date,()=>{when.value=v.date}))
 }
 const save=btn(existing?'保存修改':'确认保存',async()=>{
  const payload={when:when.value.trim(),people:persons.value.split(/[,，、\n]/).map(s=>s.trim()).filter(Boolean),reason:reason.value.trim(),hidden:hidden.checked,star:star.checked};
  if(asset!==undefined)payload.attachment=asset;
  if(existing){payload.id=i.id;payload.draft=body.value.trim()===i.text.trim()?'':body.value.trim()}
  else payload.text=body.value;
  if(!body.value.trim())throw new Error('请先写下一段话。');
  const r=await rpc(existing?'edit':'save',payload);
  if(r.duplicate){tell('原话已保存过。请在「所有回忆」找到原条目后编辑。');return}
  await refresh();const a=byID.get(r.id);close();go(existing?current:'home');
  tell(a?.inBook?'已保存，编入「'+a.chapter+'」。':'已保存到私人档案。')
 });
 actions.append(save,light('取消',close));
 if(i)actions.append(btn('删除这段',()=>verify(inside,'删除原话、关联回答和附件，并更新本机自传。已另存的副本不会改变。确定删除吗？',async()=>{
    await rpc('delete',{id:i.id});await reload('all','已删除并更新自传。')}),'warn'));
 const related=i?[...find(i.related),...items.filter(x=>x.related.includes(i.id))]:[];
 const src=i?[i.origin,'原记录 '+(i.source_date||'未知'),'入档 '+(i.added||'未知'),'#'+i.id].join('　·　'):'';
 modal(existing?'这段回忆':'写一段回忆',i&&sm(src),
   i&&more('查看原话，编辑不会改动它',div('quote',i.text),light('恢复原话到阅读稿',()=>{body.value=i.text;update()})),
   field(i?'阅读稿':'发生过什么？',body),
   i?.quiz?note('这是已确认的情境题答案。它只用于回顾，不进入正文。'):null,
   grid(field('事情发生的时间（可留空）',when),field('和谁有关（可留空）',persons)),
   field('当时的理由（只在私人档案里显示）',reason),row(important,hide),
   row(light('添加或替换照片 / 录音',pick),sm('每段一个附件，保存后生效。')),attachment,
   related.length?more('关联的原话和回答 · '+related.length,...related.map(a=>div('note',a.text))):null,
   more('预览阅读稿',preview,sm('任务、编号或缺少叙述线索的片段可能只存入私人底稿。')),
   div('sticky',actions));

}
function answerPanel(container,prompt,options,apply,skip){
 const reply=area('点一个选项，也可以按自己的说法写', '',2,120);
 const buttons=row();for(const option of options)buttons.append(light(option,()=>{reply.value=option;reply.focus()}));
 const reason=area('还有别的原因吗？可不填。','',2,120);
 container.append(h3(prompt),buttons,reply,reason,row(btn('确认这就是我的想法',async()=>{
  if(!reply.value.trim())throw new Error('请选择或写下自己的回答。');
  await apply(reply.value.trim(),reason.value.trim())}),ghost('跳过',skip)))
}
function follow(i){
 const box=stack();modal('再想一想',div('prose',brief(i.text,600)),box);
 answerPanel(box,i.prompt,i.options,async(text,reason)=>{
  await rpc('save',{text:'关于「'+i.prompt+'」，我的回答是「'+text+'」。'+(reason?'我当时的理由是「'+reason+'」。':''),reason,related:[i.id],hidden:true});
  await reload(current,'回答已与原话关联，可在「所有回忆」查看。')
 },()=>{sessionSkip.add(i.id);close();go(current)})
}
function bookPage(text){
 return div('book',div('small','TECILLAS　 /　'+(st.title||'我的人生')),div('prose',text),div('foot','01　 /　第一页试读'))
}
function first(){
 const sample='小时候每逢下雨，爸爸就带我去巷口放纸船。';
 const field=area('从你记得的一件小事开始。','',4);field.className='big';
 const preview=bookPage(sample),prose=preview.querySelector('.prose');
 const flag=preview.querySelector('.foot');flag.textContent='示例　·　尚未保存';
 let delay;
 field.oninput=()=>{
  clearTimeout(delay);
  const value=field.value.trim();
  prose.textContent=value||sample;flag.textContent=value?'你的第一页　·　尚未保存':'示例　·　尚未保存';
  if(value)delay=setTimeout(async()=>{
   if(!field.isConnected||field.value.trim()!==value)return;
   try{
    const r=await rpc('sample',{texts:[value]});
    if(field.value.trim()!==value)return;
    if(r.page)prose.textContent=r.page;
    flag.textContent=r.chapter?r.chapter+'　·　'+r.section+'　 /　尚未保存':'暂未编入章节　·　尚未保存'
   }catch(e){/* Live preview is optional. Saving always checks the original text. */}
  },480)
 };
 view.append(grid(card(accent('只留在这台电脑上'),h('你最早的记忆是什么？'),field,
 row(btn('留下这一页',async()=>{
   if(!field.value.trim())throw new Error('先写一句自己的话，示例不会入档。');
   const r=await rpc('save',{text:field.value});await reload('home',r.duplicate?'已留存，无需重复保存。':'已留在本机。')
 }),importButton()),sm('也可以照常聊天，句尾加 -t 留下整段。私人资料请从本机导入。')),preview),
  card(h('从哪里开始都可以'),p('留下一条经历，就能看到自己的原话。积累几段同主题的回忆后，可以把当时的选择摆在一起，看看自己的想法有没有变。')))
}
function askDaily(q){
 const container=stack();modal('今天的一问',container);
 answerPanel(container,q.prompt,q.options.map(a=>a.text),async(text,reason)=>{
  const result=await rpc('answer',{id:q.id,text,reason});question=null;
  if(result.status==='pending')await rpc('confirm',{id:result.id});
  await reload('home','已确认。答案只在私人档案里。')
 },async()=>{await rpc('skip',{id:q.id});question=null;await reload('home','已跳过，不保存答案。')})
}
function home(){
 const answered=new Set(items.flatMap(i=>i.related));
 const candidate=visible.find(i=>i.inBook&&!i.related.length&&!sessionSkip.has(i.id)&&!answered.has(i.id));
 const featured=visible.find(i=>i.inBook)||visible[0];
 if(!items.length&&st.enabled)first();
 else if(featured){
 const rel=st.pairs[0];
 view.append(div('hero',accent('最近留下的回忆　 /　'+titleOf(featured)),div('prose',brief(copy(featured),178)),
 row(light('查看这一段',()=>editor(featured)),btn('翻开自传　→',()=>rpc('readBook'),'line'))),
 grid(card(accent('我的变化'),h(rel?'再看两次关于「'+rel.topic+'」的选择':'记住当时为什么选'),
 rel?div('quote',brief(byID.get(rel.left).text,72)):p('可以给回忆补上理由，再和另一次经历放在一起看。'),
 light(rel?'看看两段原话':'选择两段回忆',()=>go('changes'))),
 card(accent('过去 7 天'),h('新增 '+st.week.length+' 段回忆'),p(st.anniversary.length?'往年今天有 '+st.anniversary.length+' 件事，值得再翻一翻。':'你可以从最近新增的故事，读到发生在不同年份的事情。'),light('打开回顾',()=>go('recap')))))
 }else view.append(empty('私人档案里有 '+items.length+' 条记录','只存档的内容不会在这里展开。',light('查看私人档案',()=>go('all'))));
 if(question&&st.enabled)view.append(card(accent('今天的一问'),h(question.prompt),row(btn('回答',()=>askDaily(question)),ghost('跳过',async()=>{await rpc('skip',{id:question.id});question=null;go('home')}))));
 if(candidate&&st.enabled)view.append(card(accent('给这段回忆补一句'),h3(candidate.prompt),sm(brief(candidate.text,110)),
 row(light('我想说说',()=>follow(candidate)),ghost('换一条',()=>{sessionSkip.add(candidate.id);go('home')}))));
 view.append(card(spread(h('介绍自己'),light('我的信息卡',()=>go('profile'))),row(light('技能清单',()=>go('skills')),light('做一张交友卡',()=>go('social')),light('写一份简历',()=>go('resume')))));
 if(st.letters.some(l=>l.body))view.append(light('有写给自己的信可以拆了　→',()=>go('letters')))
}
function all(){
 const q=input('查找原话、人物、理由或 #编号'),list=stack();
 const filter=choose(['全部','重要','有理由','只存档','附件','入书素材','补充回答','已确认的题目']);
 const paint=()=>{
  const word=q.value.toLowerCase().trim();
  const out=items.filter(i=>[true,i.star,i.why,i.hidden,i.mime,i.inBook,i.related.length,i.quiz][filter.selectedIndex])
   .filter(i=>word.startsWith('#')?'#'+i.id===word:[i.text,i.draft,i.origin,i.why,i.dateLabel,i.topic,i.chapter,...i.persons].join(' ').toLowerCase().includes(word));
  list.replaceChildren(sm('共 '+out.length+' 条，含仅自己可见的内容。'),out.length?directory(out):p('没有符合条件的记录。'))
 };
 q.oninput=paint;filter.onchange=paint;view.append(grid(q,filter),list);paint()
}
function timeline(){
 if(!visible.length){view.append(directory([]));return}
 const years=Object.keys(st.years).sort().reverse(),list=stack(),strip=div('strip');
 const unknown=visible.filter(i=>!i.year);
 function show(y){
  const ids=y==='时间待补'?unknown:find(st.years[y]);
  list.replaceChildren(spread(h(y+(y==='时间待补'?'':' 年')),sm(ids.length+' 段回忆')),directory(ids));
  for(const b of strip.children)b.classList.toggle('on',b.textContent===y)
 }
 if(unknown.length)years.push('时间待补');
 for(const y of years)strip.append(light(y,()=>show(y)));
 view.append(note('按事情发生的年份整理。年纪或“小时候”不能直接换算成年份。点「查看 / 编辑」可以补上时间。'),strip,list);
 show(years[0])
}
function people(){
 const m=group(visible,i=>i.persons),names=Array.from(m.keys()).sort((a,b)=>m.get(b).length-m.get(a).length);
 if(!names.length){view.append(empty('你想记住和谁的故事？','可以写下“我和爸爸……”，或者在已有回忆里填上人物称呼。',addButton(),light('查看已有回忆',()=>go('all'))));return}
 const list=stack(),strip=div('strip'),filter=input('搜索人物或称呼');
 function show(name){
  const rows=m.get(name).slice().sort((a,b)=>(b.year||'').localeCompare(a.year||''));
  const other=Array.from(group(rows,i=>i.persons).keys()).filter(n=>n!==name);
  list.replaceChildren(spread(h('我和'+name),light('选编成一本书',()=>go('export',{pick:rows,title:'我和'+name}))),
   sm('共 '+rows.length+' 段回忆。'+(other.length?'还提到 '+other.join('、')+'。':'')),directory(rows));
  for(const b of strip.children)b.classList.toggle('on',b.textContent===name)
 }
 function paint(){
  const out=names.filter(n=>n.toLowerCase().includes(filter.value.trim().toLowerCase()));
  strip.replaceChildren(...out.map(n=>light(n,()=>show(n))));
  if(out.length)show(out[0]);else list.replaceChildren(sm('没有匹配的人物。'))
 }
 filter.oninput=paint;
 view.append(sm('同一称呼下可能有不同的人。编辑回忆中的人物标签，就能把他们分开。'),filter,strip,list);paint()
}
function compare(a,b,label='两段回忆',question='回头看看，当时的考虑有什么不同？'){
 if(!a||!b||a.id===b.id)throw new Error('请选两段不同的记录。');
 const box=stack(),record=i=>card(accent(dateOf(i)),div('quote',i.text),i.why?note('理由　'+i.why):sm('当时没有写下理由。'));
 const answers=items.filter(i=>i.related.includes(a.id)&&i.related.includes(b.id));
 modal(label,grid(record(a),record(b)),...answers.map(i=>note('我写下的想法　'+i.text)),box);
 answerPanel(box,question,['我的想法变了','只是当时的情况不同','有些想法一直没变','还说不准'],async(text,reason)=>{
  await rpc('save',{text:'把两段经历放在一起看，我的回答是「'+text+'」。'+(reason?'我的理由是「'+reason+'」。':''),reason,related:[a.id,b.id],hidden:true});
  await reload('changes','已关联两段原话，没有改写过去的选择。')
 },close);
 box.append(sm('这条回答默认只存档。删除任一来源，也会移除关联回答。'))
}
function changes(){
 const existing=items.filter(i=>i.related.length===2);
 if(existing.length)view.append(more('我写过的对照　'+existing.length,directory(existing)));
 const chooseFrom=visible.filter(i=>!i.related.length);
 if(chooseFrom.length<2){
  view.append(empty('你会再做一次同样的选择吗？','先留下两段经历，再来看看理由有什么不同。可以从离家、工作、家人或一次取舍讲起。',addButton(),importButton()));return
 }
 const choices=chooseFrom.map(i=>[i.id,dateOf(i)+' · '+brief(i.text,42)]);
 const a=choose(choices),b=choose(choices);b.selectedIndex=1;
 view.append(card(h('自己选两段'),grid(field('第一段',a),field('第二段',b)),row(btn('放在一起看',()=>compare(byID.get(+a.value),byID.get(+b.value))))));
 if(st.pairs.length){
 view.append(h('有共同线索的经历'),sm('这里并列的是你当时说的话。观点有没有变化，由你自己判断。'),
 page(st.pairs,pair=>{
 const left=byID.get(pair.left),right=byID.get(pair.right);
 const part=i=>stack(accent(dateOf(i)),div('prose',brief(i.text,125)),i.why?note(brief(i.why,86)):null);
 return card(spread(h3(pair.topic),light('看看当时怎么想',()=>compare(left,right,pair.topic,pair.question))),grid(part(left),part(right)))
 }))
 }
}
function recap(){
 const tabs=div('strip'),list=stack(),years=Object.keys(st.years).sort().reverse();
 const options=['近 7 天新增','往年今日',...years];
 function show(option){
  const weekly=option===options[0],anniversary=option===options[1];
  const rows=find(weekly?st.week:anniversary?st.anniversary:st.years[option]);
  for(const b of tabs.children)b.classList.toggle('on',b.textContent===option);
  if(!rows.length){list.replaceChildren(empty('这段时间还没有合适的记录',weekly?'旧档案不会按升级日期计入本周。':'往年今日只显示日期明确的往事。',addButton()));return}
  const title=weekly?'这一周留下的事':anniversary?'往年今日':option+' 年的我';
  const themes=Array.from(group(rows,i=>[i.topic])).sort((a,b)=>b[1].length-a[1].length).slice(0,4);
  const who=Array.from(group(rows,i=>i.persons).keys()).slice(0,10);
  const reasons=rows.filter(i=>i.why);
  const out=[div('hero',accent(weekly?'按入档日期':'按事情发生时间'),h(title),p('共 '+rows.length+' 段　·　标记重要 '+rows.filter(i=>i.star).length+' 段　·　有理由 '+reasons.length+' 段'),
    p(themes.map(([n,v])=>n+' '+v.length).join('　')),who.length?p('提到了 '+who.join('、')):null,
    row(light('选编成一本书',()=>go('export',{pick:rows,title}))))];
  if(reasons.length)out.push(more('这些选择，当时都有原因',...reasons.slice(0,20).map(i=>div('note',brief(i.why,220),ghost('查原话',()=>editor(i))))));
  list.replaceChildren(...out,directory(rows))
 }
 for(const option of options)tabs.append(light(option,()=>show(option)));view.append(tabs,list);
 show(st.week.length?options[0]:st.anniversary.length?options[1]:years[0]||options[0])
}
function letters(){
 const date=input();date.type='date';date.min=st.today;
 const text=area('希望未来的自己还记得什么？','',5,20000);
 view.append(card(h('写一封给自己的信'),field('哪一天再打开？',date),text,
 sm('只保存在本机，不会寄出或入书。日期到后，打开书房就能看到。界面隐藏不等于加密。'),
 row(btn('留到那天',async()=>{
  await rpc('letter',{due:date.value,text:text.value});await reload('letters','已放入本机信箱。')
 }))));
 for(const l of st.letters)view.append(card(spread(h3(l.due),tag(l.body?'可拆阅':'还没到约定的日子')),l.body?more('拆信',div('prose',l.body)):null,
 row(ghost('删除',e=>verify(e.target.parentNode,'删除后无法恢复。',async()=>{await rpc('removeLetter',{id:l.id});await reload('letters','信件已删除。')})))))
}
function selectable(arr,label,initial=[],limit=60){
 const picks=new Set(initial),list=stack(),count=accent(''),search=input('搜索这些内容'),head=row();
 function update(){count.textContent='已选 '+picks.size+' / '+arr.length}
 function paint(){
  const q=search.value.trim().toLowerCase();
  const rows=q?arr.filter(i=>label(i).join(' ').toLowerCase().includes(q)):arr;
  list.replaceChildren(rows.length?page(rows,i=>{
    const [title,body]=label(i),box=el('input');box.type='checkbox';box.checked=picks.has(i);
    box.onchange=()=>{if(box.checked)picks.add(i);else picks.delete(i);update()};
    return el('label','checkbox',box,div('',accent(title),el('span','text',body)))
  },limit):sm('没有符合条件的内容。'));update()
 }
 search.oninput=paint;
 head.append(count,ghost('清空选择',()=>{picks.clear();paint()}));paint();
 return {head,search,list,rows:()=>[...picks],add:(filter)=>{for(const item of arr)if(filter(item))picks.add(item);paint()}}
}
function imports(){
 const prior=stack();
 for(const batch of st.batches){
  const bar=card(spread(h3(batch.added+'　·　'+batch.count+' 条'),row(light('查看本批',()=>modal('这批导入的资料',directory(items.filter(i=>i.batch===batch.batch)))),
  btn('撤销这批',()=>verify(bar,'将删除本批新增的记录、编辑、附件及关联回答，保留导入前的内容。确认撤销？',async()=>{
   const r=await rpc('undo',{batch:batch.batch});await reload('import','已撤销，共移除 '+r.removed+' 条。')
  }),'warn'))));prior.append(bar)
 }
 view.append(div('hero',h('把过去写过的话带进来'),p('选择一份本机文件，先看原话，再勾选要留下的内容。资料不会经过聊天框。'),
 row(light('选择本机文件',async()=>{
  if(!st.enabled)throw new Error('请先在设置恢复记录。');
  const out=await rpc('pick');if(!out.cancelled)preview(out)
 }))),card(h3('可以选择哪些资料？'),
 p('聊天记录　·　ChatGPT、Claude 的 conversations.json 或含该文件的导出 ZIP。'),
 p('文章和日记　·　TXT、Markdown、DOCX、含文字的 PDF。扫描图片版需先自行转成文字。'),
 p('自己的帖子　·　JSON、JSONL，正文可用 text、content 或“正文”等字段。'),
 sm('每次一份，最多 32 MB，候选原文合计 4 MiB 或 5,000 条以内。只导入文字。转发、代写、发言人和时间请逐条核对。')),
 h('导入记录'),st.batches.length?prior:sm('确认导入后，可以在这里撤销整批。'))
}
function preview({items:rows,skipped}){
 if(!rows.length){modal('没有可添加的内容',p('此次跳过 '+skipped+' 项。可能是重复、已删除、他人发言、-n 标记或没有可识别的文字。'));return}
 const sel=selectable(rows,i=>[[i.origin,i.source_date,i.warning].filter(Boolean).join('　·　'),i.text],rows.filter(i=>i.selected));
 const [line,ack]=check('我确认所选内容是自己的话，已检查引文、转发和私人信息。');
 const save=btn('确认导入',async()=>{
  const picked=sel.rows();if(!picked.length||!ack.checked)throw new Error('请勾选正文并确认作者。');
  const r=await rpc('import',{items:picked.map(i=>({text:i.text,origin:i.origin,source_date:i.source_date||'',selected:true}))});
  await reload('home','已新增 '+r.inserted+' 条，跳过 '+r.skipped+' 条。可在「导入资料」撤销。')
 });
 const sample=stack();
 sel.head.append(ghost('选中可识别的本人记录',()=>sel.add(i=>i.selected)),light('先读第一页',async()=>{
   const picked=sel.rows();if(!picked.length)throw new Error('请先选中自己的话。');
   const result=await rpc('sample',{texts:picked.slice(0,150).map(i=>i.text)});
   sample.replaceChildren(result.page?card(accent(result.chapter+'　·　'+result.section+'　 /　试读，尚未入档'),
     div('prose',result.page),sm('按本次所选的前 150 条试排。入档后会与原有故事一起整理。')):note('所选内容暂未编入自传，导入后仍可在私人档案里检索。'));
   sample.scrollIntoView({block:'nearest'})
 }));
 sel.list.addEventListener('change',()=>sample.replaceChildren());
 sel.head.addEventListener('click',()=>sample.replaceChildren());
 modal('核对原话',sm('已跳过 '+skipped+' 项。作者不明的内容需自己勾选。资料日期只代表原记录日期。'),sel.search,sel.head,
 sample,sel.list,div('sticky',line,row(save,ghost('取消',close))))
}
function exportPage(opts={}){
 if(!visible.length){view.append(empty('先留下一段故事','这里能选几段经历做成单独的小书。只存档的内容不会出现在候选里。',addButton()));return}
 const title=input('我的故事',opts.title||'我的故事',48);
 const style=choose(['原话','按时间讲','写给家人','回头看变化']);
 const [hide,hideBox]=check('遮挡可识别的敏感文字',true),[media,mediaBox]=check('一并放入已选故事的附件');
 const sel=selectable(visible,i=>[titleOf(i)+(i.mime?'　·　有附件':''),copy(i)],opts.pick||[]);
 const goCheck=btn('检查并预览',async()=>{
  const rows=sel.rows();if(!rows.length)throw new Error('请先勾选要放进书里的内容。');
  const args={title:title.value.trim()||'我的故事',style:style.value,ids:rows.map(i=>i.id),media:mediaBox.checked,redact:hideBox.checked};
  const scan=await rpc('scan',args);
  if(!scan.stamp)throw new Error('无法检查该副本。');
  const [line,ok]=check('已核对书名、所选内容和附件，可以另存。');
  const list=page(scan.preview.items,i=>card(sm(i.date||'时间未定'),div('quote',i.text),args.media&&byID.get(i.id)?.mime?light('核对附件',async e=>{
   const v=await rpc('getMedia',{id:i.id});e.target.replaceWith(mediaNode(v))
  }):null));
  modal('另存前检查',h('《'+scan.preview.title+'》'),p(args.style+'　·　'+rows.length+' 段　·　'+scan.mediaCount+' 个附件'),
   note('发现 '+scan.total+' 处可能涉及隐私的文字。'+(args.redact?'下方已显示遮挡后的正文。':'你关闭了文字遮挡。')+'请自己复核，图片、音频和其中的个人信息不会自动遮挡。'),
   scan.total?more('查看疑似隐私（最多 100 处）',...scan.issues.map(s=>sm((s.id?'#'+s.id:'封面')+' · '+s.kind+'　'+s.value))):null,
   list,div('sticky',line,row(btn('另存为离线小书',async()=>{
     if(!ok.checked)throw new Error('请先确认已核对。');
     const out=await rpc('export',{...args,stamp:scan.stamp});if(out.saved){close();tell('已在本机另存。可用浏览器打开、打印或保存为 PDF。')}
   }),light('返回修改',close))))
 });
 view.append(card(grid(field('书名',title),field('编排方式',style)),row(hide,media),
 sm('按勾选顺序编排，可取消再选来调整顺序。“按时间讲”使用手动确认的事件日期。“回头看变化”每两段成一组。只存档和趣味题答案不列入候选。'),
 sel.search,spread(sel.head,goCheck)),sel.list,light('检查所选内容',()=>goCheck.click()))
}
function settings(){
 const daily=choose([['0','关闭'],['1','每天最多一题'],['2','每天最多两题']],String(st.daily));
 const title=input('我的人生',st.title,24),author=input('留空保持匿名',st.author,14);
 const mark=st.enabled?'暂停记录':'恢复记录';
 view.append(card(spread(h('本机记录'),btn(mark,async()=>{await rpc(st.enabled?'pause':'resume');await reload('settings','设置已更新。')})),
 sm('暂停后，-t、写入、导入和补答也会暂停。仍可阅读、检索和删除。')),
 card(h('今天的一问'),p('开着时，每次打开或刷新书房都会查看有没有新题。两题至少间隔四小时。不会出现在你的 AI 聊天里。'),daily,
 row(btn('应用频率',async()=>{await rpc('daily',{n:+daily.value});await reload('home',daily.value==='0'?'已关闭。':'已启用。到时间后在书房首页查看。',true)}),
 light('查看待确认内容',async()=>{
   const list=await rpc('review');
   const decide=async(op,id)=>{await rpc(op,{id});await reload('settings','已处理。')};
   modal('待我确认',list.candidates.length?page(list.candidates,i=>card(p(i.statement),
      row(btn('确认',()=>decide('confirm',i.id)),light('驳回',()=>decide('dismiss',i.id))))):sm('目前没有待确认的内容。驳回与删除不同。'))
 }))),
 card(h('自传封面'),grid(field('书名',title),field('署名',author)),
 row(btn('更新封面',async()=>{await rpc('cover',{title:title.value,author:author.value});await reload('settings','封面已更新。')}),
 light('重新整理',async()=>{await rpc('card');await reload('settings','已从本机档案重新整理。')}))),
 note('自传和底稿保存在你的电脑上，未另加密码。请妥善管理设备、备份和另存的副本。关闭窗口前记得保存修改。'),
 more('快捷用法',p('已接入的聊天里，句尾加 -t 主动记录，-n 跳过。原助手仍会收到你发送的话。适配网页或 Codex-Tab.command 支持 Tab 补上 -t。普通 Codex 终端的 Tab 可能直接发送。'),
 p('用 Recall.command 或扩展图标打开本机回顾，再输入关键词。私人问题不要直接发给原助手。')))
}
const personal = window.createPersonalPages({el,div,row,stack,card,grid,spread,sm,note,tag,accent,h,h3,p,brief,more,btn,light,ghost,
 field,input,area,check,choose,close,modal,verify,empty,tell,error,view,rpc,go,lookup:id=>byID.get(id)});
const paths=[
 ['home','书房首页',home],['all','所有回忆',all],['timeline','时间线',timeline],['people','身边的人',people],
 ['changes','我的变化',changes],['recap','这一周与这一年',recap],['export','做一本小书',exportPage],['letters','写给未来',letters],
 ['profile','我的信息卡',personal.profile],['skills','技能清单',personal.skills],
 ['social','交友卡片',personal.social],['resume','我的简历',personal.resume],
 ['import','导入资料',imports],['settings','设置',settings]];
function go(route,opts={}){
 if(!st)return;
 current=route;const idx=paths.findIndex(x=>x[0]===route),[,title,fn]=paths[idx];
 $('title').textContent=title;$('kicker').textContent='MY LIFEBOOK　 /　'+String(idx+1).padStart(2,'0');
 for(const entry of $('nav').querySelectorAll('button')){if(entry.dataset.route===route){entry.setAttribute('aria-current','page');entry.scrollIntoView({block:'nearest',inline:'nearest'})}else entry.removeAttribute('aria-current')}
 $('commands').replaceChildren(...(route==='home'?[importButton()]:[]),light('翻开自传 ↗',()=>rpc('readBook')));
 $('mode').textContent=st.enabled?'● 仅在本机':'○ 记录已暂停';
 view.replaceChildren();
 if(!st.enabled)view.append(spread(note('暂停中，仍可回顾。'),light('恢复记录',async()=>{await rpc('resume');await reload(current,'已恢复。')})));
 fn(opts);
 window.scrollTo(0,0)
}
async function refresh(offer=false){
 const state=await rpc('state');
 if(!state.items)throw new Error('档案未就绪，请再运行 Install.command。');
 st=state;items=st.items.slice().reverse();visible=items.filter(i=>!i.hidden&&!i.quiz);
 byID=new Map(items.map(i=>[i.id,i]));
 if(!st.enabled||!st.daily)question=null;
 else if(offer)question=(await rpc('offer')).question
}
async function reload(route,message,offer=false){await refresh(offer);close();go(route);if(message)tell(message)}
for(const [index,[id,name]] of paths.entries()){
 if([0,2,6,8,12].includes(index))$('nav').append(div('group',({0:'开始',2:'回顾',6:'留下',8:'介绍自己',12:'管理'})[index]));
 const b=btn('',()=>go(id));b.append(el('small','',String(index+1).padStart(2,'0')),name);b.dataset.route=id;$('nav').append(b)
}
$('new').onclick=()=>{if(st&&!busy)editor()};
$('refresh').onclick=()=>{if(!busy)reload(current,'已刷新。',true).catch(error)};
window.addEventListener('keydown',e=>{if(e.metaKey&&e.key==='n'&&st&&!dlg.open){e.preventDefault();editor()}});
reload('home','',true).catch(e=>view.replaceChildren(empty('书房还没有打开',e.message,light('再试一次',()=>reload('home','',true)))));
})();
