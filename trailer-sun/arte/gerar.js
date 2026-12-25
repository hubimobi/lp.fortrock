// Gera os JPG. Uso: node gerar.js (com `python3 -m http.server 8123` rodando em trailer-sun/)
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
for(const [q,h,n] of [['',1350,'arte-whatsapp-grupo.jpg'],['?story',1920,'arte-whatsapp-status.jpg']]){const p=await b.newPage({viewport:{width:1080,height:h}});await p.goto('http://localhost:8123/arte/arte.html'+q);await p.evaluate(()=>document.fonts.ready);
console.log(n,await p.evaluate(()=>[document.documentElement.scrollHeight,document.documentElement.scrollWidth,[...document.images].every(i=>i.naturalWidth>0)]));await p.screenshot({path:__dirname+'/'+n,type:'jpeg',quality:92})}await b.close()})()
