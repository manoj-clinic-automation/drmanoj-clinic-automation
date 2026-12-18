// page_s1475.js <darpan_kal.html> -- the order tab's own two scripts, run on made-up answers (needs node; a build proof, not run by the installer)
const fs=require("fs"),vm=require("vm");const h=fs.readFileSync(process.argv[2],"utf8");
const a=h.indexOf("/* ---- S1127_DARPAN_TAB_BOOK"),b=h.indexOf("/* ---- S1127 end ---- */",a),c=h.indexOf("/* ---- S1102_ORDER_DAY_WATCH",b),d=h.indexOf("/* ---- S1102 end ---- */",c);
let ok=0,n=0;function ck(k,w,v,g){n++;ok+=!!v;console.log((v?"ok  ":"RED ")+k+" "+w+(v?"":" -- got "+String(g).slice(0,220)));}
function draw(OJ){
 const els={};const mk=id=>els[id]||(els[id]={innerHTML:"",style:{},insertAdjacentHTML(p,x){this.innerHTML=x+this.innerHTML;}});
 const doc={getElementById(id){if(id==="order"||id==="obar")return mk(id);return mk("order").innerHTML.includes('id="'+id+'"')?{remove(){const o=mk("order");o.innerHTML=o.innerHTML.replace(new RegExp('<div[^>]*id="'+id+'"[\\s\\S]*?</div>'),"");}}:null;}};
 const g={console,document:doc,setTimeout(){},JSON,Object,String};g.window=g;vm.createContext(g);
 vm.runInContext('var OWNER_RO=false;var OJ='+JSON.stringify(OJ)+';function el(i){return document.getElementById(i);}function sec(x){return "<div class=sec>"+x+"</div>";}function sellFirst(){return "";}function oaddOpen(){}function oaddClose(){}async function oaddFind(){}function renderOrder(){}function toast(){}',g);
 vm.runInContext(h.slice(a,b),g);vm.runInContext(h.slice(c,d),g);vm.runInContext("renderOrder()",g);return els.order.innerHTML;}
const line={src:"sheet",ref:"1",item:"CROCAL",qty:5,qty_text:"5 strip",sheet:true,stock:"4:2",days:5,coming:"",last:"",last_day:""};
const base=(B,x)=>Object.assign({me:"staff",d1053:{sheet:{present:true,at:"16-12 14:41"},final:B.locked?{at:"14:47"}:null,wrong:[]},book:Object.assign({on:true,day_text:"Fri 18-12-2026",dealers:[],others:[],sent:[],n_lines:0,can:!B.locked},B)},x||{});
const K={n:22,n_dealers:7,when:"Fri 18-Dec",dealers:[{vendor:"KEDAR",lines:[{item:"GEN D3",qty:"10"}]}]};
const old={locked:true,ok_at:"14:47",ok_by:"Darpan",ok_day:"Wed 16-12-2026",ok_today:false},now=Object.assign({},old,{ok_at:"10:23",ok_day:"Fri 18-12-2026",ok_today:true});
let s=draw(base(old));
ck("P1","an older OK: last order's OK with its own day",s.includes("पिछला ऑर्डर OK — Wed 16-12-2026 14:47 (Darpan)"),s);
ck("P2","never today's date beside it, nor 'Aaj'",!s.includes("18-12-2026 14:47")&&!s.includes("Aaj 14:47"),s);
ck("P3","it says the next list has not come",s.includes("नई Marg सूची अभी नहीं आई")&&!s.includes("कोई दवा नहीं"),s);
ck("P4","no system list when the answer carries none",!s.includes("s1102box")&&!s.includes("system ke hisaab"),s);
s=draw(base(now));ck("P5","today's OK reads as before",s.includes("✓ OK — Fri 18-12-2026 10:23 (Darpan)")&&s.includes("आज के ऑर्डर में कोई दवा नहीं"),s);
s=draw(base({locked:false,ok_at:"",ok_by:"",ok_day:"",ok_today:false,dealers:[{sn:"J",short:"Janta",open:true,lines:[line],pending:[]}],n_lines:1}));
ck("P6","a new sheet: the list, the quantity taps and the OK button as before",s.includes("CROCAL")&&s.includes('id="b27fin"')&&!s.includes('id="b27ok"')&&s.includes("5 strip"),s);
s=draw(base({locked:false,ok_day:"",ok_today:false,can:true}));ck("P7","no OK yet and an empty list: the old words",s.includes("आज के ऑर्डर में कोई दवा नहीं"),s);
s=draw(base(old,{kc_hold:K}));ck("P8","were the box on again, an older OK is not called today's",s.includes("s1102box")&&!s.includes("Aaj 14:47")&&s.includes("Aaj ka order record nahi hua")&&s.includes("पिछला ऑर्डर OK"),s);
s=draw(base(now,{kc_hold:K}));ck("P9","and today's empty OK reads as before",s.includes("Aaj 10:23 baje OK hua, par order khaali hai"),s);
const B2=Object.assign({},old);delete B2.ok_day;delete B2.ok_today;s=draw(base(B2));ck("P10","an answer without the new fields draws as before",s.includes("✓ OK — Fri 18-12-2026 14:47 (Darpan)"),s);
console.log("PAGE "+ok+"/"+n);process.exit(ok===n?0:1);
