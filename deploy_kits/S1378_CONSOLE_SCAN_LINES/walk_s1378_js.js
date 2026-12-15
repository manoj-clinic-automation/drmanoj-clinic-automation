// node walk_s1378_js.js <dir with the three files> <jsdom dir> <home.html made by staff_home.page> <tile.js: the portal's script> -- made-up rows only
const fs=require('fs'),path=require('path'),JD=require(path.join(process.argv[3],'node_modules','jsdom'));
const D=process.argv[2];let R=[];const ok=(n,c,w)=>{R.push(!!c);console.log((c?'PASS ':'FAIL ')+n+(c?'':' -- '+JSON.stringify(w)));};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const J=(b,o)=>({ok:!(o&&o.st),status:(o&&o.st)||200,headers:{get:()=>(o&&o.ct)||'application/json'},json:async()=>b,text:async()=>''});
const ST='/scanapp/stationery/api/console',PR='/scanapp/procroom/api/console',XF='/finance/slips/film/order/api/console';
function snap(needs){return {built_epoch:1,day_words:'Tue 15-Dec',order:['needs','papers','cards'],sections:{
 needs:needs,papers:{ok:true,name:'Scans & papers',chip:'2',cls:'w',word:'x',lines:[{dot:'w',text:'2 clinic papers to sort',href:'/scanapp',link:'Asset Register'}]},
 cards:{ok:true,cards:[],head:{chips:[{t:'System: clear',c:'g',href:'#s-system'},{t:needs.chip+' need'+(needs.chip==='1'?'s':'')+' you · 2 staff jobs late',c:'w',href:'#s-needs'}]},layout:{left:['needs'],right:['papers'],open:['needs'],hide:['cards']}}},tile:{needs_n:Number(needs.chip)}};}
const N2={ok:true,name:'Needs you',chip:'2',cls:'w',word:'2 to act · 1 older',lines:[{dot:'w',text:'ALPHA'},{dot:'n',b:'Older — 1',text:'',grp:'needs-old',gshow:'Show 1'},{dot:'n',text:'OLD',ingrp:'needs-old'},{dot:'w',text:'3 days to approve'}]};
const N0={ok:true,name:'Needs you',chip:'0',cls:'g',word:'0 to act',lines:[{dot:'g',text:'Nothing new is waiting for you.'}]};
async function con(needs,doors){const html=fs.readFileSync(path.join(D,'owner_console.html'),'utf8');const e=[];const vc=new JD.VirtualConsole();vc.on('jsdomError',x=>e.push(String(x.message).slice(0,160)));
 const d=new JD.JSDOM(html,{runScripts:'dangerously',url:'https://x.test/finance/console',virtualConsole:vc,beforeParse(w){w.Element.prototype.scrollIntoView=()=>{};w.D=doors;w.asked=[];
  w.fetch=async u=>{w.asked.push(u);if(u.startsWith('/finance/console/api/state'))return J({ok:true,snapshot:JSON.parse(JSON.stringify(snap(needs))),as_of_label:'as of 18:00',building:false});
   if(u in w.D){const v=w.D[u];if(v==='throw')throw new Error('x');if(v==='html')return J({}, {ct:'text/html'});if(v===403)return J({}, {st:403});return J(v);}return J({ok:false});};}});
 await wait(120);const w=d.window;w.errs=e;w.sec=k=>[...w.document.querySelectorAll('#s-'+k+' .body>.line')].map(x=>x.querySelector('.m').textContent);w.cnt=k=>w.document.querySelector('#s-'+k+' .cnt').textContent;w.word=k=>w.document.querySelector('#s-'+k+' .word').textContent;w.chip=()=>[...w.document.querySelectorAll('.hchip')].map(x=>x.textContent);return w;}
const F=(t,u)=>({level:'flag',text:t,url:u}),I=(t,u)=>({level:'info',text:t,url:u});
(async()=>{
 let w=await con(N2,{[ST]:{ok:true,lines:[F('Stationery SHORT — pads','/scanapp/stationery/order/1'),I('Stationery order sent','/stationery/order/2')]},[PR]:{ok:true,lines:[F('Procedure room stock nil','/scanapp/procroom/stock')]},[XF]:{ok:true,lines:[I('X-ray film ordered','/finance/slips/film/order/3')]}});
 ok('K1 flags in Needs you, above the older lines and above his bottom lines',JSON.stringify(w.sec('needs'))===JSON.stringify(['ALPHA','Stationery SHORT — pads','Procedure room stock nil','Older — 1','OLD','3 days to approve']),w.sec('needs'));
 ok('K2 the section, its word and the top bar count them',w.cnt('needs')==='4'&&w.word('needs')==='4 to act · 1 older'&&w.chip().includes('4 need you · 2 staff jobs late'),[w.cnt('needs'),w.word('needs'),w.chip()]);
 ok('K3 information under Scans & papers, its own lines kept',JSON.stringify(w.sec('papers'))===JSON.stringify(['2 clinic papers to sort','Stationery order sent','X-ray film ordered'])&&w.cnt('papers')==='2',w.sec('papers'));
 const a=[...w.document.querySelectorAll('.line>a')].map(x=>x.getAttribute('href')+'|'+x.textContent);
 ok('K4 each opens its own page, named; a path without /scanapp gets it',a.includes('/scanapp/stationery/order/1|Open Stationery')&&a.includes('/scanapp/stationery/order/2|Open Stationery')&&a.includes('/scanapp/procroom/stock|Open Procedure room')&&a.includes('/finance/slips/film/order/3|Open X-ray films'),a);
 w.document.getElementById('asof').disabled=false;w.document.getElementById('asof').click();await wait(80);
 ok('K5 a refresh does not count them twice',w.cnt('needs')==='4'&&w.sec('needs').length===6&&w.chip().includes('4 need you · 2 staff jobs late'),w.cnt('needs'));
 w.D[ST]={ok:true,lines:[]};w.document.getElementById('asof').click();await wait(80);
 ok('K6 a flag put right goes at the next refresh',w.cnt('needs')==='3'&&!w.sec('needs').includes('Stationery SHORT — pads'),w.sec('needs'));
 w=await con(N0,{[ST]:{ok:true,lines:[F('Stationery stock nil','//evil.test/x')]},[PR]:{ok:true,lines:[]},[XF]:{ok:true,lines:[]}});
 ok('K7 with nothing else waiting: the line replaces "Nothing new"; 1 needs you; a foreign address is not a link',JSON.stringify(w.sec('needs'))==='["Stationery stock nil"]'&&w.chip().includes('1 needs you · 2 staff jobs late')&&!w.document.querySelector('#s-needs .line>a'),[w.sec('needs'),w.chip()]);
 w=await con(N2,{[ST]:'throw',[PR]:'html',[XF]:403});
 ok('K8 doors that do not answer are said, one line each; Needs you unchanged',JSON.stringify(w.sec('papers').slice(1))===JSON.stringify(['Stationery: not read just now.','Procedure room: not read just now.','X-ray films: not read just now.'])&&w.cnt('needs')==='2',w.sec('papers'));
 w=await con(N2,{[ST]:{ok:true,lines:[F('<img src=x onerror=1>','/scanapp/a')]},[PR]:{ok:true,lines:[]},[XF]:{ok:true,lines:[]}});
 ok('K9 words are drawn as words; no script error on any page',!w.document.querySelector('#s-needs img')&&w.sec('needs')[1]==='<img src=x onerror=1>'&&!w.errs.length,w.errs);
 // ---- the lab staff's home
 async function home(c){const d=new JD.JSDOM(fs.readFileSync(process.argv[4],'utf8'),{runScripts:'dangerously',url:'https://x.test/finance/mine',beforeParse(w){w.fetch=async u=>u.includes('/finance/lab/api/staff_home')?J({ok:true,counts:c,to_ok_url:'/finance/lab/pending',desk_url:'/finance/lab/pending',carried:[],urgent:[],pending:[]}):J({ok:false});}});await wait(80);return d.window.document;}
 let h=await home({samples:20,reported:18,pending:2,carried:1,urgent:0,to_ok:16}),x=h.getElementById('okn');
 ok('H1 "2 print baaki · 16 OK baaki →" opens the page where both are done; 2 is not said twice',x&&x.textContent==='2 print baaki · 16 OK baaki →'&&x.getAttribute('href')==='/finance/lab/pending'&&!/\d baaki/.test(h.querySelector('.cnt').textContent),x&&x.textContent);
 h=await home({samples:5,reported:5,pending:0,carried:0,urgent:0,to_ok:0});x=h.getElementById('okn');ok('H2 both zero: said once, green',x&&x.textContent==='Sab print aur OK ho gaya ✓',x&&x.textContent);
 h=await home({samples:5,reported:3,pending:2,carried:0,urgent:0});ok('H3 without NK’s count: the card as before',!h.getElementById('okn')&&/2 baaki/.test(h.querySelector('.cnt').textContent),h.querySelector('.cnt').textContent);
 // ---- his Today tile
 async function tile(dr,own){const ids=['ttDay','ttAsOf','ttClinic','ttClinicW','ttSanj','ttSanjW','ttNeeds','ttNeedsW','ttWork','ttWorkW','ttSys'];const d=new JD.JSDOM('<a id="todayTile" hidden>'+ids.map(i=>'<b id="'+i+'"></b>').join('')+'</a>',{runScripts:'outside-only',url:'https://x.test/portal'}),w=d.window;w.asked=[];
  w.fetch=async u=>{w.asked.push(u);if(u.includes('api/tile'))return own?J({ok:true,tile:{needs_n:2,needs_late:1}}):J({}, {st:403});return dr[u]?J(dr[u]):J({}, {st:500});};w.eval(fs.readFileSync(process.argv[5],'utf8'));await wait(60);return w;}
 let t=await tile({[ST]:{ok:true,lines:[F('a','/x'),I('b','/y')]},[PR]:{ok:true,lines:[F('c','/z')]}},true);
 ok('T1 the Today tile says the console’s number (2 + 2 flags), one door down',t.document.getElementById('ttNeeds').textContent==='4'&&t.document.getElementById('ttNeedsW').textContent==='waiting for you · 1 late',t.document.getElementById('ttNeeds').textContent);
 t=await tile({},false);ok('T2 another login: the tile stays hidden and no door of his is asked',t.document.getElementById('todayTile').hidden&&t.asked.length===1,t.asked);
 console.log('RESULT S1378-JS '+R.filter(Boolean).length+'/'+R.length);process.exit(0);})();
