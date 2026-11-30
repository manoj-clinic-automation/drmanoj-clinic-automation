const src=(()=>{const s=require('fs').readFileSync(process.argv[2]||'check_screens.py','utf8');return s.split('S1022_JS = r"""')[1].split('"""')[0]})();
function mkEl(t){return {tag:t,style:{},children:[],attrs:{},textContent:'',id:'',parentNode:null,
 setAttribute(k,v){this.attrs[k]=v},appendChild(c){c.parentNode=this;this.children.push(c);return c},
 removeChild(c){this.children=this.children.filter(x=>x!==c);c.parentNode=null},
 insertBefore(c,r){c.parentNode=this;this.children.unshift(c)},get firstChild(){return this.children[0]||null}};}
const body=mkEl('body');
let answers=[],ivl=null,lis={};
const document={hidden:false,body,createElement:mkEl,getElementById:id=>body.children.find(c=>c.id===id)||null,addEventListener:(e,f)=>{lis[e]=f}};
const store={};const window={sessionStorage:{getItem:k=>store[k]||null,setItem:(k,v)=>{store[k]=v}},addEventListener(){},fetch:()=>Promise.resolve({ok:true,json:()=>Promise.resolve(answers.shift())})};
window.top=window;window.self=window;
const f=new Function('window','document','fetch','setInterval',src);
answers.push({ok:true,bar:true,open:4,big:'Check karein: 4 kaam baaki',small:'X-ray photo 2 <b>x</b>',btn:'Kholo ›',go:'/finance/checks'});
f(window,document,window.fetch,(fn)=>{ivl=fn});
const tick=()=>new Promise(r=>setTimeout(r,20));
(async()=>{let p=0,n=0;const t=(name,c)=>{n++;if(c)p++;console.log((c?'PASS ':'FAIL ')+name)};
await tick();let b=document.getElementById('ckbar');
t('J1 bar drawn at the top; only its button links to Check karein',b&&body.children[0]===b&&b.tag==='div'&&b.children[1].tag==='a'&&b.children[1].href==='/finance/checks'&&b.attrs.role==='status');
t('J2 words as text, never HTML',b&&b.children[0].children[1].textContent==='X-ray photo 2 <b>x</b>');
t('J3 red, not sticky',b&&b.style.cssText.includes('#b42318')&&!b.style.cssText.includes('sticky'));
t('J7 hidden on paper',body.children.some(c=>c.id==='ckbar-css'&&c.textContent.includes('@media print')));
answers.push({ok:true,bar:true,open:1,big:'Check karein: 1 kaam baaki',small:'',btn:'Kholo ›',go:'/finance/checks'});ivl();await tick();
b=document.getElementById('ckbar');t('J4 count updates in place (one bar)',body.children.filter(c=>c.id==='ckbar').length===1&&b.children[0].children[0].textContent==='Check karein: 1 kaam baaki');
answers.push({ok:true,bar:true,open:0});lis.visibilitychange();await tick();
t('J5 nothing left: the bar is gone',document.getElementById('ckbar')===null);
answers.push(null);ivl();await tick();t('J6 a refused answer draws nothing',document.getElementById('ckbar')===null);
const f2=new Function('window','document','fetch','setInterval',src);body.children=body.children.filter(c=>c.id!=='ckbar');answers=[];let fetched=0;const w2=Object.assign({},window,{fetch:()=>{fetched++;return Promise.resolve({ok:true,json:()=>Promise.resolve(null)})}});w2.top=w2;w2.self=w2;delete w2.__ckbar;
store.ckbar1=JSON.stringify({t:Date.now(),d:{ok:true,bar:true,open:3,big:'Check karein: 3 kaam baaki',small:'',btn:'Kholo ›',go:'/finance/checks'}});f2(w2,document,w2.fetch,()=>{});
t('J8 a kept answer: drawn at once, and asked again at once',document.getElementById('ckbar')&&fetched===1);
console.log('RESULT '+p+'/'+n+(p===n?' GREEN':' RED'));process.exit(p===n?0:1)})();
