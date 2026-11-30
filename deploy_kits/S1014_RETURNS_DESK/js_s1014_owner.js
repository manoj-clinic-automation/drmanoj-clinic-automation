// js_s1014_owner.js -- kit S1014: his Returns section (purchase_return.OWNER_HTML, read from the module file) in jsdom, doors stubbed.
//   node js_s1014_owner.js <purchase_return.py>     last line: S1014 owner js N/N
const fs=require("fs"); const {JSDOM}=require("jsdom");
const py=fs.readFileSync(process.argv[2],"utf8"); const m=py.match(/OWNER_HTML = r'''([\s\S]*?)'''/); const R=[]; const posts=[];
function ck(n,ok,info){R.push(!!ok);console.log((ok?"PASS ":"FAIL ")+n+" "+(info||""));}
const ST={ok:true,on:true,open:[{id:1,rno:"R-0001",supplier:"KEDAR PHARMACEUTICAL",slip:"30-11 15:20",slip_url:"/finance/porders/preturn/R-0001/slip",n:2,value:"1,064",
 lines:[{id:11,item:"TYRO BR",packing:"1*10",batch:"P0804412",expiry:"1/27",qty:6,unit:"strips",value:"888",reason_label:"Near expiry",by:"Darpan",at:"30-11",src_bill:"15",src_date:"17-04-2026"},
 {id:12,item:"C2CAL SYP",packing:"200ML",batch:"UNL2756",expiry:"2/27",qty:2,unit:"pcs",value:"176",reason_label:"Broken / damaged",by:"you",at:"30-11",src_bill:"12",src_date:"15-04-2026"}]}],
 past:[{rno:"R-0000",supplier:"JANTA",withdrawn:"20-11"}],counts:{set_aside:0,slip:1,open_value:"1,064"},reasons:[{k:"expiry",label:"Near expiry"},{k:"slow",label:"Not selling"}]};
function resp(o){return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(o)});}
const dom=new JSDOM("<!doctype html><html><body><div>top</div>"+(m?m[1]:"")+"</body></html>",{runScripts:"dangerously",url:"https://followup.dr-manoj.in/finance/porders/flow",beforeParse(w){
 w.fetch=(u,o)=>{u=String(u);if(u.includes("/act")){posts.push(JSON.parse(o.body));return resp({ok:true});}
  if(u.includes("/items"))return resp({ok:true,hits:[{item:"TYRO BR",packing:"1*10",shelf:"",batches:[{sup:"K",supplier:"K",batch:"B1",expiry:"3/27",bill_no:"1",bill_date:"2026-11-01",rate_p:100}]}]});return resp(ST);};
 w.alert=()=>{throw new Error("alert");}; w.confirm=()=>{throw new Error("confirm");};}});
const w=dom.window,d=w.document,sleep=t=>new Promise(r=>setTimeout(r,t));
(async()=>{await sleep(200); const b=d.getElementById("s1014");
 ck("K1",m&&b&&b.textContent.includes("Returns to dealers")&&b.querySelectorAll("tr").length===3&&b.textContent.includes("Slip printed 1"),"the section, its two lines, its chips");
 const a=b.querySelector("a[href*='slip']"); ck("K2",a&&a.getAttribute("href").endsWith("?print=1"),"Print slip opens the A5 slip");
 const wd=[...b.querySelectorAll("button")].find(x=>x.textContent==="Withdraw"); wd.onclick(); await sleep(20);
 ck("K3",posts.length===0&&wd.textContent.includes("again"),"Withdraw arms first (no dialog)"); wd.onclick(); await sleep(80);
 ck("K4",posts.length===1&&posts[0].do==="withdraw"&&posts[0].rno==="R-0001","the second tap withdraws R-0001");
 w.s1014open(); const q=d.getElementById("s1014q"); q.value="TY"; q.dispatchEvent(new w.Event("input")); await sleep(450); w.s1014pick(0); await sleep(20);
 d.getElementById("s1014n").value="4"; w.s1014rs("slow"); await sleep(10); await w.s1014save({disabled:false}); await sleep(80);
 const p=posts[posts.length-1]; ck("K5",p.do==="add"&&p.item==="TYRO BR"&&p.batch==="B1"&&p.qty===4&&p.reason==="slow","Record a return posts the medicine, batch, 4 and the reason");
 const ok=R.filter(Boolean).length; console.log(ok===R.length?"S1014 owner js "+ok+"/"+R.length:"S1014 owner js FAILED "+ok+"/"+R.length);})().catch(e=>console.log("FAIL KX "+e+"\nS1014 owner js FAILED"));
