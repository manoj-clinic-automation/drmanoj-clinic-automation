// node walk_s1373_js.js <lab.js> <jsdom dir> -- the bar in a made-up phone
const fs=require('fs'),path=require('path'),JD=require(path.join(process.argv[3],'node_modules','jsdom'));const src=fs.readFileSync(process.argv[2],'utf8');
let R=[];const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+w));};const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function phone(o){const d=new JD.JSDOM('<html><body><main><p>home</p></main></body></html>',{runScripts:'outside-only',url:'https://x.test/finance/mine'}),w=d.window;w.L=[];
 const N={permission:o.perm,requestPermission:async()=>{w.L.push('ask');N.permission=o.answer||'granted';return N.permission;}};if(!o.none){w.Notification=N;w.PushManager=function(){};
 const reg={active:true,pushManager:{getSubscription:async()=>null,subscribe:async()=>({toJSON:()=>({endpoint:'e'})})},showNotification:async t=>w.L.push('note')};
 Object.defineProperty(w.navigator,'serviceWorker',{value:{register:async()=>reg}});}
 w.fetch=async(u,x)=>{if(u.includes('status'))return{json:async()=>Object.assign({ok:true,lab:true,agent:false,ready:true,subs:0},o.st||{})};if(u.includes('key'))return{json:async()=>({ok:true,key:'AAAA'})};if(u.includes('subscribe')){w.L.push('saved');return{ok:!o.bad,status:500};}return{ok:true,json:async()=>({})};};
 w.eval(src);await wait(40);w.bar=()=>w.document.getElementById('s1373bar');return w;}
(async()=>{let w=await phone({perm:'default'});ok('A1 alert off: one bar with one button, at the top; the phone is not asked by itself',w.bar()&&w.document.querySelector('main').firstChild===w.bar()&&!w.L.includes('ask'),w.L);
 w.bar().querySelector('button').click();await wait(60);ok('A2 one tap + Allow: joined, saved, a note shown',w.L.join()==='ask,saved,note'&&/चालू ✓/.test(w.bar().textContent),w.L);await wait(6100);ok('A3 the bar leaves',!w.bar());
 w=await phone({perm:'granted'});ok('A4 already allowed: joined again by itself, no bar',w.L.join()==='saved'&&!w.bar(),w.L);
 w=await phone({perm:'denied'});ok('A5 blocked: the bar says how to allow, no dead button',w.bar()&&/Allow/.test(w.bar().textContent)&&w.bar().querySelector('button').hidden);
 w=await phone({perm:'default',answer:'denied'});w.bar().querySelector('button').click();await wait(40);ok('A6 he pressed Block: nothing saved, the way back is said',!w.L.includes('saved')&&/Allow/.test(w.bar().textContent),w.L);
 w=await phone({perm:'default',bad:true});w.bar().querySelector('button').click();await wait(40);ok('A7 the save failed: it says so, never "on"',!/चालू ✓/.test(w.bar().textContent)&&!w.bar().querySelector('button').hidden);
 w=await phone({perm:'default',st:{lab:false}});ok('A8 not a lab login: nothing',!w.bar()&&!w.L.length);
 w=await phone({none:true});ok('A9 a browser without alerts: it says to open in Chrome',w.bar()&&/Chrome/.test(w.bar().textContent));
 console.log('RESULT S1373-JS '+R.filter(Boolean).length+'/'+R.length);process.exit(0);})();
