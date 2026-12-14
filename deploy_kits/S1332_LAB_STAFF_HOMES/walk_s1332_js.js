// walk_s1332_js.js <sukhveer.html> <ranjit.html> -- S1332's browser walk (jsdom, made-up rows). 'RESULT S1332JS n/N'.
const fs=require('fs'); const {JSDOM}=require('jsdom');
const [SU,RA]=process.argv.slice(2); let R=[];
const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+String(w||'').slice(0,200)));};
const U='https://followup.dr-manoj.in'; const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
const ROW=(n,x)=>Object.assign({name:n,lab_no:'2412041',tests:'CBC, ESR',doctor:'Dr Bhatia',dth:false,due:'9:30',late_min:0,step:'Running',url:'/finance/lab/report?k=1'},x||{});
const LAB={ok:true,counts:{samples:26,reported:15,pending:9,urgent:2,carried:2},desk_url:'/finance/lab/desk',
 carried:[ROW('Mohan Lal',{since:'kal 9:40 pm',step:'Sample in'}),ROW('Hari Om',{since:'kal 10:15 pm',dth:true})],
 urgent:[ROW('Ramesh Kumar'),ROW('Sunita Devi',{late_min:40,step:'Entered · print baaki',url:'//evil.example/x'})],
 pending:[ROW('Kamla Gupta',{due:'11:00'}),ROW('Vinod Sharma'),ROW('Pooja Singh')],pending_more:4,
 subah:{n:6,url:'/finance/lab/subah'},
 offtime:{rows:[{ipd:'4420',at:'9:40 pm',tests:'KFT',say:'Dr Bhawna ka OK baaki — laptop khula rakhiye',tone:'blue'},{ipd:'4417',at:'9:05 pm',tests:'CBC',say:'Dr Bhawna: RETEST',tone:'red'}]}};
function mk(file,labAns,log){return new JSDOM(fs.readFileSync(file,'utf8'),{url:U+'/finance/mine',runScripts:'dangerously',pretendToBeVisual:true,beforeParse(w){
 w.fetch=(u,o)=>{log.push([u,o&&o.method,o&&o.body]);const J=(s,j)=>Promise.resolve({ok:s===200,status:s,json:()=>Promise.resolve(j)});
  if(/mine\/api/.test(u))return J(200,{ok:true,att:{ok:true,inn:true,at:'10:48'}});
  if(/aaj\/api\/line/.test(u))return J(200,{ok:true,show:true,open:1,late:0,fetch:[]});
  if(/pending-counts/.test(u))return J(200,{ok:true,blood:4,xray:2});
  if(/staff_home/.test(u))return labAns?J(200,labAns):J(404,{});
  if(/offtime/.test(u))return J(200,{ok:true,id:7});
  return J(404,{});};}});}
(async()=>{
 try{let log=[];const dom=mk(SU,LAB,log);await wait(300);const d=dom.window.document,t=d.body.textContent;
  ok('J1 Sukhveer: counts and the three lists',/26 samples/.test(t)&&/15 report ho gayi/.test(t)&&/Kal raat se baaki · 2/.test(t)&&/Urgent · 2/.test(t)&&/Baaki · 7/.test(t)&&/\+ 4 aur/.test(t));
  ok('J2 Aaj ka kaam · 1 baaki',d.getElementById('kaam').textContent==='Aaj ka kaam · 1 baaki',d.getElementById('kaam').textContent);
  ok('J3 Report baaki (clinic) 6',!d.getElementById('rep').hidden&&d.getElementById('repn').textContent==='6');
  ok('J4 Meri attendance in 10:48 ✓',d.getElementById('att').textContent==='in 10:48 ✓',d.getElementById('att').textContent);
  ok('J5 DTH off time box open, with its lines',!d.getElementById('off').hidden&&!d.getElementById('offb').hidden&&/RETEST/.test(d.getElementById('olines').textContent));
  ok('J6 no place buttons, no Subah card for him',d.getElementById('places').hidden&&d.getElementById('subah').hidden);
  const bad=[...d.querySelectorAll('a.pt')].find(a=>/Sunita/.test(a.textContent));
  ok('J7 a row link that is not this site falls back to the lab desk',bad&&bad.getAttribute('href')==='/finance/lab/desk',bad&&bad.getAttribute('href'));
  d.getElementById('osave').click();await wait(50);
  ok('J8 Save with no IPD: asks for it, sends nothing',/IPD no. likhiye/.test(d.getElementById('omsg').textContent)&&!log.some(x=>/offtime/.test(x[0])));
  d.getElementById('ipd').value='4421';d.getElementById('osave').click();await wait(100);
  const p=log.find(x=>/offtime/.test(x[0]));
  ok('J9 Save posts {ipd} to NK\'s door and says Saved ✓',p&&p[1]==='POST'&&p[2]==='{"ipd":"4421"}'&&d.getElementById('osave').textContent==='Saved ✓',JSON.stringify(p)+d.getElementById('osave').textContent);
 }catch(e){ok('SU SETUP',false,e.stack);}
 try{let log=[];const dom=mk(RA,LAB,log);await wait(300);const d=dom.window.document;
  ok('J10 Ranjit: place buttons, Subah 6, no off-time box, no Report baaki',!d.getElementById('places').hidden&&/6 kaam/.test(d.getElementById('subahn').textContent)&&d.getElementById('off').hidden&&d.getElementById('rep').hidden&&!log.some(x=>/pending-counts/.test(x[0])));
 }catch(e){ok('RA SETUP',false,e.stack);}
 try{let log=[];const dom=mk(SU,null,log);await wait(300);const d=dom.window.document;
  ok('J11 NK route not built yet (404): the lab card shows its link only; no off-time box',/abhi Lab desk kholiye/.test(d.getElementById('labbody').textContent)&&d.getElementById('off').hidden);
 }catch(e){ok('404 SETUP',false,e.stack);}
 console.log('RESULT S1332JS '+R.filter(x=>x).length+'/'+R.length);process.exit(0);
})();
