// Run with node --test tests/browser_social.cjs. No profile, display or network is used.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { runInNewContext } = require('node:vm');
const { inflateSync } = require('node:zlib');
const source = readFileSync(join(__dirname, '../persona-core/studio/social.js'), 'utf8');

function fixture(noSegmenter = false) {
  const words = [], images = [], loads = [];
  const width = text => [...text].length * 21;
  const context = {
    measureText: text => ({width:width(text)}),
    fillText(text, x, y) {
      assert.ok(x >= 0 && x + width(text) <= 1080 && y > 0 && y < canvas.height);
      words.push(text);
    },
    drawImage(...args) { images.push(args); },
    createLinearGradient: () => ({addColorStop(){}}),
    beginPath(){}, arc(){}, fill(){}, fillRect(){}, rect(){}, clip(){},
    save(){}, restore(){}, translate(){}, scale(){}
  };
  const canvas = {getContext(name) { assert.equal(name, '2d'); return context; }};
  class Image {
    naturalWidth = 640;
    naturalHeight = 480;
    set src(text) { loads.push(text); this.onload(); }
  }
  const window = {};
  const document = {createElement(name) { assert.equal(name,'canvas'); return canvas; }};
  runInNewContext(source, {
    window, document, Image, Path2D:class {}, btoa,
    Intl: noSegmenter ? {} : Intl
  });
  return { ...window, words, images, loads };
}

test('social card only shows selected public fields and skill names', async () => {
  const { drawSocialCard, words, images } = fixture();
  const card = await drawSocialCard({
    lang:'zh',theme:'lake', nickname:'小许', bio:'周末逛书店。', interests:'乐队、摄影，散步,画画\n写作',
    skills:[{name:'钢琴', proof:'PRIVATE', level:'PRIVATE', years:'PRIVATE'}],
    name:'PRIVATE', phone:'PRIVATE', site:'PRIVATE', email:'PRIVATE', jobs:[{name:'PRIVATE'}]
  });
  assert.equal(card.width,1080);
  assert.equal(card.height,1440);
  assert.deepEqual(words,['你好，我是','小许','周末逛书店。','我喜欢','乐队','摄影','散步','画画','写作','我会','钢琴']);
  assert.equal(images.length,0);
});

test('English, local JPEG portrait and optional fields', async () => {
  const { drawSocialCard, words, loads, images } = fixture();
  const photo = 'data:image/jpeg;base64,/9j/2Q==';
  await drawSocialCard({
    lang:'en', theme:'sun', photo, nickname:'Kai', city:'Seattle', tagline:'Hello!', bio:'I bike.',
    interests:'Biking', looking:'Other cyclists', skills:[{name:'Music'}], contact:'kai@example.com'
  });
  assert.deepEqual(loads,[photo]);
  assert.equal(images.length,1);
  assert.deepEqual(images[0].slice(1,5),[80,0,480,480]);
  assert.deepEqual(words,['Hello, I’m','Kai','Seattle','Hello!','I bike.','I enjoy','Biking','I can','Music',
    'I’d like to meet','Other cyclists','Say hi','kai@example.com']);
});

test('remote URLs and other image data never reach the image decoder', async () => {
  const {drawSocialCard, loads} = fixture();
  for (const photo of ['https://example.org/a.jpg','file:///photo.jpg','data:image/svg+xml;base64,AAAA',
    'data:image/jpeg;base64,aGVsbG8=','data:image/jpeg;base64,/9j/AB==?x']) {
    await assert.rejects(drawSocialCard({nickname:'Kai',photo}),/photo/i);
  }
  assert.deepEqual(loads,[]);
});

for(const fallback of [true,false])test('wraps long names, chips, emoji and handles without loss (fallback '+fallback+')',async()=>{
  const {drawSocialCard,words}=fixture(fallback);
  const cluster='👨🏾‍🎨', name='林'.repeat(45), contact='a'.repeat(128), interest='水'.repeat(80);
  const canvas=await drawSocialCard({
    lang:'zh',theme:'ink',nickname:name, bio:cluster.repeat(35), interests:interest+',🌲', contact
  });
  assert.ok(canvas.height>1440 && canvas.height<=3600);
  assert.equal(words.join(''),'你好，我是'+name+cluster.repeat(35)+'我喜欢'+interest+'🌲联系我'+contact);
  for(const s of words.filter(s=>s.includes('👨'))) assert.match(s,/^(?:👨🏾‍🎨)+$/u);
});

test('empty and oversized cards fail explicitly before painting any text',async()=>{
  const {drawSocialCard,words}=fixture();
  await assert.rejects(drawSocialCard({}),/at least/i);
  await assert.rejects(drawSocialCard({bio:'x'.repeat(8001)}),/too long/i);
  await assert.rejects(drawSocialCard({nickname:'A',bio:'a\n'.repeat(60)}),/too long/i);
  assert.deepEqual(words,[]);
});

test('PNG export only accepts expected dimensions and uses the native encoder when present',async()=>{
  const {socialCardPNG}=fixture();
  await assert.rejects(socialCardPNG({width:20,height:1440}),/size/i);
  await assert.rejects(socialCardPNG({width:1080,height:3601}),/size/i);
  const uri='data:image/png;base64,iVBORw0KGgo=';
  assert.equal(await socialCardPNG({width:1080,height:1440,toDataURL:()=>uri}),uri);
});

test('PNG fallback for older WebViews round-trips RGB pixels including row and block boundaries',async()=>{
  const {socialCardPNG}=fixture();
  const width=1080,height=1440;
  const data=Buffer.alloc(width*height*4);
  for(let i=0;i<data.length;i++)data[i]=i%251;
  const uri=await socialCardPNG({
    width,height,toDataURL:()=>'data:,',
    getContext:()=>({getImageData:()=>({data})})
  });
  const png=Buffer.from(uri.split(',')[1],'base64');
  assert.equal(png.subarray(0,8).toString('hex'),'89504e470d0a1a0a');
  assert.equal(png.readUInt32BE(16),width);
  assert.equal(png.readUInt32BE(20),height);
  assert.equal(png.readUInt16BE(24),0x0802);
  assert.equal(png.toString('ascii',37,41),'IDAT');
  assert.equal(png.toString('ascii',png.length-8,png.length-4),'IEND');
  const rgb=inflateSync(png.subarray(41,41+png.readUInt32BE(33)));
  const stride=width*3+1;
  assert.equal(rgb.length,stride*height);
  for(let y=0;y<height;y++){
    assert.equal(rgb[y*stride],0);
    for(const x of [0,1,365,727,width-1]){
      const start=y*stride+x*3+1, index=(y*width+x)*4;
      assert.deepEqual(rgb.subarray(start,start+3),data.subarray(index,index+3));
    }
  }
});

test('journal postcard uses only explicit details and leaves the location blank by default', async () => {
  const {drawSocialCard,words,loads}=fixture();
  const canvas=await drawSocialCard({lang:'zh',theme:'journal',nickname:'小禾',bio:'喜欢去河边散步。',email:'PRIVATE'});
  assert.equal(canvas.width,1080);
  assert.deepEqual(words,['你好，我是','小禾','喜欢去河边散步。']);
  assert.equal(loads.length,0);
  const second=fixture();
  await second.drawSocialCard({lang:'zh',theme:'journal',nickname:'小禾',city:'Seattle'});
  assert.equal(second.words.filter(x=>x==='Seattle').length,1);
});

test('all social editions preserve the supplied name and omit private fields', async () => {
  const greetings = new Set();
  for (const lang of 'en zh-CN zh-TW ja ko es fr de it pt-BR ru nl pl tr id vi th hi ar sv'.split(' ')) {
    const {drawSocialCard,words} = fixture();
    await drawSocialCard({lang,nickname:'Jo林',email:'PRIVATE',theme:'journal'});
    assert.deepEqual(words.slice(1), ['Jo林']);
    greetings.add(words[0]);
  }
  assert.ok(greetings.size >= 17);
  const {drawSocialCard,words} = fixture();
  await drawSocialCard({nickname:'Alex'});
  assert.equal(words[0],'Hello, I’m');
});
