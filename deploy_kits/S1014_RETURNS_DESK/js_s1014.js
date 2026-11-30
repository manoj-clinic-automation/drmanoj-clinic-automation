// js_s1014.js -- kit S1014: Darpan's tab drawn in jsdom with stubbed doors (no server, no real data).
//   node js_s1014.js <darpan_kal.html> [--control]     needs jsdom (NODE_PATH); last line: S1014 js N/N
const fs=require("fs"); const {JSDOM}=require("jsdom");
const html=fs.readFileSync(process.argv[2],"utf8"); const R=[]; const posts=[];
function ck(n,ok,info){R.push(!!ok);console.log((ok?"PASS ":"FAIL ")+n+" "+(info||""));}
const ST={ok:true,on:true,open:[{id:1,rno:"R-0001",sup:"KEDAR PHARMACEUTICAL",supplier:"KEDAR PHARMACEUTICAL",status:"open",slip:"",slip_url:"/finance/porders/preturn/R-0001/slip",n:1,value:"888",
  lines:[{id:11,item:"TYRO BR",packing:"1*10",batch:"P0804412",expiry:"1/27",qty:6,unit:"पत्ते",reason_label:"एक्सपायरी पास"}]}],past:[],counts:{set_aside:1,slip:0},
  reasons:[{k:"expiry",label:"एक्सपायरी पास"},{k:"slow",label:"नहीं बिकती"},{k:"wrong",label:"गलत माल आया"},{k:"broken",label:"टूटी / ख़राब"},{k:"excess",label:"ज़्यादा आ गया"}]};
const HITS={ok:true,hits:[{item:"TYRO BR",packing:"1*10",shelf:"31:0",batches:[{sup:"KEDAR PHARMACEUTICAL",supplier:"KEDAR PHARMACEUTICAL",packing:"1*10",batch:"B2",expiry:"12/27",bill_no:"9",bill_date:"2026-11-10",rate_p:14800},
 {sup:"KEDAR PHARMACEUTICAL",supplier:"KEDAR PHARMACEUTICAL",packing:"1*10",batch:"P0804412",expiry:"1/27",bill_no:"15",bill_date:"2026-04-17",rate_p:14800}]}]};
function resp(o,st){return Promise.resolve({ok:(st||200)<300,status:st||200,json:()=>Promise.resolve(o),text:()=>Promise.resolve(JSON.stringify(o))});}
const dom=new JSDOM(html,{runScripts:"dangerously",url:"https://followup.dr-manoj.in/finance/darpan/kal",pretendToBeVisual:true,beforeParse(w){
 w.fetch=(u,o)=>{u=String(u);
  if(u.startsWith("/finance/porders/api/preturn/act")){posts.push(JSON.parse(o.body));return resp({ok:true,rno:"R-0001"});}
  if(u.startsWith("/finance/porders/api/preturn/items"))return resp(HITS);
  if(u.startsWith("/finance/porders/api/preturn"))return resp(ST);
  return resp({ok:false},500);};
 w.alert=()=>{throw new Error("alert used");}; w.confirm=()=>{throw new Error("confirm used");};}});
const w=dom.window, d=w.document; const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 await sleep(300);
 ck("J0",typeof w.pr14open==="function"&&String(w.renderOrder).includes("pdraw")&&String(w.loadOrder).includes("pload"),"the block loaded; renderOrder and loadOrder carry it");
 d.getElementById("tabOrder").onclick(); await sleep(400);
 const box=d.getElementById("pr1014");
 ck("J1",box&&box.parentNode===d.getElementById("order")&&box.textContent.includes("डीलर को वापसी (1)")&&box.textContent.includes("TYRO BR"),"the fold drawn in the order tab, its count and line (even when the order list did not open)");
 const a=box&&box.querySelector("a[href*='/slip']"); ck("J2",a&&a.getAttribute("href")==="/finance/porders/preturn/R-0001/slip?print=1"&&!a.target&&a.textContent.includes("A5"),"the A5 print link, same tab (his built-in browser)");
 ck("J3",box&&box.querySelector("details").open,"open while a return waits");
 w.pr14open(); await sleep(50); const q=d.getElementById("pr14q"); ck("J4",!!q,"+ वापसी जोड़ें opens the search");
 q.value="TYR"; q.dispatchEvent(new w.Event("input")); await sleep(500);
 ck("J5",d.getElementById("pr14h").textContent.includes("TYRO BR"),"the search finds the medicine");
 w.pr14pick(0); await sleep(50);
 const on=[...d.querySelectorAll("#pr14f div[onclick^='pr14bt']")].filter(x=>x.style.border.startsWith("2px"));
 ck("J6",on.length===1&&on[0].textContent.includes("P0804412"),"the batch nearest expiry chosen first (P0804412, 1/27)");
 d.getElementById("pr14n").value="3"; w.pr14rs("expiry"); await sleep(20);
 ck("J7",d.getElementById("pr14n").value==="3","picking a reason keeps the quantity");
 w.pr14bt(0); await sleep(20); ck("J8",d.getElementById("pr14n").value==="3","picking a batch keeps the quantity");
 w.pr14bt(1); await w.pr14save({disabled:false}); await sleep(100);
 const p=posts[posts.length-1]; ck("J9",p&&p.do==="add"&&p.item==="TYRO BR"&&p.batch==="P0804412"&&p.sup==="KEDAR PHARMACEUTICAL"&&p.qty===3&&p.reason==="expiry","the save posts the medicine, batch, dealer, 3 and the reason");
 const x=[...d.querySelectorAll("#pr1014 .btn.sm")].find(b=>b.textContent==="✕"); const n0=posts.length;
 x.onclick(); await sleep(30); ck("J10",posts.length===n0&&x.textContent.includes("दोबारा"),"✕ arms first (no dialog)");
 x.onclick(); await sleep(100); ck("J11",posts.length===n0+1&&posts[n0].do==="remove"&&posts[n0].line===11,"the second tap takes the line off");
 ST.open[0].slip="30-11 16:10"; w.pr14close(); w.loadOrder(); await sleep(300);
 ck("J12",![...d.querySelectorAll("#pr1014 .btn.sm")].some(b=>b.textContent==="✕")&&d.getElementById("pr1014").textContent.includes("प्रिंट 30-11"),"a printed slip shows no ✕ (its lines stay as printed)");
 const ok=R.filter(Boolean).length; console.log(ok===R.length?"S1014 js "+ok+"/"+R.length:"S1014 js FAILED "+ok+"/"+R.length); process.exit(0);
})().catch(e=>{console.log("FAIL JX "+e);console.log("S1014 js FAILED");process.exit(0);});
