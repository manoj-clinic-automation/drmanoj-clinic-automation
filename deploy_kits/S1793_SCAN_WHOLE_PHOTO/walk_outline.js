// walk_s1793.js <scanner_widget.js> <opencv.js> -- S1793: made-up bills, filling the photo or lying on a desk; what outline does the scanner take?
// RESULT n/n. The widget before S1793 is the control (red).
var fs = require("fs"), src = fs.readFileSync(process.argv[2], "utf8"), bad = 0, tot = 0;
function ck(w, ok, x){ tot++; if (!ok) bad++; console.log((ok ? "ok    " : "FAIL  ") + w + (ok ? "" : " -- " + x)); }
function Canvas(w, h){ this.width = w || 300; this.height = h || 150; this.d = null; }
Canvas.prototype.buf = function(){ var n = this.width * this.height * 4; if (!this.d || this.d.length !== n) this.d = new Uint8ClampedArray(n); return this.d; };
Canvas.prototype.getContext = function(){ var c = this; return {
  drawImage: function(s, x, y, w, h){ w = w || s.width; h = h || s.height; var D = c.buf(), S = s.buf(), i, j, a, b, k;      // area mean, as a browser shrinks
    for (j = 0; j < h; j++) for (i = 0; i < w; i++) { var x0 = Math.floor(i * s.width / w), x1 = Math.max(x0 + 1, Math.floor((i + 1) * s.width / w)), y0 = Math.floor(j * s.height / h), y1 = Math.max(y0 + 1, Math.floor((j + 1) * s.height / h)), r = [0, 0, 0], n = 0;
      for (b = y0; b < y1; b++) for (a = x0; a < x1; a++) { k = (b * s.width + a) * 4; r[0] += S[k]; r[1] += S[k + 1]; r[2] += S[k + 2]; n++; }
      k = (j * c.width + i) * 4; D[k] = r[0] / n; D[k + 1] = r[1] / n; D[k + 2] = r[2] / n; D[k + 3] = 255; } },
  getImageData: function(){ return {data: c.buf(), width: c.width, height: c.height}; } }; };
var seed = 7; function rnd(){ seed = (seed * 16807) % (Math.pow(2, 31) - 1); return seed / (Math.pow(2, 31) - 1); }
function bill(W, H, o){                                       // white paper, rows of print, the items box, a stamp box
  var c = new Canvas(W, H), D = c.buf(), i, x, y;
  function px(x, y, v){ var k = (y * W + x) * 4; if (x >= 0 && y >= 0 && x < W && y < H) { D[k] = v; D[k + 1] = v; D[k + 2] = v - 4; } }
  for (i = 0; i < W * H; i++) { D[i * 4] = D[i * 4 + 1] = 226; D[i * 4 + 2] = 220; D[i * 4 + 3] = 255; }
  function words(x0, y0, x1, y1, st){ for (y = y0; y < y1; y += st) for (x = x0; x < x1; x += 7) if (rnd() < 0.7) for (var a = 0; a < 5; a++) for (var b = 0; b < st * 0.5; b++) if (rnd() < 0.55) px(x + a, y + b, 40); }
  function box(x0, y0, x1, y1, t){ for (x = x0; x <= x1; x++) for (i = 0; i < t; i++) { px(x, y0 + i, 30); px(x, y1 - i, 30); } for (y = y0; y <= y1; y++) for (i = 0; i < t; i++) { px(x0 + i, y, 30); px(x1 - i, y, 30); } }
  words(W * .05, H * .04, W * .95, H * .2, 14); words(W * .05, H * .78, W * .95, H * .96, 14);
  if (o.table) { box(Math.round(W * .05), Math.round(H * .24), Math.round(W * .95), Math.round(H * .74), 3); words(W * .08, H * .27, W * .92, H * .42, 16); }
  if (o.empty) { box(Math.round(W * .2), Math.round(H * .3), Math.round(W * .58), Math.round(H * .74), 3); words(W * .62, H * .3, W * .95, H * .74, 16); }
  if (o.stamp) { box(Math.round(W * .45), Math.round(H * .5), Math.round(W * .85), Math.round(H * .76), 4); words(W * .47, H * .53, W * .83, H * .73, 12); words(W * .05, H * .24, W * .95, H * .46, 16); }
  return c;
}
function desk(b, W, H, col, x0, y0){ var c = new Canvas(W, H), D = c.buf(), B = b.buf(), x, y, k;
  for (y = 0; y < H; y++) for (x = 0; x < W; x++) { k = (y * W + x) * 4; var s = 1.06 - 0.2 * (x + y) / (W + H) + (rnd() - .5) * .03, xx = x - x0, yy = y - y0;
    if (xx >= 0 && yy >= 0 && xx < b.width && yy < b.height) { var j = (yy * b.width + xx) * 4; D[k] = B[j]; D[k + 1] = B[j + 1]; D[k + 2] = B[j + 2]; }
    else { D[k] = col[0] * s; D[k + 1] = col[1] * s; D[k + 2] = col[2] * s; } D[k + 3] = 255; } return c; }
function cut(a, b){ var i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error("not in the file: " + a); return src.slice(i, j); }
function run(CV){
  CV.imread = function(c){ var m = new CV.Mat(c.height, c.width, CV.CV_8UC4); m.data.set(c.buf()); return m; };
  var doc = {createElement: function(){ return new Canvas(); }}, win = {};
  var a = cut("  function autoDetect(source){", "  /* ===================== end v2: AUTO-DETECT"), b = cut("  function orderQuad(pts){", "  function cvUpright(page){"), c = cut("  function autoAddCV(src){", "  function dropSrc(i){");
  var api = new Function("CV", "document", "window", "cap", "var cvReady=true,CV_DETECT=640,retakeIdx=-1,pages=[],pageSrc=[],pageCorners=[],blurForceS618=false,blurKeptS618=-1,importQueue=[];" +
    "function arOK(){return true} function $(){return {checked:false,value:''}} function cvWarp(f,q){cap.q=q;return {toDataURL:function(){return ''}}} function cvUpright(p){return p} function blurRefuseS618(){return false}" +
    "function renderPages(){} function updateSaveBar(){} function say(t){cap.say=t} function fullCanvas(x){x.toDataURL=function(){return ''};return x} function autoAdd(){cap.q='autoAdd'}\n" + a + b + c + "\nreturn autoAddCV;");
  function take(cv){ var cap = {}; api(CV, doc, win, cap)(cv); var q = cap.q, s = 0; if (!q || q === "autoAdd") return {part: -1};
    for (var i = 0; i < 4; i++) { var p = q[i], n = q[(i + 1) % 4]; s += p[0] * n[1] - n[0] * p[1]; } return {part: Math.abs(s) / 2 / (cv.width * cv.height), q: q, say: cap.say}; }
  [["a bill with its items box", {table: 1}], ["a bill with an empty column", {empty: 1}], ["a bill with a stamp box", {stamp: 1}], ["a bill with a box and a stamp", {table: 1, stamp: 1}], ["a plain bill", {}]].forEach(function(z){
    [[900, 1200], [1200, 840]].forEach(function(s){ var r = take(bill(s[0], s[1], z[1])); ck("the photo is " + z[0] + " alone, " + (s[0] > s[1] ? "wide" : "upright") + ": nothing is cut off", r.part > 0.95, "keeps " + Math.round(r.part * 100) + "%"); }); });
  [["a wooden desk", [112, 74, 46]], ["a dark desk", [58, 58, 64]], ["a grey desk", [140, 140, 143]]].forEach(function(z){
    var b = bill(660, 880, {table: 1, stamp: 1}), r = take(desk(b, 900, 1200, z[1], 120, 150)), t = [[120, 150], [780, 150], [780, 1030], [120, 1030]];
    var e = r.q ? Math.max.apply(null, t.map(function(p){ return Math.min.apply(null, r.q.map(function(q){ return Math.hypot(p[0] - q[0], p[1] - q[1]); })); })) : 999;
    ck("a bill on " + z[0] + ": its own four corners", e < 20, "out by " + Math.round(e)); });
  ck("the message names the bill and says what to do", src.indexOf("it.dupLine") > 0 && src.indexOf("Doosra bill daalna tha?") > 0, "no");
  console.log("RESULT " + (tot - bad) + "/" + tot); process.exit(bad ? 1 : 0);
}
var m = require(require("path").resolve(process.argv[3]));
(function wait(n){ var c = (m && m.Mat) ? m : (global.cv && global.cv.Mat ? global.cv : null); if (c) return run(c); if (m && typeof m.then === "function" && n === 0) { m.then(function(x){ run(x.Mat ? x : m); }); return; } if (n > 300) { console.log("RESULT x: no OpenCV"); process.exit(2); } setTimeout(function(){ wait(n + 1); }, 100); })(0);
