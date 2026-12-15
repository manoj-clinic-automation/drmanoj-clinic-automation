// walk_s1369_js.js -- S1369's browser walk (jsdom, made-up answers): node walk_s1369_js.js <sukhveer.html> <ranjit.html> <jsdom dir>
const fs=require('fs'),path=require('path');const JD=require(path.join(process.argv[4],'node_modules','jsdom'));
let R=[];const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+String(w).slice(0,300)));};
const LAB={ok:true,desk_url:'/finance/lab/pending',counts:{samples:3,reported:1,pending:2},carried:[],urgent:[{name:'A',lab_no:'1',url:'/finance/lab/report?k=x|1',tests:'CBC'}],pending:[{name:'B',lab_no:'2',url:'/finance/lab/report?k=x|2',tests:'CBC'}],pending_more:4,subah:{n:2,url:'/finance/lab/subah'},offtime:{rows:[{ipd:'12',say:'x',tone:'red',url:'/finance/lab/offtime/do?e=7'}]}};
const list=(open,partial)=>({ok:true,person_on:true,open,partial,sections:[{key:'first',rows:[{id:'j',kind:'fetch',fetch:{url:'/scanapp/staff-jobs/api/line',field:'n'}}]}]});
function run(f,A){return new Promise(res=>{const d=new JD.JSDOM(fs.readFileSync(f,'utf8'),{runScripts:'dangerously',url:'https://x.test/finance/mine',beforeParse(w){
 w.fetch=u=>{const v=A[u.split('?')[0]];return Promise.resolve({ok:v!==undefined,json:()=>v==='HTML'?Promise.reject(1):Promise.resolve(JSON.parse(JSON.stringify(v||{ok:false})))});};}});setTimeout(()=>res(d.window),250);});}
const vis=(w,id)=>w.getComputedStyle(w.document.getElementById(id)).display!=='none';
(async()=>{
 const J='/scanapp/staff-jobs/api/line',L='/finance/aaj/api/list',S='/finance/lab/api/staff_home',B='/finance/slips/api/pending-blood';
 let w=await run(process.argv[2],{[S]:LAB,[L]:list(1,false),[J]:{n:0},[B]:{ok:true,blood:3}});let t=i=>w.document.getElementById(i).textContent;
 ok('J1 Sukhveer: the doors not his (Dr Bhatia, DTH lab, Subah ki list) are not drawn; his off-time box and Report baaki are',!vis(w,'places')&&!vis(w,'subah')&&vis(w,'off')&&vis(w,'rep'));
 ok('J2 his list has work: "1 baaki", no tick; Report baaki 3',/1 baaki/.test(t('kaam'))&&!/✓/.test(t('kaam'))&&t('repn')==='3',t('kaam'));
 const h=[...w.document.querySelectorAll('#labbody a')].map(a=>a.getAttribute('href'));
 ok('J3 the lab card is filled and every patient row opens his own lab list',h.length===3&&h.every(x=>x==='/finance/lab/pending')&&w.document.querySelector('#olines a').getAttribute('href')==='/finance/lab/offtime/do?e=7',h);
 w=await run(process.argv[2],{[S]:'HTML',[L]:list(0,false),[J]:{n:0},[B]:{ok:true,blood:0}});
 ok('J4 the lab list did not come: the card says so; the off-time box is still there',/abhi nahi aayi/.test(t('labbody'))&&vis(w,'off'),t('labbody'));
 ok('J5 everything read and nothing left: the tick',/✓/.test(t('kaam')),t('kaam'));
 w=await run(process.argv[2],{[S]:LAB,[L]:list(0,false),[B]:{ok:true,blood:0}});
 ok('J6 one part not read: no tick',!/✓/.test(t('kaam')),t('kaam'));
 w=await run(process.argv[2],{[S]:LAB,[B]:{ok:true,blood:0}});
 ok('J7 the list itself not read: no tick',!/✓/.test(t('kaam')),t('kaam'));
 w=await run(process.argv[3],{[S]:LAB,[L]:list(0,false),[J]:{n:0}});
 ok('J8 Ranjit: his place buttons and Subah ki list, no off-time box, no Report baaki',vis(w,'places')&&vis(w,'subah')&&!vis(w,'off')&&!vis(w,'rep')&&/2 kaam/.test(t('subahn')));
 console.log('RESULT S1369-JS '+R.filter(Boolean).length+'/'+R.length);process.exit(0);})();
