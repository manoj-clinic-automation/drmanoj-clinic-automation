// walk_s1331_js.js <owner_console.html> <her home html> -- S1331's browser walk (jsdom, made-up data). 'RESULT S1331JS n/N'.
const fs=require('fs'); const {JSDOM}=require('jsdom');
const [oc,home]=process.argv.slice(2); let R=[];
const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+String(w||'').slice(0,160)));};
const URL0='https://followup.dr-manoj.in';
const resp=(j)=>Promise.resolve({ok:true,status:200,headers:{get:()=>'application/json'},json:()=>Promise.resolve(j)});
const wait=(ms)=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 try{
  const snap={ok:true,as_of_label:'as of 14:00',snapshot:{built_epoch:1,order:['needs'],sections:{needs:{name:'Needs you',open:true,lines:[
    {dot:'w',text:"Darpan's cash not marked received: 3 days",href:'/finance/darpan/kal',link:'Kal ka hisaab'},
    {dot:'b',text:'Sanjeevni days to approve: 2',href:'/finance/x',link:'Approvals'}]}}}};
  const dom=new JSDOM(fs.readFileSync(oc,'utf8'),{url:URL0+'/finance/console',runScripts:'dangerously',pretendToBeVisual:true,
   beforeParse(w){w.fetch=(u)=>resp(/console\/api\/state/.test(u)?snap:{ok:false});}});
  await wait(300); const d=dom.window.document;
  const fr=d.querySelectorAll('iframe.s1331f');
  ok('C1 one cash card frame on his console',fr.length===1,fr.length);
  ok('C2 it opens Sanjeevni\'s card',fr[0]&&fr[0].getAttribute('src')==='/finance/darpan/kal/card');
  const wrap=fr[0]&&fr[0].parentNode, orig=wrap&&wrap.querySelector('.line');
  ok('C3 the old line is kept hidden under it',orig&&orig.hidden===true&&/not marked received/.test(orig.textContent));
  const other=[...d.querySelectorAll('.line')].find(x=>/days to approve/.test(x.textContent));
  ok('C4 the other Needs-you line is drawn as before',other&&!other.hidden&&!other.closest('.s1331'));
  dom.window.dispatchEvent(new dom.window.MessageEvent('message',{data:{kind:'s1328_height',h:240},origin:URL0,source:fr[0].contentWindow}));
  ok('C5 the card sets its own height',fr[0].style.height==='244px',fr[0].style.height);
  dom.window.dispatchEvent(new dom.window.MessageEvent('message',{data:{kind:'s1328_height',h:900},origin:'https://evil.example',source:fr[0].contentWindow}));
  ok('C6 a message from elsewhere is ignored',fr[0].style.height==='244px',fr[0].style.height);
  fr[0].dispatchEvent(new dom.window.Event('load'));
  ok('C7 if the card does not load, the old line comes back',fr[0].hidden===true&&orig.hidden===false);
 }catch(e){ok('CSETUP',false,e.stack);}
 try{
  const mine={ok:true,att:{ok:true,n_in:1,total:9,present:[{name:'A',at:'09:01'}]},petty:{ok:true,hand_p:120000,last_date:'2026-12-13'},sanj:{ok:true,n:0,days:[]}};
  const dom=new JSDOM(fs.readFileSync(home,'utf8'),{url:URL0+'/finance/mine',runScripts:'dangerously',pretendToBeVisual:true,
   beforeParse(w){w.fetch=(u)=>resp(/mine\/api/.test(u)?mine:{ok:false});}});
  await wait(300); const d=dom.window.document; const f=d.getElementById('cashf'), o=d.getElementById('snjold');
  ok('H1 her home: the card frame, the link hidden',f&&f.getAttribute('src')==='/finance/darpan/kal/card'&&o&&o.hidden);
  ok('H2 her home still fills attendance and the petty book',/1 of 9 in/.test(d.getElementById('attn').textContent)&&/1,200/.test(d.getElementById('pamt').textContent),d.getElementById('pamt').textContent);
  dom.window.dispatchEvent(new dom.window.MessageEvent('message',{data:{kind:'s1328_height',h:300},origin:URL0,source:f.contentWindow}));
  ok('H3 the card sets its height on her home',f.style.height==='304px',f.style.height);
  f.dispatchEvent(new dom.window.Event('load'));
  ok('H4 if the card does not load, the Kal ka hisaab link shows',f.hidden&&!o.hidden);
 }catch(e){ok('HSETUP',false,e.stack);}
 console.log('RESULT S1331JS '+R.filter(x=>x).length+'/'+R.length); process.exit(0);
})();
