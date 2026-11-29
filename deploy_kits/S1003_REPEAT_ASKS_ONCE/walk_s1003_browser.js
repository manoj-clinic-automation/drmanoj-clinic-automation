// walk_s1003_browser.js -- kit S1003_REPEAT_ASKS_ONCE: the desk page (rendered from a COPY of the database by walk_s1003.py)
// run in jsdom; the X-ray / Proc slip's repeat question driven by taps. Prints PASS / FAIL lines and one RESULT line.
// Usage: node walk_s1003_browser.js <page.html> <tag> <pick.json>      (NODE_PATH must reach jsdom)
const fs = require("fs");
const { JSDOM, VirtualConsole } = require("jsdom");
const html = fs.readFileSync(process.argv[2], "utf8"), tag = process.argv[3] || "";
const errs = [], res = [];
const vc = new VirtualConsole();
vc.on("jsdomError", (e) => errs.push(String(e && e.message || e)));
const saves = [];
const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc,
  beforeParse(w) {
    w.fetch = function (u, o) {
      if (String(u).indexOf("/api/save") >= 0) return new Promise(function (res) { saves.push(function (body) {
        res({ status: 200, json: function () { return Promise.resolve(body); } }); }); });
      return new Promise(function () {}); };
    w.alert = function () {}; w.confirm = function () { return true; };
  } });
const W = dom.window, D = W.document;
function ok(n, c) { res.push([n, !!c]); console.log((c ? "PASS  " : "FAIL  ") + n); }
function dupw() { return Array.from(D.querySelectorAll("#sel .dupw")); }
function btn(a) { const b = D.querySelector('#sel .dupw button[data-a="' + a + '"]'); if (b) b.click(); return !!b; }
const pick = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
function tile(name) { return Array.from(D.querySelectorAll("#tiles button")).find((b) => b.firstChild && b.firstChild.textContent === name); }
function add(name) { const b = tile(name); if (b) b.click(); return !!b; }
function lines() { return D.querySelectorAll("#sel .it").length; }
function sides() { return Array.from(D.querySelectorAll("#sel .it")).map((it) => { const b = it.querySelector(".nm b"); return b ? b.textContent : ""; }).join(","); }
function reset() { let g = 0, x; while ((x = D.querySelector("#sel .it button.x")) && g++ < 20) x.click(); }
try {
  const EN = tag.indexOf("eng") >= 0;
  ok("the page ran without a script error (" + errs.length + ")", errs.length === 0);
  ok("the tiles are there (a sided X-ray and a line with no side)", !!tile(pick.sided) && !!tile(pick.flat));
  const go = D.getElementById("xp_go"), SAVE = "Save X-ray / Proc";
  ok("the Save button reads its own words", go.textContent === SAVE);
  if (EN) {
    reset(); add(pick.sided); add(pick.sided);
    ok("English: the question and the grey Save", dupw().length === 1 && /was the X-ray done on both sides\?/.test(dupw()[0].textContent)
       && /Yes — Left \+ Right/.test(dupw()[0].textContent) && /Yes will write on the slip/.test(dupw()[0].textContent)
       && go.textContent === "Save (answer above first)");
    btn("lr"); ok("English: answered, Save back", go.textContent === SAVE && go.disabled === false);
  } else {
  reset(); add(pick.sided); add(pick.sided);
  ok("a sided X-ray twice: one question, 'dono taraf ka X-ray hua?'", dupw().length === 1 && /dono taraf ka X-ray hua\?/.test(dupw()[0].textContent));
  ok("the two answers and what Haan writes", dupw().length === 1 && /Haan — Left \+ Right/.test(dupw()[0].textContent)
     && /Ek hi tha — doosri hatao/.test(dupw()[0].textContent) && /Left · .* — Right/.test(dupw()[0].textContent));
  ok("Save is grey until it is answered", go.disabled === true && go.textContent === "Save (pehle upar jawab dein)");
  go.click(); ok("Save pressed anyway: nothing is sent", saves.length === 0);
  ok("'Haan — Left + Right': the lines become Left and Right", btn("lr") && sides() === "L,R" && dupw().length === 0);
  ok("Save comes back, with its own words", go.disabled === false && go.textContent === SAVE);
  reset(); add(pick.sided);
  let r = D.querySelector('#sel .it button[data-a="side"][data-v="R"]'); if (r) r.click();
  add(pick.sided); btn("lr");
  ok("first line already Right: the repeat becomes Left", sides() === "R,L" && dupw().length === 0);
  reset(); add(pick.sided); add(pick.sided);
  ok("'Ek hi taraf — do baar' is there too (before and after a reduction)", /Ek hi taraf — do baar/.test(dupw()[0].textContent));
  btn("keep");
  ok("same side twice, kept on purpose: two lines, Save back", lines() === 2 && dupw().length === 0 && go.disabled === false);
  reset(); add(pick.sided); add(pick.sided);
  r = D.querySelectorAll('#sel .it')[1].querySelector('button[data-a="side"][data-v="L"]'); if (r) r.click(); btn("lr");
  ok("the repeat already Left, the first blank: Haan keeps the Left", sides() === "R,L" && dupw().length === 0);
  reset(); add(pick.sided); add(pick.sided);
  ok("'Ek hi tha — doosri hatao': one line left", btn("rm") && lines() === 1 && dupw().length === 0 && go.disabled === false);
  reset(); add(pick.sided); add(pick.sided);
  D.querySelector("#sel .it button.x").click();
  ok("the FIRST line removed with x: the one left asks nothing", lines() === 1 && dupw().length === 0 && go.disabled === false);
  reset(); add(pick.sided); add(pick.sided);
  r = D.querySelectorAll('#sel .it')[1].querySelector('button[data-a="side"][data-v="R"]'); if (r) r.click();
  ok("a side tapped on the repeat while the first has none: still asks", dupw().length === 1 && go.disabled === true);
  reset(); add(pick.sided); add(pick.sided); add(pick.sided);
  ok("three copies: each repeat asks, 'do baar hua?' (no Left + Right)", dupw().length === 2 && !/Left \+ Right/.test(D.getElementById("sel").textContent)
     && /do baar hua\?/.test(dupw()[1].textContent));
  btn("keep"); btn("keep");
  ok("three copies kept on purpose: Save back", dupw().length === 0 && lines() === 3 && go.disabled === false);
  reset(); add(pick.sided);
  r = D.querySelector('#sel .it button[data-a="side"][data-v="B"]'); if (r) r.click();
  add(pick.sided);
  ok("the first line 'B' (both on one film): 'do baar hua?', the B kept", dupw().length === 1 && /do baar hua\?/.test(dupw()[0].textContent)
     && sides().split(",")[0] === "B");
  reset(); add(pick.flat); add(pick.flat);
  ok("a line with no side twice: 'do baar hua?'", dupw().length === 1 && /do baar hua\?/.test(dupw()[0].textContent) && !/Left \+ Right/.test(dupw()[0].textContent));
  ok("'Haan — do baar': both lines kept, Save back", btn("keep") && lines() === 2 && dupw().length === 0 && go.disabled === false);
  reset(); add(pick.sided); add(pick.flat);
  ok("two different lines: no question", dupw().length === 0 && go.disabled === false && lines() === 2);
  D.getElementById("xp_id").value = "4321";
  go.click();
  ok("a save is sent", saves.length === 1 && go.disabled === true);
  add(pick.flat); btn("keep");
  ok("a tile tapped and answered while the save is in flight: Save stays grey", go.disabled === true);
  saves[0]({ ok: false, err: "walk" });
  setTimeout(function () {
    ok("the save comes back refused: Save usable again", go.disabled === false && go.textContent === SAVE);
    ok("no script error after the taps (" + errs.length + ")", errs.length === 0);
    fin();
  }, 50);
  }
  if (EN) { ok("no script error after the taps (" + errs.length + ")", errs.length === 0); fin(); }
} catch (e) { ok("the browser walk ran (" + (e && e.message) + ")", false); fin(); }
function fin() {
const n = res.filter((r) => r[1]).length;
console.log("RESULT " + tag + " " + n + "/" + res.length);
try { W.close(); } catch (e) {}
process.exit(0);
}

