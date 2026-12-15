// node walk_s1379_js.js <dir with lab.js bhome.html> <jsdom dir> -- Dr Bhawna's bar in made-up phones; her home's self-renewal
const fs=require('fs'),path=require('path'),JD=require(path.join(process.argv[3],'node_modules','jsdom'));const D=process.argv[2],src=fs.readFileSync(path.join(D,'lab.js'),'utf8');
let R=[];const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+JSON.stringify(w)));};const wait=ms=>new Promise(r=>setTimeout(r,ms));const HI=/[ऀ-ॿ]/;
async function phone(o){const d=new JD.JSDOM('<html><body><main><p>home</p></main></body></html>',{runScripts:'outside-only',url:'https://x.test/finance/mine'}),w=d.window;w.L=[];
 const N={permission:o.perm,requestPermission:async()=>{w.L.push('ask');N.permission=o.answer||'granted';return N.permission;}};if(!o.none){w.Notification=N;w.PushManager=function(){};
 const reg={active:true,pushManager:{getSubscription:async()=>null,subscribe:async()=>({toJSON:()=>({endpoint:'e'})})},showNotification:async t=>w.L.push('note:'+t)};Object.defineProperty(w.navigator,'serviceWorker',{value:{register:async()=>reg}});}
 w.fetch=async(u,x)=>{if(u.includes('status'))return{json:async()=>Object.assign({ok:true,lab:true,desk:true,agent:false,ready:true,subs:0},o.st||{})};if(u.includes('key'))return{json:async()=>({ok:true,key:'AAAA'})};if(u.includes('subscribe')){w.L.push('saved');return{ok:!o.bad,status:500};}return{json:async()=>({ok:true})};};
 w.eval(src);await wait(40);w.bar=()=>w.document.getElementById('s1373bar');return w;}
(async()=>{let w=await phone({perm:'default'});ok('J1 one bar at the top, in English, one button; the phone is not asked by itself',w.bar()&&!HI.test(w.bar().textContent)&&/Switch on phone alerts/.test(w.bar().textContent)&&!w.L.length,w.bar()&&w.bar().textContent);
 w.bar().querySelector('button').click();await wait(60);ok('J2 one tap + Allow: joined, saved, an English note',w.L[0]==='ask'&&w.L[1]==='saved'&&/phone alerts on/.test(w.L[2])&&/are on ✓/.test(w.bar().textContent),w.L);await wait(6100);ok('J3 then the bar goes',!w.bar());
 w=await phone({perm:'granted'});ok('J4 a phone already allowed joins again by itself, no bar',w.L.join()==='saved'&&!w.bar(),w.L);
 w=await phone({perm:'default',st:{subs:1}});ok('J5 one phone is joined: her other screens do not ask',!w.bar()&&!w.L.length);
 w=await phone({perm:'denied',st:{subs:1}});ok('J6 nor does a blocked computer show a red bar then',!w.bar());
 w=await phone({perm:'denied'});ok('J7 blocked and no phone joined: how to allow, in English, no dead button',w.bar()&&/Permissions/.test(w.bar().textContent)&&!HI.test(w.bar().textContent)&&w.bar().querySelector('button').hidden);
 w=await phone({perm:'default',bad:true});w.bar().querySelector('button').click();await wait(40);ok('J8 the save failed: it says so, never "on"',/did not work/.test(w.bar().textContent)&&!/are on/.test(w.bar().textContent));
 w=await phone({none:true});ok('J9 a browser without alerts: said in English',w.bar()&&/cannot receive/.test(w.bar().textContent));
 w=await phone({perm:'default',st:{desk:false}});ok('J10 the lab staff still read Hindi',w.bar()&&HI.test(w.bar().textContent));
 async function home(v){let n=0;const html=fs.readFileSync(path.join(D,'bhome.html'),'utf8').replace(/location\.reload\(\)/g,'window.__r()');const d=new JD.JSDOM(html,{runScripts:'dangerously',url:'https://x.test/finance/mine',beforeParse(w){w.__r=()=>{n++;};w.fetch=async u=>({ok:true,json:async()=>u.includes('mine/api')?{ok:true,version:v,att:{ok:true,n_in:1,total:2,present:[{name:'A',at:'09:00'}]},petty:{ok:true,hand_p:100}}:null});}});await wait(80);return [n,d.window.document.getElementById('attn').textContent];}
 let a=await home('S1379'),b=await home('S9999');ok('J11 her home draws as before and renews only when the version moved',a[0]===0&&a[1]==='1 of 2 in'&&b[0]===1,[a,b]);
 console.log('RESULT S1379-JS '+R.filter(Boolean).length+'/'+R.length);process.exit(0);})();
