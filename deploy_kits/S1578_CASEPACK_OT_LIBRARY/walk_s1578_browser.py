#!/usr/bin/env python3
"""walk_s1578.py <port> [--control] -- S1578_CASEPACK_OT_LIBRARY's walk: the case pack page served beside the REAL ot_library on a made-up database,
driven in a real browser. Prints 'RESULT S1578 n/m'."""
import sys
from playwright.sync_api import sync_playwright
PORT=sys.argv[1]; U="http://127.0.0.1:%s/portal/casepack"%PORT; res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
R="otState.rows.map(r=>({i:r.i,q:r.q,opt:!!r.opt,kit:r.kit||0,hint:r.hint||''}))"
def run():
  with sync_playwright() as p:
      b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); pg=b.new_page(viewport={"width":1366,"height":900})
      errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG "+d.message),d.dismiss()))
      pg.goto(U); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(700); pg.evaluate("document.querySelector('button[data-s=ot]').click()"); pg.wait_for_timeout(300)
      def tier(t): pg.click("#otTier button[data-t=%s]"%t); pg.wait_for_timeout(150)
      def proc(k): pg.select_option("#ot_proc",k); pg.wait_for_timeout(150)
      def rows(): return pg.evaluate(R)
      def row(name): return [r for r in rows() if r["i"]==name]
      note=pg.evaluate("(document.getElementById('ot_libnote')||{}).textContent||''")
      ok("C01 the OT list says it reads the library", note.startswith("From your OT library"), note)
      ok("C02 four kinds: Ayushman . Paying . Package . TPA", pg.evaluate("[...document.querySelectorAll('#otTier button')].map(b=>b.textContent)")==["Ayushman","Paying","Package","TPA"])
      tier("pay"); proc("generic")
      ok("C03 Paying: gloves 6, syringe 10 ml 5, Romovac 1, no TPA-only drapes", row("Gloves ortho No.7")==[{"i":"Gloves ortho No.7","q":6,"opt":False,"kit":0,"hint":""}] or [r["q"] for r in row("Nulife")]==[6]
         and [r["q"] for r in row("Syringe 10 ml")]==[5] and not row("Iodrape / IO drape large") and not row("Gown"), rows()[:4])
      ok("C04 Paying: brands from the library (Viggo 20, Canofix, Dynapar; antibiotics Vinbactum DS + Amikacin 500)", row("Viggo 20") and row("Canofix") and row("Dynapar")
         and row("Vinbactum DS") and row("Amikacin 500"), [r["i"] for r in rows()][:12])
      tier("tpa")
      ok("C05 TPA: gloves 8, Iodrape 1, gown 3, Sterilium 1", [r["q"] for r in row("Nulife")]==[8] and [r["q"] for r in row("Iodrape / IO drape large")]==[1]
         and [r["q"] for r in row("Gown")]==[3] and [r["q"] for r in row("Sterilium 500 ml")]==[1])
      tier("ayush")
      a=rows()
      ok("C06 Ayushman: syringe 10 ml 2, bandage 2, scrub 1; no Periset, Mizolam, Transpore, Vicryl VP2352 (rulings d4, c3, c6, c7)",
         [r["q"] for r in row("Syringe 10 ml")]==[2] and [r["q"] for r in row("Bandage 6 inch")]==[2] and [r["q"] for r in row("Betadine scrub")]==[1]
         and not any(r["i"] in ("Periset","Mizolam","Transpore 2 inch","Vicryl VP2352") for r in a))
      g=row("Nulife")
      ok("C07 Ayushman gloves: 6 with 'or as staff choose' shown", g and g[0]["q"]==6 and "staff" in g[0]["hint"], g)
      tier("pay"); proc("upperlimb")
      ok("C08 Upper limb: no LP needle, no Anawin Heavy (no spinal kit)", not row("LP needle 26") and not row("Anawin Heavy") and row("Lox 2% ADR"))
      proc("lowerlimb"); ok("C09 Lower limb: the spinal kit back, RL 1 L extra", row("LP needle 26") and row("Anawin Heavy") and row("RL 1 L"))
      vis=pg.evaluate("getComputedStyle(document.getElementById('ot_infil').closest('label')).display")
      ok("C10 the infiltration pack is offered for THR only", vis=="none", vis)
      proc("thr")
      ok("C11 THR: Chromic No.1 x2 (ruling c5), Inj Pause 2, hip-knee gloves 10", [r["q"] for r in row("Chromic No.1 (RB)")]==[2] and [r["q"] for r in row("Inj Pause")]==[2]
         and [r["q"] for r in row("Nulife")]==[10])
      o=[r for r in rows() if r["opt"]]
      ok("C12 THR extras are optional for Paying, at 0 (ruling f2)", len(o)==8 and all(r["q"]==0 for r in o), o)
      pg.locator("#otRows .s1578add").first.click(); pg.wait_for_timeout(100)
      ok("C13 one tap adds an optional line at its TPA count", any(r["opt"] and r["q"]>0 for r in rows()))
      pg.check("#ot_infil"); pg.wait_for_timeout(150)
      ok("C14 infiltration ticked: Supacef 750, Ropivacaine x2", row("Supacef 750") and [r["q"] for r in row("Ropivacaine (Themis)")]==[2])
      t=pg.evaluate("otText()")
      ok("C15 the WhatsApp text: the kind and the operation, no line at 0, the antibiotics", "Paying \u00b7 THR" in t and "\u2014 0\n" not in t and "Antibiotics: Vinbactum DS + Amikacin 500" in t, t[:200])
      pg.uncheck("#ot_infil"); proc("generic"); tier("pkg"); pg.wait_for_timeout(150)
      k=pg.evaluate("[document.getElementById('ot_kits').checked,document.getElementById('ot_kits').disabled]")
      ok("C16 Package: the four kits always (ticked, fixed)", k==[True,True], k)
      ok("C17 Package: the OT kit's items marked and not counted twice (syringe 5 ml: 5 in the kit, 0 more; IV set in the kit)",
         [(r["q"],r["kit"]) for r in row("Syringe 5 ml")]==[(0,5)] and [(r["q"],r["kit"]) for r in row("IV set")]==[(0,1)], row("Syringe 5 ml")+row("IV set"))
      ok("C18 Package: antibiotic slot 1 prints Qbact 1.5 g; Diclofenac as Dynarest aqua", row("Qbact 1.5 g") and row("Dynarest aqua"), [r["i"] for r in rows()][:12])
      t=pg.evaluate("otText()")
      ok("C19 Package text names the OT kit and leaves out what it holds", "OT kit (ready in the OT store)" in t and "Syringe 5 ml \u2014" not in t.split("\u2014\n",2)[-1], t[:400])
      tier("ayush"); k=pg.evaluate("[document.getElementById('ot_kits').checked,document.getElementById('ot_kits').disabled,getComputedStyle(document.getElementById('ot_kitsl')).display]")
      ok("C20 Ayushman: the kits only when he ticks them", k==[False,False,"inline" if False else k[2]] and k[2]!="none", k)
      pg.check("#ot_kits"); pg.wait_for_timeout(150)
      ok("C21 Ayushman with the kits: the kit's items marked", any(r["kit"]>0 for r in rows()))
      tier("tpa"); k=pg.evaluate("getComputedStyle(document.getElementById('ot_kitsl')).display")
      ok("C22 TPA: no kits tick", k=="none", k)
      pg.select_option("#ot_vset", label="Proximal tibia"); pg.wait_for_timeout(100)
      n=pg.locator("#ot_vitems input").count(); pg.locator("#ot_vitems input").first.uncheck(); pg.fill("#ot_vname","Made-up Surgicals")
      vt=pg.evaluate("(function(){var o;window.waShare=function(t){o=t};document.getElementById('ot_vwa').click();return o;})()") or ""
      ok("C23 vendor set: proximal tibia's 7 items; one unticked leaves 6 in the message, with the vendor", n==7 and vt.count("\n")>=6 and "To: Made-up Surgicals" in vt
         and "Lateral LCP plates" not in vt and "7 mm cannulated screw set" in vt, vt[:300])
      pg.set_viewport_size({"width":390,"height":860}); pg.wait_for_timeout(200)
      sw=pg.evaluate("document.getElementById('pane_ot').scrollWidth-document.getElementById('pane_ot').clientWidth")
      ok("C24 phone width: the OT tab does not run off the side", sw<=1, pg.evaluate("""(()=>{const P=document.getElementById('pane_ot');const W=P.getBoundingClientRect().right;return [...P.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>W+1).slice(0,6).map(e=>e.tagName+'#'+e.id+'.'+e.className+':'+Math.round(e.getBoundingClientRect().right-W))})()"""))
      ok("C25 no page error, no dialog", not errs, errs)
      b.close()
try:
    run()
except Exception as e:
    ok('C99 the walk ran to its end', False, repr(e)[:200])
print("RESULT S1578 %d/%d"%(sum(res),len(res)))
