// S1026 JS walk: node jswalk_s1026.js <check_screens.py> -- go.js on a made-up page (no browser, no network).
const src=(()=>{const s=require('fs').readFileSync(process.argv[2],'utf8');const p=s.split('S1026_JS = r"""');if(p.length<2)return '';return p[1].split('"""')[0];})();
let pass=0,fail=0;function ok(n,c){if(c){pass++;console.log('PASS '+n);}else{fail++;console.log('FAIL '+n);}}
function el(name){return {name,style:{outline:'',outlineOffset:''},scrolled:0,clicked:0,how:null,
 getBoundingClientRect(){return {top:500,height:40};},scrollIntoView(o){this.scrolled++;this.how=o&&o.block;},click(){this.clicked++;if(this.onclick)this.onclick();}};}
function on(e){return e.style.outline==='3px solid #b42318'&&e.style.outlineOffset==='-3px';}
function run(path,search,sel,opts){opts=opts||{};const timers=[];let url=null;
 const hd={getBoundingClientRect(){return {top:0,height:90};}};
 const document={querySelector:s=>s==='header.hd'?(opts.nohd?null:hd):(sel[s]||null)};
 const window={location:{search,pathname:path,hash:opts.hash||''},history:{state:null,replaceState:(a,b,u)=>{url=u;}},
  pageYOffset:0,sets:0,getComputedStyle:()=>({position:'sticky'}),scrollTo(x,y){this.pageYOffset=y;this.sets++;}};
 const setTimeout=(f,ms)=>{timers.push([f,ms]);timers.sort((a,b)=>a[1]-b[1]);};
 const R={get url(){return url;},window,timers,flush(max){let n=0;while(timers.length&&n<(max||60)){const t=timers.shift();t[0]();n++;}return n;},
  step(ms){const due=timers.filter(t=>t[1]<=ms);due.forEach(t=>{timers.splice(timers.indexOf(t),1);t[0]();});}};
 if(!src)return R;
 new Function('window','document','setTimeout',src)(window,document,setTimeout);return R;}
// 1 PC Check karein: the selected list row
let a=el('qi'),r=run('/finance/checks','?go=first',{'.qi.on':a,'.card.xc':el('x')});
ok('01 Check karein PC: the selected row brought just into view (nearest), outlined red inside its box',a.scrolled===1&&a.how==='nearest'&&on(a));
ok('02 the go word taken off the address',r.url==='/finance/checks');
r.flush();ok('03 the outline goes after a few seconds',a.style.outline===''&&a.style.outlineOffset==='');
// 2 phone: the X-ray card from its top, under the sticky header
let x=el('xc');r=run('/finance/checks','?go=first',{'.card.xc':x,'.lc':el('lc')});
ok('04 phone: the X-ray card from its TOP, just under the sticky header (photo and Photo 1/3 in view)',on(x)&&r.window.pageYOffset===402&&x.scrolled===0);
let x2=el('xc');r=run('/finance/checks','?go=first',{'.card.xc':x2},{nohd:true});ok('05 no sticky header: 8 px above the card',on(x2)&&r.window.pageYOffset===492);
let lc=el('lc');run('/finance/checks','?go=first',{'.lc':lc});ok('06 phone with no picture: the first card',on(lc));
// 3 go=kal
let k=el('kal'),q=el('qi');run('/finance/checks','?go=kal',{'.card.kal':k,'.qi.on':q});ok('07 go=kal: the Kal ki X-ray card first',on(k)&&!on(q));
let q2=el('qi');run('/finance/checks','?go=kal',{'.qi.on':q2});ok('08 go=kal with no Kal card (before 9:30): the first item',on(q2));
let k2=el('kal'),q3=el('qi');run('/finance/checks','?go=first',{'.card.kal':k2,'.qi.on':q3});ok('09 go=first passes the Kal card by',on(q3)&&!on(k2));
// 4 only the older items: the chip opens them, once
let sel={},ck=el('ck'),chip=el('chip');chip.onclick=()=>{sel['form.ck']=ck;};sel['button.chip[data-f="old"]']=chip;
run('/finance/checks','?go=first',sel);ok('10 only "Aur sawaal": its chip opened, the first item outlined',chip.clicked===1&&on(ck));
let sel2={},chip2=el('chip');sel2['button.chip[data-f="old"]']=chip2;r=run('/finance/checks','?go=first',sel2);r.flush(100);
ok('11 the chip is clicked once only, even when nothing comes',chip2.clicked===1);
// 5 Report baaki
let lr=el('lr'),mi=el('miss');r=run('/finance/slips/pending','?t=xray&go=first',{'details[open] .lrow':lr,'details[open] .lrow.miss':mi,'.qi.on':el('no')});
ok('12 Report baaki: the first late row first, centred',on(mi)&&mi.how==='center'&&!on(lr));ok('13 Report baaki: the tab kept in the address',r.url==='/finance/slips/pending?t=xray');
let lr2=el('lr');run('/finance/slips/pending','?go=first&t=xray',{'details[open] .lrow':lr2});ok('14 no late row: the first row',on(lr2));
r=run('/finance/slips/pending','?go=first&t=xray',{'details[open] .lrow':el('l')});ok('15 go first in the address: the rest kept',r.url==='/finance/slips/pending?t=xray');
let ck3=el('ck');run('/finance/slips/pending','?t=xray&go=first',{'form.ck':ck3,'.lc':el('lc')});ok('16 Report baaki never picks Check karein parts',!on(ck3));
// 6 nothing to find; no go word
r=run('/finance/checks','?go=first',{});let n=r.flush(100);ok('17 nothing to attend: tries 12 times, then stops and cleans',n===11&&r.url==='/finance/checks');
let z=el('z');r=run('/finance/checks','',{'.qi.on':z});ok('18 no go word: nothing touched',!on(z)&&r.url===null);
let z2=el('z');r=run('/finance/checks','?go=1234',{'.qi.on':z2});ok('19 an unknown go word: nothing touched',!on(z2)&&r.url===null);
// 7 the page draws late; the page redraws itself (the patients' list arriving); a bar arrives above
let late={},lt=el('late');r=run('/finance/checks','?go=first',late);late['.qi.on']=lt;r.step(150);ok('20 an item drawn a moment later is still found',on(lt));
let s3={},c1=el('xc');s3['.card.xc']=c1;const r3=run('/finance/checks','?go=first',s3);let c2=el('xc');s3['.card.xc']=c2;r3.step(300);
ok('21 the page redraws itself: the new card carries the outline',on(c2));
r3.step(900);ok('22 after the bar arrived (the user has not scrolled): put back at the card once more',r3.window.sets===2);
let s4={},c3=el('xc');s4['.card.xc']=c3;r=run('/finance/checks','?go=first',s4);r.window.pageYOffset=50;r.step(900);ok('23 the user scrolled meanwhile: not moved again',r.window.sets===1);
r3.flush();ok('24 the outline goes from the redrawn card too',!on(c2)&&!on(c1));
r=run('/finance/checks','?go=first',{'.qi.on':el('h')},{hash:'#x'});ok('25 the address keeps its #',r.url==='/finance/checks#x');
console.log('RESULT '+pass+'/'+(pass+fail)+' '+(fail?'RED':'GREEN'));process.exit(fail?1:0);
