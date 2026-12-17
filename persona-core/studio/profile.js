"use strict";
// Profile contents stay in the private studio. No localStorage or cloud draft.
window.createPersonalPages = api => {
 const {el,div,row,stack,card,grid,spread,sm,note,tag,accent,h,h3,p,brief,more,btn,light,ghost,field,
        input,area,check,choose,close,modal,verify,empty,tell,error,view,rpc,go,lookup}=api;
 const labels={
  nickname:'昵称',city:'城市',tagline:'一句话介绍',bio:'关于我',interests:'兴趣爱好',looking:'想认识的人',contact:'交友联系方式',photo:'照片',
  name:'简历姓名',role:'目标岗位',email:'邮箱',phone:'电话',site:'作品集或个人主页',summary:'个人简介',extras:'证书、语言及其他',
  skills:'技能',experience:'工作经历',projects:'项目经历',education:'教育经历',level:'熟练程度',years:'使用年限',proof:'成果和例子'};
 const fields={
  nickname:['希望大家怎么称呼你？',45],city:['只填城市即可',80],tagline:['用一句话给人留下印象',100],
  bio:['平时喜欢做什么？一个小细节就能让人记住你。',500,4],interests:['徒步、摄影、咖啡（用顿号或逗号分隔）',200,2],
  looking:['想一起做什么？也可以写下期待的关系。',240,3],contact:['可选，建议用公开的社交账号',120],
  name:['希望招聘方看到的姓名',80],role:['打算应聘的岗位',140],email:['填写可公开的工作邮箱',180],
  phone:['电话及区号',48],site:['作品集、个人主页或 LinkedIn',300],
  summary:['擅长的工作、做过的项目和带来的变化。请只填能核实的内容。',1400,4],extras:['证书名称、语言水平或奖项，每行一项',1200,3]};
 const base=['nickname','city','tagline','bio','interests','looking','contact'];
 const job=['name','role','city','email','phone','site','summary','extras'];
 const groups=['experience','projects','education'];
 const headings={experience:['职位','公司或组织','做了哪些工作？每行写一项成果。'],
  projects:['项目名称','担任角色或组织','做了什么、怎么做的、解决了什么问题？'],
  education:['专业与学历','学校','课程、奖项或在校项目（可留空）']};
 function control(id,value){
  const [hint,limit,lines]=fields[id],box=lines?area(hint,value,lines,limit):input(hint,value,limit);
  box.name=id;return box
 }
 const pillars=(name,count)=>div('pc-count',el('b','',String(count)),sm(name));
 const avatar=d=>{if(!d.photo)return div('pc-avatar pc-monogram',Array.from(d.nickname||d.name||'我')[0]);
  const img=el('img','pc-avatar');img.alt='信息卡头像';img.src=d.photo;return img};
 function mount(route){
  const root=div('stack pc-shell',sm('正在读取本机信息卡…'));view.append(root);
  let rev,data;
  async function put(patch,message='已在本机保存。'){
   const saved=await rpc('profilePut',{revision:rev,profile:{...data,...patch}});
   rev=saved.revision;data=saved.profile;close();paint();tell(message)
  }
  function paint(){
   if(!root.isConnected)return;
   root.replaceChildren();
   if(route==='profile')profile();
   else if(route==='skills')skills();
   else edition(route==='social')
  }
  async function load(){
   const got=await rpc('profileRead');
   if(!root.isConnected)return;
   rev=got.revision;data=got.profile;paint()
  }
  load().catch(e=>{if(root.isConnected)root.replaceChildren(note(e.message),light('重新加载',load))});
  function editInfo(social,initial={}){
   const keys=social?base:job,v={},panels=[];
   let photo=data.photo;
   for(const key of keys)v[key]=control(key,initial[key]??data[key]);
   function pair(a,b){return grid(field(labels[a],v[a]),field(labels[b],v[b]))}
   const save=btn('保存资料',async()=>{
     const patch=Object.fromEntries(keys.map(k=>[k,v[k].value]));
     if(social)patch.photo=photo;
     await put(patch)
   });
   if(social){
    const face=row();
    function paintPhoto(){
     face.replaceChildren(avatar({photo,nickname:v.nickname.value}),light(photo?'更换照片':'添加照片',async()=>{
      const result=await rpc('pickMedia');if(result.cancelled)return;
      if(result.mime!=='image/jpeg')throw new Error('头像请选择 JPG、PNG 或 HEIC 照片。');
      photo='data:image/jpeg;base64,'+result.data;paintPhoto();
     }));
     if(photo)face.append(ghost('移除照片',()=>{photo='';paintPhoto()}))
    }
    paintPhoto();
    panels.push(face,pair('nickname','city'),field(labels.tagline,v.tagline),field(labels.bio,v.bio),
      field(labels.interests,v.interests),field(labels.looking,v.looking),field(labels.contact,v.contact))
   }else panels.push(pair('name','role'),pair('city','email'),pair('phone','site'),field(labels.summary,v.summary),field(labels.extras,v.extras));
   modal(social?'编辑交友资料':'编辑求职资料',sm('只填愿意保留的部分。城市可两边共用，导出时分别勾选。'),...panels,
    div('sticky',row(save,ghost('取消',close))))
  }
  function profile(){
   const who=data.nickname||data.name;
   root.append(div('hero pc-intro',spread(row(avatar(data),stack(accent('私人资料　 /　仅在本机'),h(who||'从一个称呼开始'))),
    row(pillars('技能',data.skills.length),pillars('经历',groups.reduce((n,g)=>n+data[g].length,0)))),
    p(data.tagline||'填一次资料，给朋友和招聘方看不同的内容。'),
    row(light('编辑交友资料',()=>editInfo(true)),light('编辑求职资料',()=>editInfo(false)),btn('管理技能',()=>go('skills'),'line'))));
   const summary=(title,keys,desc,label,to)=>{
    const lines=keys.filter(k=>data[k]).map(k=>div('pc-pair',sm(labels[k]),div('quote',brief(data[k],106))));
    return card(accent(title),...(lines.length?lines:[p(desc)]),row(light(label,()=>go(to))))
   };
   root.append(grid(summary('交朋友',['nickname','interests','looking'],'留一个昵称，写下最近喜欢的事。','做交友卡片','social'),
    summary('找工作',['name','role','summary'],'从目标职位和做过的事开始。','生成简历','resume')),
    row(light('从回忆找兴趣',()=>ideas('interest')),light('从回忆找技能',()=>ideas('skill'))),
    h('工作、项目和教育'),sm('按希望对方阅读的顺序排列。每次做简历时，都能单独选取。'));
   for(const group of groups)collection(group);
   const foot=stack(sm('手动保存的资料独立于自传，删除原回忆不会删除已确认的资料。导出的文件由你保管。'));
   if(rev)foot.append(btn('清空信息卡和技能',()=>verify(foot,'这会删除所有资料、照片、技能和经历。已另存的文件与原回忆不受影响。',async()=>{
     const cleared=await rpc('profileClear',{revision:rev,confirmed:true});
     rev=cleared.revision;data=cleared.profile;paint();tell('已清空信息卡和技能。')
   }),'warn'));
   root.append(foot)
  }
  function collection(group){
   const arr=data[group],isSkill=group==='skills';
   const panel=card(spread(h3(labels[group]+'　'+arr.length),light('添加'+labels[group],()=>editRow(group))));
   arr.forEach((r,i)=>{
    const title=isSkill?r.name:r.title||r.org;
    const detail=isSkill?r.proof:r.detail;
    const info=isSkill?[r.level,r.years&&(/^\d+(\.\d+)?$/.test(r.years)?r.years+' 年':r.years)]:[r.title&&r.org,r.period];
    const change=async delta=>{
      const next=arr.slice();[next[i+delta],next[i]]=[next[i],next[i+delta]];
      await put({[group]:next},'已调整顺序。')
    };
    panel.append(div('sep'),spread(row(h3(title),...info.filter(Boolean).map(tag)),
     row(i>0?ghost('上移',()=>change(-1)):null,i<arr.length-1?ghost('下移',()=>change(1)):null,
     light('编辑',()=>editRow(group,i)))));
    if(detail)panel.append(div('quote thin',detail))
   });
   root.append(panel)
  }
  function editRow(group,index=-1,idea=''){
   const arr=data[group],current=arr[index]||{},skill=group==='skills';
   const form=stack(),v={};
   function get(key,label,hint,limit,n=0){
     const value=current[key]||(key==='name'?idea:'');
     const box=n?area(hint,value,n,limit):input(hint,value,limit);box.name=key;v[key]=box;return field(label,box)
   }
   if(skill)form.append(get('name','技能名称','例如 Python、剪辑、项目管理',80),
     grid(get('level','熟练程度','能独立完成、熟练等',48),get('years','使用年限','如 3 年或 6 个月',40)),
     get('proof','成果和例子','具体用在什么地方？带来了什么变化？可留空。',600,4),
     sm('交友卡只展示名称。简历可另选熟练程度、年限和成果。'));
   else {
    const [a,b,c]=headings[group];
    form.append(grid(get('title',a,a,150),get('org',b,b,180)),get('period','时间','2022.06 – 至今',90),
     get('detail','具体内容（每行一项）',c,3600,6))
   }
   const bar=row(btn('保存'+labels[group],async()=>{
    const entry=Object.fromEntries(Object.entries(v).map(([k,t])=>[k,t.value]));
    const next=arr.slice();next[index>=0?index:arr.length]=entry;await put({[group]:next})
   }),ghost('取消',close));
   if(index>=0)bar.append(btn('删除这项',()=>verify(form,'只从信息卡中移除这一项，已另存的文件不会改变。',async()=>{
    await put({[group]:arr.filter((_,j)=>j!==index)},'已移除。')
   }),'warn'));
   modal((index>=0?'编辑':'添加')+labels[group],form,div('sticky',bar))
  }
  function skills(){
   root.append(div('hero',accent('技能清单　 /　'+data.skills.length+' 项'),h('你能做什么？'),
    p('写下技能和一件用它做成的事。交友时展示爱好和特长，求职时可以带上成果。'),
    row(light('手动添加技能',()=>editRow('skills')),btn('从回忆找技能',()=>ideas('skill'),'line'))));
   collection('skills');
   root.append(row(light('做交友卡片',()=>go('social')),light('生成简历',()=>go('resume'))))
  }
  async function ideas(kind){
   const skill=kind==='skill';
   const {ideas}=await rpc('profileSuggest');
   const existing=skill?data.skills.map(s=>s.name):data.interests.split(/[,，、\n]/);
   const found=ideas.filter(a=>a.kind===kind&&!existing.some(b=>b.trim().toLowerCase()===a.name.toLowerCase()));
   const list=stack();
   for(const a of found){
    const story=lookup(a.source);
    if(!story||story.hidden||story.quiz)continue;
    list.append(card(spread(h3(a.name),light('核对并添加',()=>skill?editRow('skills',-1,a.name):
     editInfo(true,{interests:[data.interests,a.name].filter(Boolean).join('、')}))),
     more('查看原话',div('quote',story.text))))
   }
   modal(skill?'从回忆找技能':'从回忆找兴趣',
    sm('根据你写过的话在本机找线索。只带入名称，核对并保存后才加入，不推测年限和水平。'),
    list.childElementCount?list:empty('暂时没有新线索','只识别部分明确表述。你也可以直接填写。',
      light(skill?'添加技能':'编辑交友资料',()=>skill?editRow('skills'):editInfo(true))))
  }
  function edition(social){
   const mode=social?'social':'resume';
   const selector=stack(),preview=div('stack pc-proof'),options=card(accent('01　选择本次展示的内容'));
   const keys=social?base.concat('photo'):job;
   const identity=social?'nickname':'name';
   const goBase=light(social?'编辑交友资料':'编辑求职资料',()=>editInfo(social));
   const lang=choose([['zh','中文'],['en','English']],'zh');
   const theme=choose([['lake','湖畔 · 青绿'],['sun','晴日 · 暖橙'],['ink','夜色 · 深蓝']],'lake');
   const section=social?'交友卡片':'简历';
   root.append(spread(sm(social?'可保存为图片或复制文字，不会代你发送。':'可导出 PDF、Word 或网页，也能复制文字。'),goBase));
   if(!data[identity]){
    root.append(empty(social?'给自己选个昵称':'简历上希望用什么名字？',
      social?'先写昵称和一句介绍，也可以加张照片。姓名和求职联系方式不会自动用在这里。':
      '填好姓名和个人简介，再选择适合这个岗位的技能、项目或经历。',
      btn(social?'填写交友资料':'填写求职资料',()=>editInfo(social)),light('去我的信息卡',()=>go('profile'))));return
   }
   const picks=Object.create(null),subfields=Object.create(null),lists={};
   for(const k of keys){
    if(!data[k])continue;
    const [label,box]=check('',!['city','email','phone','site','contact','photo'].includes(k));
    label.classList.add('pc-field');
    box.name=k;label.append(stack(h3(labels[k]),k==='photo'?avatar(data):sm(brief(data[k],120))));
    picks[k]=box;options.append(label)
   }
   selector.append(options);
   for(const group of (social?['skills']:['skills',...groups])){
    const arr=data[group];
    if(!arr.length)continue;
    const pane=card(h3(labels[group])),list=stack();lists[group]=[];
    for(const r of arr){
     const [label,box]=check('',false);
     const title=r.name||[r.title,r.org,r.period].filter(Boolean).join(' · ');
     label.classList.add('pc-field');label.append(stack(p(title),r.detail?sm(brief(r.detail,90)):null));
     list.append(label);lists[group].push(box)
    }
    const toggle=(on)=>{for(const b of lists[group])b.checked=on;invalidate()};
    pane.append(row(ghost('全选',()=>toggle(true)),ghost('取消选择',()=>toggle(false))),list);
    if(group==='skills'&&!social){
     pane.append(sm('同时带上所选技能的哪些内容？'));
     for(const k of ['level','years','proof']){
      const [label,box]=check(labels[k],false);subfields[k]=box;pane.append(label)
     }
    }
    selector.append(pane)
   }
   selector.append(row(ghost('管理技能',()=>go('skills')),social?null:ghost('编辑工作和教育经历',()=>go('profile'))));
   const settings=card(accent('02　样式与预览'),field('栏目语言',lang),social?field('卡片样式',theme):null,
      sm('只切换栏目名称，请用希望对方读到的语言填写正文。'));
   selector.append(settings);
   const click=btn('预览'+section,show);
   selector.append(div('pc-float',click));
   root.append(div('pc-columns',selector,preview));
   let last=0;
   function invalidate(){
    last++;preview.replaceChildren(div('pc-blank',accent(social?'PNG　 /　文字':'PDF　 /　Word　 /　HTML'),
     h('只展示你选的内容'),p(social?'照片、城市和联系方式需要单独选择。选中的技能只显示名称。':'按岗位挑选经历和技能。邮箱、电话和作品集需要单独选择。'),
     light('预览'+section,show)))
   }
   selector.addEventListener('change',invalidate);
   invalidate();
   const checked=all=>Object.keys(all).filter(k=>all[k].checked);
   async function show(){
    const request={revision:rev,mode,lang:lang.value,theme:theme.value,fields:checked(picks),skillFields:checked(subfields),
     groups:Object.fromEntries(Object.entries(lists).map(([name,boxes])=>[name,boxes.flatMap((b,i)=>b.checked?[i]:[])]))};
    const ticket=++last;
    const result=await rpc('profileScan',request);
    if(!root.isConnected||ticket!==last)return;
    const parts=[],canvas=social?await window.drawSocialCard(result.preview):null;
    if(!root.isConnected||ticket!==last)return;
    const f=result.preview;
    if(canvas){
     canvas.className='pc-poster';canvas.setAttribute('aria-label','所选内容生成的交友卡片');
     parts.push(canvas)
    }else{
     const paper=div('pc-paper');
     for(const line of result.lines)paper.append(div('pc-'+line.style, line.text, line.meta?el('span','',line.meta):null,
       line.date?el('small','',line.date):null));
     parts.push(paper)
    }
    if(result.warnings.length)parts.push(note('请核对这些可能涉及隐私的内容：'+result.warnings.join('、')+'。选中后会按原文保留。'));
    if(social&&f.photo)parts.push(sm('请检查照片中的人脸和背景。复制文字不会带上照片。'));
    if(!social&&!f.email&&!f.phone&&!f.site)parts.push(note('未选联系方式。如果希望对方能联系你，可以勾选邮箱或电话。'));
    const [ok,box]=check('我已核对这些内容，可以另存或复制。');
    const actions=row();
    async function publish(format){
     if(ticket!==last||!box.checked)throw new Error('请先核对并勾选确认。');
     const args={...request,confirmed:true,format,stamp:result.stamp};
     if(format==='png'){
      const uri=await window.socialCardPNG(canvas);
      if(!uri.startsWith('data:image/png;base64,'))throw new Error('图片没有生成，请重试。');
      args.image=uri.slice(uri.indexOf(',')+1)
     }
     if(!root.isConnected||ticket!==last||!box.checked)throw new Error('选项有变动，请重新预览。');
     const out=await rpc('profileExport',args);
     if(out.saved)tell(format==='copy'?'已复制所选文字，请只粘贴到你信任的地方。':'已另存到本机。')
    }
    for(const [kind,title] of (social?[['png','保存为 PNG']]:[['pdf','保存 PDF'],['docx','保存 Word'],['html','保存网页']]))
     actions.append(btn(title,()=>publish(kind)));
    actions.append(light('复制文字',()=>publish('copy')));
    const lock=()=>actions.querySelectorAll('button').forEach(button=>button.disabled=!box.checked);
    box.addEventListener('change',lock);lock();
    const controls=card(ok,actions,sm('用新文件名存到本机「下载」文件夹。修改信息卡不会更新已生成的副本。'));
    preview.replaceChildren(accent('本次对外内容　 /　'+section),...parts,more('查看要复制的文字',div('quote',result.plain)),controls);
    preview.scrollIntoView({block:'start'})
   }
  }
 }
 return Object.fromEntries(['profile','skills','social','resume'].map(page=>[page,()=>mount(page)]))
};
