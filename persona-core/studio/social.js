// Render a self-contained PNG from the approved public field projection only.
(() => {
'use strict';
const WIDTH = 1080, MIN_HEIGHT = 1440, MAX_HEIGHT = 3600, PAD = 75, INNER = WIDTH - 2 * PAD;
const THEMES = {
  lake: {
    paper:'#fffcf2', ink:'#143b39', body:'#233f3e', muted:'#30665c', light:'#e7f1e7',
    accent:'#bc552e', rule:'#c1d4ca', footer:'#163f3c', highlight:'#f1c789',
    sky:['#98cfc8','#ffecbc'], disc:'#f8af46', cloud:'#fff4d6', ridge:'#98bcb0',
    hill:'#598e82', land:'#285d59', near:'#163f42', water:['#85c4b6','#4c9995'],
    sail:'#fff5d6', flag:'#e87240'
  },
  sun: {
    paper:'#fff9ed', ink:'#4b2825', body:'#533634', muted:'#92402e', light:'#fae5d1',
    accent:'#b1452e', rule:'#e1c8ae', footer:'#622e2b', highlight:'#ffd485',
    sky:['#ffb078','#ffe9aa'], disc:'#ffedb5', cloud:'#fff0b8', ridge:'#e79a6e',
    hill:'#ca6742', land:'#984a39', near:'#572c31', water:['#ffb36a','#e77b53'],
    sail:'#fff3d6', flag:'#9f3320'
  },
  ink: {
    paper:'#f6f7fc', ink:'#162947', body:'#243654', muted:'#3a5381', light:'#e5ecf9',
    accent:'#7058a4', rule:'#c6d0e3', footer:'#172740', highlight:'#fed68f',
    sky:['#142952','#8c9cce'], disc:'#ffe8a9', cloud:'#becee5', ridge:'#7583b1',
    hill:'#495b8c', land:'#283d69', near:'#102745', water:['#738ec5','#2c5287'],
    sail:'#fff4d6', flag:'#f7ac66'
  }
};
const face = (size, weight=400, serif=false) =>
  weight+' '+size+'px '+(serif ? 'Georgia,"Songti SC","STSong",serif' :
    '"Helvetica Neue","PingFang SC","Microsoft YaHei",sans-serif');
const clean = v => typeof v === 'string' ? v.replace(/\r\n?/g,'\n').trim() : '';
const segmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter(undefined,{granularity:'grapheme'}) : null;
function graphemes(text) {
  if (segmenter) return Array.from(segmenter.segment(text), g=>g.segment);
  const out=[];
  for (const ch of text) {
    const prev = out[out.length-1];
    if (prev && (prev.endsWith('\u200d') || /[\p{Mark}\p{Emoji_Modifier}\u200d\uFE0F]/u.test(ch)
        || (/^\p{Regional_Indicator}$/u.test(prev) && /\p{Regional_Indicator}/u.test(ch)))) {
      out[out.length-1]+=ch;
    } else out.push(ch);
  }
  return out;
}

// Prefer whole words. Split unbroken handles and links only at grapheme boundaries.
function wrap(c,text,width,error) {
  const out=[];
  for (const line of text.split('\n')) {
    const glyphs=graphemes(line);
    if (!glyphs.length) out.push('');
    for (let start=0; start<glyphs.length;) {
      let end=start, good=start, str='';
      while (end<glyphs.length) {
        const candidate=str+glyphs[end];
        if (c.measureText(candidate).width>width) break;
        str=candidate; end++;
        const last=glyphs[end-1], next=glyphs[end]||'';
        if (!(/[0-9a-z]/i.test(last) && /[0-9a-z]/i.test(next))
            && !/[（《“‘【「(]/.test(last) && !/[，。、：；！？）》”’】」,.:;!?)]/.test(next)) good=end;
      }
      if (end===start) throw error();
      if (end<glyphs.length && good>start) end=good;
      out.push(glyphs.slice(start,end).join('').trimEnd());
      start=end;
      while (start<glyphs.length && /^\s+$/.test(glyphs[start])) start++;
      if (out.length>90) throw error();
    }
  }
  return out;
}

function path(c,d,color) {
  c.fillStyle=color; c.fill(new Path2D(d));
}
function disk(c,x,y,r,color) {
  c.fillStyle=color; c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fill();
}
function star(c,x,y,r,color) {
  c.save(); c.translate(x,y); c.scale(r,r);
  path(c,'M0 -1Q.1 -.1 1 0Q.1 .1 0 1Q-.1 .1 -1 0Q-.1 -.1 0 -1',color);
  c.restore();
}
function rect(c,x,y,w,h,color) {
  c.fillStyle=color; c.fillRect(x,y,w,h);
}
function skyGradient(c,y,bottom,colors) {
  const gradient=c.createLinearGradient(0,y,0,bottom);
  colors.forEach((color,i)=>gradient.addColorStop(i/(colors.length-1),color));
  return gradient;
}
function scene(c,h,t,night,warm) {
  // The extra height of a sparse card extends the sky, never the sun or the boat.
  let seed=41;
  const random=()=>((seed=seed*16807%2147483647)/2147483647);
  c.save();
  c.beginPath(); c.rect(0,0,WIDTH,h); c.clip();
  const horizon=h*.644, scaleY=h/410;
  rect(c,0,0,WIDTH,horizon+1,skyGradient(c,0,horizon,t.sky));
  if (night) {
    for(let i=0;i<110;i++)disk(c,random()*WIDTH,random()*h*.52,random()*1.5+.45,t.cloud);
    for(const [x,y,r] of [[146,.14,14],[314,.27,8],[496,.18,11],[857,.12,6],[958,.22,8]]) star(c,x,y*h,r,t.disc);
  }
  const sunY=horizon*.58;
  disk(c,701,sunY,Math.min(130,h*.255),t.disc);
  c.save(); c.scale(1,scaleY);
  c.globalAlpha=night ? .32 : .82;
  path(c,'M-20 128Q16 109 54 111Q133 69 229 113Q268 104 301 128H-20M76 141H349L245 146H76Z',t.cloud);
  path(c,'M485 170Q512 159 543 160Q578 138 635 161L736 170ZM885 94Q931 74 974 81Q1022 42 1090 62V94Z',t.cloud);
  c.globalAlpha=1;
  path(c,'M0 215L147 165L233 197L359 139L477 199L560 171L689 225L834 181L1080 237V266H0Z',t.ridge);
  path(c,'M0 155Q151 181 250 215L385 183Q481 193 604 250L709 233L883 146L995 181L1080 152V267H0Z',t.hill);
  path(c,'M608 265Q728 246 788 218Q882 164 951 139L1080 97V269Z',t.land);
  path(c,'M0 176Q105 172 213 223T474 265H0Z',t.land);
  c.restore();
  rect(c,0,horizon,WIDTH,h-horizon,skyGradient(c,horizon,h,t.water));
  // A broken reflection beneath the late sun.
  c.translate(0,horizon);
  for(let i=0;i<175;i++) {
    c.globalAlpha=.08+random()*.24;
    rect(c,random()*WIDTH,random()*(h-horizon),random()*98+14,random()*3+1,t.sail);
  }
  for(let i=0;i<59;i++) {
    c.globalAlpha=.3+random()*.59;
    const k=i/59;
    rect(c,701+(random()-.7)*(k+.45)*148,k*(h-horizon),random()*132*(1.2-k)+9,random()*4+1,night?t.sail:t.disc);
  }
  c.globalAlpha=1;
  // Distance pines, then the foreground headlands.
  const tree=(x,y,size,color)=>{
    c.save(); c.translate(x,y); c.scale(size,size);
    path(c,'M-1 0L-1 -5L-14 -5L-7 -18L-11 -18L-5 -29L-8 -29L0 -51L9 -29L6 -29L12 -17L8 -17L15 -5L2 -5L2 0Z',color);
    c.restore();
  };
  c.save(); c.scale(1,scaleY);
  if (!warm) {
    for(let i=0;i<46;i++){
      const x=775+random()*305;
      tree(x,-35-(x-775)*.41, .34+random()*.44,t.land);
    }
  }
  path(c,'M0 -79Q42 -63 117 -20L210 8L257 13H0Z',t.near);
  path(c,'M720 36L800 22Q848 14 910 -14T1080 -70V38Z',t.near);
  if (warm) {
    c.save(); c.translate(935,-19);
    path(c,'M-17 0L-9 -69H10L17 0Z',t.sail);
    path(c,'M-15 -20L-12 -36H13L15 -20ZM-13 -71V-87L0 -98L13 -87V-71Z',t.near);
    rect(c,-6,-86,12,12,t.disc); rect(c,-18,-73,36,6,t.near); c.restore();
  } else {
    for(let i=0;i<18;i++){
      const x=2+random()*140;
      tree(x,-59+x*.44,.55+random()*1.38,t.near);
    }
    for(let i=0;i<21;i++){
      const x=841+random()*241;
      tree(x,27-(x-829)*.35,.5+random()*1.27,t.near);
    }
  }
  path(c,'M-10 152V61Q75 63 147 109Q222 125 306 147ZM818 152Q893 127 996 104L1080 84V152Z',t.near);
  c.restore();
  c.translate(413,(h-horizon)*.52);
  c.scale(Math.min(1.26,scaleY**.6),Math.min(1.26,scaleY**.6));
  path(c,'M-45 13L18 16L59 12L29 22H-3Z M-11 29L71 30L42 34Z',t.hill);
  rect(c,1,-114,3,120,t.near);
  path(c,'M0 -106L0 -6Q-28 -11 -62 -7Z',t.sail);
  path(c,'M8 -97Q35 -64 55 -14L8 -8Z',t.cloud);
  path(c,'M-76 -1L74 -8Q61 7 48 11H-57Z',t.near);
  path(c,'M2 -114L-32 -109L2 -100Z',t.flag);
  c.restore();
  if(!night){
    for(const [x,y,r] of [[319,.145,1],[365,.218,.65],[212,.165,.56]]) {
      c.save(); c.translate(x,y*h); c.scale(r,r);
      path(c,'M-24 0Q-12 -3 0 4Q10 -7 26 -6Q13 -3 1 10Q-12 1 -24 0',t.near);
      c.restore();
    }
  }
}

function loadPhoto(value) {
  if (!value) return Promise.resolve(null);
  const problem = () => new Error('照片无法读取，请重新选择一张本机照片。');
  if (typeof value!=='string' || value.length>44739270 ||
      !/^data:image\/jpeg;base64,\/9j\/[A-Za-z0-9+/]*={0,2}$/.test(value)) throw problem();
  return new Promise((resolve,reject)=>{
    const image=new Image();
    image.onload=()=>image.naturalWidth>0 && image.naturalHeight>0 ? resolve(image) : reject(problem());
    image.onerror=()=>reject(problem());
    image.src=value;
  });
}
function portrait(c,image,x,y,size,paper) {
  c.save();
  const w=image.naturalWidth,h=image.naturalHeight,edge=Math.min(w,h);
  disk(c,x,y,size/2+12,paper);
  c.beginPath(); c.arc(x,y,size/2,0,Math.PI*2); c.clip();
  c.drawImage(image,(w-edge)/2,(h-edge)*.34,edge,edge,x-size/2,y-size/2,size,size);
  c.restore();
}

window.drawSocialCard = async data => {
  const d=data||{}, en=d.lang==='en';
  const palette = Object.prototype.hasOwnProperty.call(THEMES,d.theme)?d.theme:'lake';
  const t=THEMES[palette];
  const title=clean(d.nickname), city=clean(d.city), tagline=clean(d.tagline),
        bio=clean(d.bio), looking=clean(d.looking), contact=clean(d.contact);
  const interests=clean(d.interests).split(/[，、,;；\n]+/u).map(clean).filter(Boolean);
  const skills=Array.isArray(d.skills) ? d.skills.map(s=>clean(s?.name)).filter(Boolean) : [];
  const tooLong=()=>new Error('内容太多，一张交友卡放不下。请缩短介绍或少选几项。');
  const bits=[title,city,tagline,bio,looking,contact,...interests,...skills];
  if (!bits.some(Boolean) && !d.photo) throw new Error('请至少选择一项要展示的资料。');
  if (bits.length>120 || bits.join('').length>8000) throw tooLong();
  const image=await loadPhoto(d.photo);
  const canvas=document.createElement('canvas');
  canvas.width=WIDTH;
  const c=canvas.getContext('2d');
  if(!c)throw new Error('无法生成图片，请重新打开书房再试。');
  const chunks=[];
  let y=0;
  const line=(text,x,baseline,font,color)=>{
    c.font=font; c.fillStyle=color; c.fillText(text,x,baseline);
  };
  function paragraph(text,x,width,size,leading,color,weight=400,serif=false) {
    const font=face(size,weight,serif);
    c.font=font;
    const lines=wrap(c,text,width,tooLong);
    const top=y;
    chunks.push(()=>lines.forEach((s,i)=>line(s,x,top+leading*(i+.5)+size*.35,font,color)));
    y+=lines.length*leading;
  }
  const divider=()=>{
    const top=y;
    chunks.push(()=>rect(c,PAD,top,INNER,2,t.rule)); y+=2;
  };
  const nameWidth=INNER-(image?312:0);
  if (title) {
    const hello=en?'Hello, I’m':'你好，我是';
    const origin=y;
    chunks.push(()=>{
      line(hello,PAD,origin+34,face(36,600),t.accent);
      if(!image && title.length<7) {
        star(c,WIDTH-PAD-56,origin+83,39,t.highlight);
        star(c,WIDTH-PAD-9,origin+42,15,t.muted);
      }
    });
    y+=49;
    let size=110;
    while (size>74) {
      c.font=face(size,700,true);
      if (c.measureText(title).width<=nameWidth) break;
      size-=4;
    }
    paragraph(title,PAD,nameWidth,size,Math.ceil(size*1.21),t.ink,700,true);
  }
  if(city){
    if(title)y+=9;
    const top=y;
    chunks.push(()=>{
      c.save(); c.translate(PAD+16,top+24);
      path(c,'M0 19Q-16 5 -16 -5A16 16 0 1 1 16 -5Q16 5 0 19Z',t.muted);
      disk(c,0,-5,6,t.paper); c.restore();
    });
    paragraph(city,PAD+48,nameWidth-48,35,50,t.muted,500);
  }
  if (image) y=Math.max(140,y);
  if(tagline){
    if(y)y+=26;
    paragraph(tagline,PAD,INNER,48,66,t.ink,600,true);
  }
  if(bio){
    if(y)y+=tagline?14:27;
    paragraph(bio,PAD,INNER,39,61,t.body);
  }
  function collection(label,items,chips) {
    const left=PAD+183;
    const top=y;
    chunks.push(()=>line(label,PAD,top+43,face(33,600),t.muted));
    if(!chips){
      paragraph(items.join('  ·  '),left,WIDTH-PAD-left,36,57,t.ink,500);
      return;
    }
    const font=face(35,500);
    c.font=font;
    let x=left;
    for(const text of items) {
      const lines=wrap(c,text,WIDTH-PAD-left-48,tooLong);
      const w=Math.max(66,Math.ceil(Math.max(...lines.map(s=>c.measureText(s).width)))+44);
      if(x!==left && (x+w>WIDTH-PAD || lines.length>1)) { x=left; y+=79; }
      const tx=x,ty=y,h=lines.length*53+12;
      chunks.push(()=>{
        disk(c,tx+32,ty+32,32,t.light); disk(c,tx+w-32,ty+32,32,t.light);
        disk(c,tx+32,ty+h-32,32,t.light); disk(c,tx+w-32,ty+h-32,32,t.light);
        rect(c,tx+32,ty,w-64,h,t.light);rect(c,tx,ty+32,w,h-64,t.light);
        lines.forEach((s,i)=>line(s,tx+22,ty+i*53+45,font,t.ink));
      });
      x+=w+14;
      if(lines.length>1) { y+=h-65;x=WIDTH; }
    }
    y+=65;
  }
  if(interests.length||skills.length) {
    if(y){ y+=38;divider();y+=35; }
    if(interests.length)collection(en?'I enjoy':'我喜欢',interests,true);
    if(skills.length){
      if(interests.length)y+=22;
      collection(en?'I can':'我会',skills,false);
    }
  }
  if (looking) {
    if(y)y+=36;
    const top=y;
    chunks.push(()=>{
      rect(c,PAD,top,6,y-top,t.accent);
      line(en?'I’d like to meet':'想认识',PAD+31,top+31,face(33,600),t.accent);
    });
    y+=46;
    paragraph(looking,PAD+31,INNER-31,39,59,t.ink,500);
  }
  const foot=[];
  const contactFont=face(36,500);
  if(contact) {
    c.font=contactFont;
    foot.push(...wrap(c,contact,INNER-185,tooLong));
  }
  const footer=contact?82+foot.length*53:0;
  const bodyHeight=y;
  const base=bodyHeight+footer+116;
  const height=Math.max(MIN_HEIGHT,base+344);
  if(height>MAX_HEIGHT)throw tooLong();
  const sky=Math.min(852,height-base);
  canvas.height=height;
  rect(c,0,0,WIDTH,height,t.paper);
  scene(c,sky,t,palette==='ink',palette==='sun');
  if(image)portrait(c,image,WIDTH-PAD-142,sky+39,282,t.paper);
  c.save(); c.translate(0,sky+53+Math.min((height-base-sky)*.4,145));
  for(const draw of chunks)draw();
  c.restore();
  if(footer) {
    rect(c,0,height-footer,WIDTH,footer,t.footer);
    const baseline=height-footer+80;
    line(en?'Say hi':'联系我',PAD,baseline,face(32,600),t.highlight);
    foot.forEach((s,i)=>line(s,PAD+183,baseline+53*i,contactFont,t.paper));
  }
  return canvas;
};

// Some macOS WebViews display a canvas but return "data:," for all encoders.
// These cards are opaque. Write only their RGB pixels, with no metadata.
function rawPNG(canvas) {
  const w=canvas.width,h=canvas.height;
  const rgba=canvas.getContext('2d').getImageData(0,0,w,h).data;
  const stride=1+w*3, count=stride*h;
  // zlib with stored DEFLATE blocks: 2 header bytes, 5 per block, 4 for Adler-32.
  const compressed=2+5*Math.ceil(count/65535)+count+4;
  const bytes=new Uint8Array(8+12+13+12+compressed+12);
  const view=new DataView(bytes.buffer);
  let n=0;
  const uint=value=>{ view.setUint32(n,value); n+=4; };
  const crcTable=new Uint32Array(256);
  for(let i=0;i<256;i++){
    let v=i;
    for(let bit=0;bit<8;bit++)v=(v>>>1)^((v&1)?0xedb88320:0);
    crcTable[i]=v;
  }
  function chunk(type,len,write){
    uint(len);
    const start=n;
    for(const ch of type)bytes[n++]=ch.charCodeAt(0);
    write();
    let crc=0xffffffff;
    for(let i=start;i<n;i++)crc=crcTable[(crc^bytes[i])&255]^(crc>>>8);
    uint(~crc);
  }
  uint(0x89504e47);uint(0x0d0a1a0a);
  chunk('IHDR',13,()=>{
    uint(w);uint(h);
    bytes.set([8,2,0,0,0],n); n+=5;
  });
  chunk('IDAT',compressed,()=>{
    bytes[n++]=0x78;bytes[n++]=0x01;
    let a=1,b=0,pixel=0;
    for(let start=0;start<count;start+=65535) {
      const len=Math.min(65535,count-start);
      bytes[n++]=start+len===count?1:0;
      view.setUint16(n,len,true);view.setUint16(n+2,~len,true);n+=4;
      for(let i=start;i<start+len;i++) {
        // Filter byte zero at the start of each row, then RGB triplets.
        const v=i%stride===0?0:rgba[pixel++];
        if(pixel%4===3)pixel++;
        bytes[n++]=v;
        a=(a+v)%65521; b=(b+a)%65521;
      }
    }
    uint((b<<16)|a);
  });
  chunk('IEND',0,()=>{});
  const parts=[];
  for(let i=0;i<n;i+=16384)parts.push(String.fromCharCode(...bytes.subarray(i,i+16384)));
  return 'data:image/png;base64,'+btoa(parts.join(''));
}
window.socialCardPNG = async canvas => {
  if(canvas.width!==WIDTH || canvas.height<MIN_HEIGHT || canvas.height>MAX_HEIGHT)
    throw new Error('交友卡片尺寸有误，请重新生成。');
  let png='';
  try { png=canvas.toDataURL('image/png'); } catch { /* try the local pixel buffer */ }
  if(png.startsWith('data:image/png;base64,iVBORw0KGgo'))return png;
  return rawPNG(canvas);
};
})();
