/* scanner_full.js -- S1734_SCANNER_FULL (the Scan App chat, session 826, 30-Dec-2026): the phone scanner, full screen.
 * ----------------------------------------------------------------------------------------------------------------
 * HIS FINAL 30-Dec 09:03 IST on the mock-up https://claude.ai/artifact/3pcMqhZqdyGWAhA677Qa6z (v5.1); the plan S820_SCANNER_V3_PLAN.md.
 * A lane tap opens the camera over the whole phone; the paper's border is followed live (red + "Thoda peeche" when a corner is off the
 * picture, and then nothing is captured); a steady page captures itself into a counted stack; Save from the camera, the stamp over it;
 * the review only when a page needs fixing.
 *
 * BESIDE scanner_widget.js, never instead of it: that file serves seven surfaces and is not changed. This one is loaded by the bill
 * intake only, behind the owner's switches scan.v3 / scan.v3_me. It reads window.SCANNER_CONFIG exactly as the widget does and posts the
 * same upload (the same fields, the same client_token, the same retries), so the server sees no difference.
 *
 * COPIED BY SCRIPT, NOT RE-TYPED: every function between "@copied" marks is scanner_widget.js's own text, byte for byte (the finder, the
 * straightening, the blur stop, the upload queue and its stamps, the PDF, the corner handles). copied_s1734.py proves it.
 *
 * window.SCANNER_CONFIG.v3 = {auto: true|false, oldUrl: "/scanapp/intake?old=1" or ""}
 * window.scannerFull = {open(lane label, on the Sanjeevni lane?), relabel(text), version, state()}
 */
(function () {
  if (window.scannerFull) return;
  var CFG = window.SCANNER_CONFIG || {};
  CFG.fileField = CFG.fileField || "file";
  CFG.uploadFields = CFG.uploadFields || {};
  CFG.nameBase = (CFG.nameBase || "scan").toString();
  CFG.backUrl = CFG.backUrl || "/";
  var V3 = CFG.v3 || {};
  var autoPage = true, inlineStamp = true, retryUp = CFG.retryUpload !== false;             // this screen is always the S441 way
  var cvScanOn = (CFG.cvScan === true) && !!CFG.cvUrl;
  var autoOn = V3.auto !== false;
  var HOLD_MS = 1200, STAMP_MS = 10000, RING_MS = 1600, GONE_MS = 900, LOST_MS = 650, TICK_MS = 150;                         // the mock-up's times
  var EDGE = 0.03, STILL = 0.015, SAME = 0.72;                                       // corner to the picture's edge . a corner's move . "this page is in"
  var home = document.getElementById("scanroot");
  if (!home) { return; }

  // ---------------------------------------------------------------- the styles, all under #sfroot
  var st = document.createElement("style"); st.id = "scanner-full-style";
  st.textContent = [
    "body.sf-open{overflow:hidden}body.sf-open>*:not(#sfroot):not(#whoask441){visibility:hidden!important}",
    "#sfroot{position:fixed;left:0;top:0;right:0;bottom:0;height:100vh;height:100dvh;z-index:9990;background:#000;color:#e8edf3;overflow:hidden;overscroll-behavior:none;touch-action:manipulation;",
      "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none}",
    "#sfroot *{box-sizing:border-box}#sfroot button,#sfroot label{margin:0;font-family:inherit;cursor:pointer;line-height:1.2}",
    "#sfroot .sfs{position:absolute;left:0;top:0;right:0;bottom:0;display:none}#sfroot .sfs.on{display:block}",
    "#sfroot #vid,#sfroot #sfov{position:absolute;left:0;top:0;width:100%;height:100%}",
    "#sfroot #vid{object-fit:contain;object-position:50% 50%;background:#000}#sfroot #sfov{pointer-events:none}",
    "#sfroot #sftop{position:absolute;left:0;right:0;top:0;z-index:3;padding:12px 14px 0;background:linear-gradient(#000c,#0000)}",
    "#sfroot .sfbar{display:flex;align-items:center;justify-content:space-between;gap:8px}",
    "#sfroot #sfpill{font-size:15px;font-weight:700;background:#0008;color:#fff;padding:8px 12px;border-radius:18px;line-height:1.15}",
    "#sfroot .sfbar .r{display:flex;align-items:stretch;gap:6px;flex:none}#sfroot .sfbar .r>*{display:flex;align-items:center;white-space:nowrap;background:#0008;border:1px solid #fff4;color:#fff;font-size:15px;min-height:42px;padding:10px 13px;border-radius:21px}",
    "#sfroot .sfchips{display:flex;gap:8px;margin:8px 0 0}#sfroot .sfchip{background:#0008;color:#fff;font-size:14px;font-weight:700;min-height:40px;padding:8px 12px;border-radius:20px;border:2px solid #fff6}",
    "#sfroot .sfchip.on{background:#ffb347;color:#4a2a00;border-color:#ffb347}",
    "#sfroot #hint{width:fit-content;max-width:100%;margin:8px auto 0;padding:5px 14px;border-radius:16px;background:#000a;text-align:center;font-size:16px;font-weight:600;line-height:1.25;color:#fff}#sfroot #hint.off{color:#ff8080}",
    "#sfroot #stampbox{margin:8px 0 0;max-height:30vh;overflow:auto}#sflast{margin-left:auto;align-self:center;background:#0008;color:#bff0cd;font-size:13px;font-weight:700;padding:6px 10px;border-radius:14px;border:1px solid #bff0cd66;white-space:nowrap}",
    "#stampbox .sfst{display:flex;align-items:center;gap:8px;min-height:40px;padding:3px 10px 3px 4px;margin:0 0 5px;border-radius:9px;background:#e4f2e6;border:1px solid #2e7d5b;color:#2d3742}#stampbox .sfst.bad{background:#fdecea;border-color:#b23b3b}#stampbox .sfst.go{background:#fff8e1;border-color:#e0c46a}",
    "#stampbox .sfst img,#stampbox .sfst u{width:26px;height:34px;box-sizing:border-box;text-decoration:none;text-align:center;line-height:32px;object-fit:cover;border-radius:4px;border:1px solid #aaa;flex:none}#stampbox .sfst b{font-size:20px;letter-spacing:.5px;color:#1f3864;white-space:nowrap}",
    "#stampbox .sfst i{font-style:normal;font-size:13px;line-height:1.2;color:#445}#stampbox .sfst .btn{margin-left:auto;min-height:40px;background:#3a5a78;color:#fff;border:0;border-radius:8px;padding:6px 12px;font-size:14px;font-family:inherit;white-space:nowrap}#stampbox .sfnums{font-size:14px;color:#556;margin:0 0 6px}",
    "#sfroot #sfring{position:absolute;left:50%;top:50%;width:86px;height:86px;margin:-43px 0 0 -43px;border-radius:50%;border:5px solid #fff5;z-index:3;display:none}",
    "#sfroot #sfring i{position:absolute;left:-5px;top:-5px;right:-5px;bottom:-5px;border-radius:50%;border:5px solid #43d17a;border-right-color:transparent;border-bottom-color:transparent;transform:rotate(-45deg)}",
    "#sfroot #sfring.go{display:block}#sfroot #sfring.go i{animation:sfspin " + (RING_MS / 1000) + "s linear forwards}@keyframes sfspin{from{transform:rotate(-45deg)}to{transform:rotate(315deg)}}",
    "#sfroot #sfbot{position:absolute;left:0;right:0;bottom:0;height:150px;z-index:3;background:linear-gradient(#0000,#000d 40%)}",
    "#sfroot #sfgal{position:absolute;left:18px;bottom:30px;width:64px;height:84px;border-radius:8px;border:2px dashed #fff9;background:#0006;color:#fff;font-size:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px}#sfroot #sfgal b{font-size:24px}",
    "#sfroot #shootbtn{position:absolute;left:50%;bottom:34px;width:76px;height:76px;margin-left:-38px;border-radius:50%;background:#fff;border:6px solid #999;padding:0}#sfroot #shootbtn:active{background:#cde}",
    "#sfroot #sfstack{position:absolute;left:18px;bottom:30px;width:64px;height:84px;border-radius:8px;border:2px solid #fff;background:#e6e4da;display:none;padding:0;box-shadow:-5px -5px 0 -1px #e6e4da}",
    "#sfroot #sfstack img{width:100%;height:100%;object-fit:cover;border-radius:6px;display:block}",
    "#sfroot #sfcnt{position:absolute;right:-10px;top:-12px;min-width:28px;height:28px;border-radius:14px;background:#43d17a;color:#052;font-weight:800;font-size:16px;line-height:28px;text-align:center;padding:0 6px}",
    "#sfroot #camsave{position:absolute;right:14px;bottom:46px;background:#43d17a;color:#052;border:0;font-weight:800;font-size:16px;min-height:52px;max-width:calc(50vw - 62px);padding:8px 12px;border-radius:14px;display:none}",
    "#sfroot #sfold{position:absolute;left:0;right:0;bottom:6px;text-align:center;font-size:13px}#sfroot #sfold a{color:#cfd8e3;padding:4px 10px}",
    "#sfroot #sfflash{position:absolute;left:0;top:0;right:0;bottom:0;background:#fff;opacity:0;pointer-events:none;z-index:4;transition:opacity .25s}",
    "#sfroot #sfdrop{position:absolute;left:50%;top:32%;width:120px;height:160px;margin-left:-60px;object-fit:cover;background:#f5f3ea;border-radius:6px;box-shadow:0 8px 30px #000;z-index:4;display:none}",
    "#sfroot #sfnote{position:absolute;left:14px;right:14px;top:112px;z-index:7}",
    "#sfroot #sfrev{background:#f3f5f8;color:#2d3742}#sfroot .sfhdr{display:flex;align-items:center;justify-content:space-between;padding:12px 14px 6px;min-height:56px}#sfroot .sfhdr b{font-size:19px}",
    "#sfroot .sfhdr button{background:none;border:0;font-size:17px;color:#3a5a78;font-weight:600;min-height:44px;padding:0 8px 0 0}#sfroot .sfm{margin:0 14px 4px;color:#6b7684;font-size:13px}",
    "#sfroot #sfgrid{position:absolute;left:0;right:0;top:86px;bottom:206px;overflow:auto;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:8px 14px;align-content:start}#sfroot #sfrev.sel #sfgrid{bottom:276px}",
    "#sfroot .sfth{position:relative;aspect-ratio:3/4;background:#fff;border:2px solid #d5deee;border-radius:10px;overflow:hidden;padding:0}#sfroot .sfth img{width:100%;height:100%;object-fit:contain;display:block}",
    "#sfroot .sfth.sel{border-color:#1f9dff;box-shadow:0 0 0 3px #1f9dff44}#sfroot .sfth .no{position:absolute;left:6px;top:6px;background:#3a5a78;color:#fff;border-radius:12px;font-size:13px;font-weight:700;padding:1px 8px}",
    "#sfroot .sfth .wh{position:absolute;left:0;right:0;bottom:0;background:#ffe08ae6;color:#4a2a00;font-size:11px;padding:3px 4px;text-align:center}#sfroot .sfth.add{border-style:dashed;font-size:40px;color:#3a5a78;background:#eef3f9}",
    "#sfroot #sftools{display:none;position:absolute;left:0;right:0;bottom:206px;padding:4px 14px 6px;grid-template-columns:repeat(5,1fr);gap:6px;background:#f3f5f8}#sfroot #sfrev.sel #sftools{display:grid}",
    "#sfroot #sftools button{background:#fff;border:1.5px solid #c9d3df;border-radius:10px;padding:7px 2px;font-size:12px;color:#2d3742;min-height:58px}#sfroot #sftools button b{display:block;font-size:20px}#sfroot #sftools button:disabled{opacity:.35}",
    "#sfroot .sfsave{position:absolute;left:0;right:0;bottom:0;padding:10px 14px 16px;background:#f3f5f8;border-top:1px solid #d5deee;height:206px}#sfroot .sfsave .sfchips{margin:0 0 8px}#sfroot .sfsave .sfchip{background:#fff;color:#2d3742;border-color:#c9d3df}#sfroot .sfsave .sfchip.on{background:#ffb347;border-color:#ffb347;color:#4a2a00}",
    "#sfroot .sfbig{display:flex;align-items:center;justify-content:center;width:100%;min-height:58px;border:0;border-radius:14px;font-size:18px;font-weight:800;color:#fff;background:#2e7d5b}#sfroot .sfbig:disabled{opacity:.45}",
    "#sfroot .sfbig.grey{background:#fff;color:#2d3742;border:2px solid #c9d3df;margin-top:8px;min-height:50px;font-weight:600;font-size:16px}",
    "#sfroot #stage{position:absolute;left:0;top:0;right:0;bottom:0;background:#111;z-index:5}#sfroot #stage .sfhdr button{color:#9cf}#sfroot #stage .sfm{color:#bbb}",
    "#sfroot #sfadj{position:absolute;left:0;right:0;top:92px;bottom:150px;display:flex;align-items:center;justify-content:center}#sfroot #sfadj>div{position:relative;touch-action:none}",
    "#sfroot #cv,#sfroot #ov{display:block;max-width:calc(100vw - 20px);max-height:calc(100vh - 250px);max-height:calc(100dvh - 250px)}#sfroot #ov{position:absolute;left:0;top:0}",
    "#sfroot #loupe{position:absolute;top:8px;right:8px;border:3px solid #1f9dff;border-radius:75px;background:#fff;display:none;pointer-events:none}",
    "#sfroot #stage .sfsave{background:#111;border-color:#333;height:auto}#sfroot #stage .sfbig.grey{background:#222;color:#eee;border-color:#444}",
    "#sfroot #sfask{position:absolute;left:0;top:0;right:0;bottom:0;background:#000a;z-index:8;display:none}#sfroot #sfask>div{position:absolute;left:0;right:0;bottom:0;background:#fff;color:#2d3742;border-radius:16px 16px 0 0;padding:18px 16px 24px}",
    "#sfroot #sfask p{margin:0 0 12px;font-size:18px;font-weight:700;text-align:center}#sfroot input[type=file]{display:none}",
    "#stampbox .sfst.go b,#stampbox .sfst.f b{font-size:15px;letter-spacing:0;white-space:normal}"
  ].join("");
  document.head.appendChild(st);

  // ---------------------------------------------------------------- the screens
  var chips = function (x) { return '<button type=button class="sfchip sfch">\uD83D\uDCC4 Challan hai?</button><button type=button class="sfchip sfsu" style="display:none">\uD83D\uDCCB Summary hai?</button>' + (x || ""); };
  var root = document.createElement("div"); root.id = "sfroot"; root.style.display = "none";
  root.innerHTML =
    '<div class="sfs on" id=sfaim>' +
      '<video id=vid playsinline autoplay muted></video><canvas id=sfov></canvas>' +
      '<div id=sftop><div class=sfbar><span id=sfpill></span><span class=r>' +
        '<label title="PDF / file">\uD83D\uDCC4 File<input type=file id=directfile accept="application/pdf,image/*"></label>' +
        '<button type=button id=sfband>\u2715 Band</button></span></div>' +
        '<div class=sfchips>' + chips('<span id=sflast style="display:none"></span>') + '</div><div id=sfstamps></div><div id=hint></div></div>' +
      '<div id=sfring><i></i></div>' +
      '<div id=sfbot><label id=sfgal><b>\uD83D\uDDBC</b>Gallery<input type=file id=cam accept="image/*" multiple></label>' +
        '<button type=button id=sfstack aria-label="pages"><img id=sfthumb alt=""><span id=sfcnt></span></button>' +
        '<button type=button id=shootbtn aria-label="Capture"></button>' +
        '<button type=button id=camsave></button>' +
        (V3.oldUrl ? '<div id=sfold><a href="' + esc(V3.oldUrl) + '">Purana scanner</a></div>' : '') + '</div>' +
      '<img id=sfdrop alt=""><div id=sfflash></div>' +
    '</div>' +
    '<div class=sfs id=sfrev><div class=sfhdr><button type=button id=sfback>\u2039 Camera</button><b id=sfttl></b><span style="width:70px"></span></div>' +
      '<p class=sfm>Page dabao \u2192 theek karo.</p><div id=sfgrid></div>' +
      '<div id=sftools><button type=button data-t=corners><b>\u2317</b>Kinare</button><button type=button data-t=rotate><b>\u27F3</b>Ghumao</button>' +
        '<button type=button data-t=retake><b>\uD83D\uDCF7</b>Phir se</button><button type=button data-t=move><b>\u25C0</b>Pehle</button><button type=button data-t=del><b>\uD83D\uDDD1</b>Hatao</button></div>' +
      '<div class=sfsave><div class=sfchips>' + chips() + '</div><button type=button class=sfbig id=savebtn></button>' +
        '<div style="display:flex;gap:8px"><button type=button class="sfbig grey" id=sfmore>\uFF0B Camera se</button><label class="sfbig grey" for=cam>\uD83D\uDDBC Gallery se</label></div></div></div>' +
    '<div id=stage style="display:none"><div class=sfhdr><button type=button id=sfadjback>\u2039 Wapas</button><b id=sfadjttl></b><span style="width:70px"></span></div>' +
      '<p class=sfm>Gol handle pakad ke kone par le jao. Beech mein line pakdo \u2192 poori side.</p>' +
      '<div id=sfadj><div><canvas id=cv></canvas><canvas id=ov></canvas><canvas id=loupe width=150 height=150></canvas></div></div>' +
      '<div class=sfsave><button type=button class=sfbig id=addpage>\u2714 Theek hai</button><button type=button class="sfbig grey" id=resetcorners>Reset outline</button></div></div>' +
    '<div id=sfnote><div id=pages></div></div>' +
    '<div id=sfask><div><p id=sfaskq></p><button type=button class=sfbig id=sfaskno>Nahi \u2014 camera par raho</button><button type=button class="sfbig grey" id=sfaskyes>Haan, chhodo</button></div></div>' +
    '<input type=checkbox id=bw checked style="display:none">';
  document.body.appendChild(root);
  home.innerHTML = '<div class=card id=sfhome><div id=stampbox></div><p class=muted style="margin:0"><b>Choose photo</b> aur <b>PDF / file</b> ab camera screen par hain: gallery icon neeche-baayein, file icon upar-daayein.</p>' +
    '<p style="margin:8px 0 0"><a id=backlink href="' + esc(CFG.backUrl) + '">\u2190 back</a></p></div>';

  // ---------------------------------------------------------------- state
  function $(id){ return document.getElementById(id); }
  var cv = $("cv"), ov = $("ov"), ctx = cv.getContext("2d"), octx = ov.getContext("2d");
  var srcImg = null, corners = [], drag = null, last = null, stream = null, pages = [], mode = "doc", batchSeq = 1, importQueue = [];
  var retakeIdx = -1, upq = [], upBusy = false, upSeq = 0, lastQS559 = null, adjGenS559 = 0;
  var CV = null, cvReady = false, cvWhy = "", pageSrc = [], pageCorners = [], adjustIdx = -1, adjustImg = null, adjustScale = 1;
  var CV_MAX_IN = 3300, CV_MAX_OUT = 2400, CV_DETECT = 640, CV_LIVE = 360, CV_PAPER_SAT = 70;       // the widget's own numbers
  var blurS618 = {slot: null, n: 0}, blurKeptS618 = -1, blurForceS618 = false;
  var pageRot = [], pageWhole = [], sel = -1, turning = 0, lastLen = 0;                              // this file's: each page's turn, "poori photo", the page chosen
  var isOpen = false, scr = "aim", asking = false, pushed = false, leaving = false, lane = "", summaryLane = false;

  /*@copied esc*/ function esc(s){ return String(s).replace(/[&<>"']/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); } /*@end*/
  /*@copied token*/ function token(){ var a = new Uint8Array(12); (window.crypto || {getRandomValues: function(x){ for (var i=0;i<x.length;i++) x[i]=Math.floor(Math.random()*256); return x; }}).getRandomValues(a);
    return Array.prototype.map.call(a, function(b){ return ("0" + b.toString(16)).slice(-2); }).join(""); } /*@end*/
  /*@copied hhmm*/ function hhmm(){ var d = new Date(); return String(d.getHours()).padStart(2,"0") + ":" + String(d.getMinutes()).padStart(2,"0"); } /*@end*/
  /*@copied today*/ function today(){ var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2,"0") + "-" + String(d.getDate()).padStart(2,"0"); } /*@end*/
  /*@copied cleanName*/ function cleanName(v, ext){
    v = (v || defaultName()).trim().replace(/[\\/:*?"<>|]+/g, "_").replace(/\s+/g, "_");
    if (!v) v = defaultName();
    if (v.toLowerCase().slice(-(ext.length+1)) !== ("." + ext)) v = v + "." + ext;
    return v;
  } /*@end*/
  /*@copied defaultName*/ function defaultName(){
    if (mode === "idcard") return CFG.nameBase + "_ICard";
    if (mode === "batch")  return CFG.nameBase + "_" + today() + "_" + batchSeq;
    return CFG.nameBase + "_" + today();
  } /*@end*/
  function say(t){ if (t) hintFor(t, 2600); }

  /* ======================= copied from scanner_widget.js: the finder, the straightening, the blur stop ======================= */
  /*@copied arOK*/ function arOK(w, h){
    var wantAR = parseFloat(CFG.expectAspect) || 0, wantTol = parseFloat(CFG.expectTol) || 0.15;   // S618: CFG read at call time
    if (!wantAR || w <= 0 || h <= 0) return true;      // no prior -> judge nothing
    var a = w / h;
    var d = Math.min(Math.abs(a - wantAR) / wantAR,
                     Math.abs(a - 1 / wantAR) * wantAR);   // portrait OR landscape
    return d <= wantTol;
  } /*@end*/
  /*@copied guideRect*/ function guideRect(W, H){
    var wantAR = parseFloat(CFG.expectAspect) || 0;                    // S618: CFG read at call time
    if (!wantAR) return null;
    var m = 0.80, w = W * m, h = w / wantAR;
    if (h > H * m) { h = H * m; w = h * wantAR; }
    return [(W - w) / 2, (H - h) / 2, w, h];
  } /*@end*/
  /*@copied autoDetect*/ function autoDetect(source){
    try {
      var W = source.width, H = source.height;
      if (!W || !H) return null;
      var TW = Math.min(320, W), sc = TW / W, TH = Math.max(8, Math.round(H * sc));
      if (TH < 8 || TW < 8) return null;
      var t = document.createElement("canvas");
      t.width = TW; t.height = TH;
      t.getContext("2d").drawImage(source, 0, 0, TW, TH);
      var D = t.getContext("2d").getImageData(0, 0, TW, TH).data;
      var x, y, p, i, k;

      // ---- 1. the surface, fitted as a SHAPE and not a colour -------------
      // A desk is never one colour in a phone photo. There is a shadow across
      // it, and a flash falls off toward the corners. Fitting a flat colour and
      // calling everything else "document" is how a shadow becomes the document.
      //
      // So the surface is fitted from the ring around the frame as
      //     value = a*x + b*y + c + e*r2        (r2 = squared distance from centre)
      // per channel. The linear terms carry a shadow across the desk; the r2
      // term carries the flash falling off at the corners, which no plane can
      // hold -- that one case was 65% wrong with a flat colour and 45% wrong
      // with a plane.
      //
      // Then it is fitted a SECOND time with the worst tenth of the ring thrown
      // away. When a card or a hand touches the frame edge, the ring is partly
      // document, and an honest first fit is dragged toward it -- which cut a
      // card lying against the edge down to two-thirds of its height.
      var band = Math.max(2, Math.round(Math.min(TW, TH) * 0.05));
      var mx0 = TW / 2, my0 = TH / 2, rn = Math.max(1, mx0 * mx0 + my0 * my0);
      // The r2 term is only in the model when it EARNS its place. Fitted from a
      // ring and extrapolated into the middle of the picture, a curved surface
      // is barely constrained where it matters most -- and left switched on
      // always it bent the fitted desk up toward white in the centre and cut a
      // card on a busy desk down to two-thirds of its height. So the flat model
      // is fitted first and the curved one only replaces it when it explains
      // the ring markedly better, which is exactly the case a flash falloff
      // produces and an ordinary photo does not.
      var USE_R2 = false;
      function basis(x, y){
        var dx = (x - mx0), dy = (y - my0);
        return USE_R2 ? [1, x / TW, y / TH, (dx * dx + dy * dy) / rn]
                      : [1, x / TW, y / TH, 0];
      }
      var ring = [];
      for (y = 0; y < TH; y++) {
        for (x = 0; x < TW; x++) {
          if (x >= band && x < TW - band && y >= band && y < TH - band) continue;
          p = (y * TW + x) * 4;
          ring.push([x, y, D[p], D[p + 1], D[p + 2]]);
        }
      }
      if (ring.length < 24) return null;

      function solve4(M, v){                       // Gaussian elimination, 4x4
        var a = [], r, c2, i2, j2, piv, f;
        for (r = 0; r < 4; r++) a.push(M[r].slice().concat([v[r]]));
        for (c2 = 0; c2 < 4; c2++) {
          piv = c2;
          for (r = c2 + 1; r < 4; r++) if (Math.abs(a[r][c2]) > Math.abs(a[piv][c2])) piv = r;
          if (Math.abs(a[piv][c2]) < 1e-9) { a[c2][c2] = 1; a[c2][4] = 0; continue; }
          var tmp = a[c2]; a[c2] = a[piv]; a[piv] = tmp;
          for (r = 0; r < 4; r++) {
            if (r === c2) continue;
            f = a[r][c2] / a[c2][c2];
            for (j2 = c2; j2 <= 4; j2++) a[r][j2] -= f * a[c2][j2];
          }
        }
        var out = [];
        for (i2 = 0; i2 < 4; i2++) out.push(a[i2][4] / a[i2][i2]);
        return out;
      }
      function fit(samples){
        var co = [], ch2, r2, j3, k3, bb;
        for (ch2 = 0; ch2 < 3; ch2++) {
          var M = [[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0]], v = [0,0,0,0];
          for (r2 = 0; r2 < samples.length; r2++) {
            bb = basis(samples[r2][0], samples[r2][1]);
            for (j3 = 0; j3 < 4; j3++) {
              v[j3] += bb[j3] * samples[r2][2 + ch2];
              for (k3 = 0; k3 < 4; k3++) M[j3][k3] += bb[j3] * bb[k3];
            }
          }
          var sol = solve4(M, v);
          if (!sol) return null;
          co.push(sol);
        }
        return co;
      }
      function at(co, ch2, x, y){
        var bb = basis(x, y);
        return co[ch2][0] * bb[0] + co[ch2][1] * bb[1] + co[ch2][2] * bb[2] + co[ch2][3] * bb[3];
      }
      function residual(co, smp){
        return Math.abs(smp[2] - at(co, 0, smp[0], smp[1])) +
               Math.abs(smp[3] - at(co, 1, smp[0], smp[1])) +
               Math.abs(smp[4] - at(co, 2, smp[0], smp[1]));
      }
      function med(a){ a.sort(function(u, v){ return u - v; }); return a[a.length >> 1] || 0; }

      function medResid(co2, smp){
        return med(smp.map(function(z){ return residual(co2, z); }));
      }
      USE_R2 = false;
      var coFlat = fit(ring);
      if (!coFlat) return null;
      var mFlat = medResid(coFlat, ring);
      USE_R2 = true;
      var coCurve = fit(ring);
      var mCurve = coCurve ? medResid(coCurve, ring) : Infinity;
      var co;
      if (coCurve && mCurve < mFlat * 0.75) { USE_R2 = true; co = coCurve; }
      else { USE_R2 = false; co = coFlat; }
      var rs = ring.map(function(smp){ return residual(co, smp); });
      var cut = rs.slice().sort(function(u, v){ return u - v; })[Math.floor(rs.length * 0.90)];
      var keep = ring.filter(function(smp, ix){ return rs[ix] <= cut; });
      if (keep.length >= 24) { var co2 = fit(keep); if (co2) co = co2; }

      var spread = med(keep.map(function(smp){ return residual(co, smp); }));
      if (spread > 60) return null;               // the light beats the model
      var tol = Math.max(30, spread * 3.5);
      function bgAt(ch, x, y){ return at(co, ch, x, y); }

      // ---- 2. which pixels are not the surface ----------------------------
      var colN = new Int32Array(TW), rowN = new Int32Array(TH), d;
      for (y = 0; y < TH; y++) {
        for (x = 0; x < TW; x++) {
          p = (y * TW + x) * 4;
          d = Math.abs(D[p] - bgAt(0, x, y)) + Math.abs(D[p + 1] - bgAt(1, x, y)) +
              Math.abs(D[p + 2] - bgAt(2, x, y));
          if (d > tol) { colN[x]++; rowN[y]++; }
        }
      }

      // ---- 3. the WIDEST run, not the outermost ---------------------------
      // A finger resting at the edge of the frame is also "not the surface".
      // Taking the outermost qualifying column stretched the box to the frame
      // edge and swallowed it. The document is the biggest coherent thing in
      // the picture, so the widest unbroken run wins and the finger is left out.
      function widestRun(prof, len, other){
        var need = Math.max(3, Math.round(other * 0.12));
        // A short gap does not end the document. Shrinking the picture to 320px
        // blends a dark text line into the white around it, and where that
        // average happens to land on the colour of the desk, one single row
        // reads as background -- a one-pixel slit straight across the card.
        // That split the run in two and handed back the top two-thirds of a
        // licence, confidently. Nothing real has a slit like that, so gaps
        // under 2% of the side are bridged.
        var maxGap = Math.max(1, Math.round(len * 0.02));
        var best = null, s0 = -1, gap = 0, lastOn = -1;
        for (k = 0; k <= len; k++) {
          var on = (k < len) && (prof[k] >= need);
          if (on) {
            if (s0 < 0) s0 = k;
            lastOn = k; gap = 0;
          } else if (s0 >= 0) {
            gap++;
            if (gap > maxGap || k === len) {
              if (!best || (lastOn - s0) > (best[1] - best[0])) best = [s0, lastOn];
              s0 = -1; gap = 0;
            }
          }
        }
        return (best && best[1] > best[0]) ? best : null;
      }
      var cx = widestRun(colN, TW, TH), cy = widestRun(rowN, TH, TW);
      if (window.__scannerDebug) {
        window.__scannerDebug = {TW: TW, TH: TH, tol: tol, spread: spread,
                                 curved: USE_R2, colN: Array.from(colN),
                                 rowN: Array.from(rowN), cx: cx, cy: cy};
      }
      if (!cx || !cy) return null;

      var frac = ((cx[1] - cx[0] + 1) * (cy[1] - cy[0] + 1)) / (TW * TH);
      if (frac < 0.04 || frac > 0.985) return null;

      // ---- 4. does the box actually SIT on an edge? -----------------------
      // The last failure this catches is the quiet one. If the document fills
      // the whole frame, the ring samples the DOCUMENT, the paper becomes the
      // "surface", and the only thing left standing out is the printing -- so
      // the box lands neatly around the text block and looks entirely
      // plausible. Checking that the pixels just outside the box differ from
      // those just inside is what tells the two apart: a real border has a
      // step across it, a text block does not.
      function meanAt(px, py, r){
        var sm = 0, c2 = 0, ax, ay;
        for (ay = Math.max(0, py - r); ay <= Math.min(TH - 1, py + r); ay++) {
          for (ax = Math.max(0, px - r); ax <= Math.min(TW - 1, px + r); ax++) {
            p = (ay * TW + ax) * 4; sm += 0.3 * D[p] + 0.59 * D[p + 1] + 0.11 * D[p + 2]; c2++;
          }
        }
        return c2 ? sm / c2 : 0;
      }
      var steps = [], mid, gap = Math.max(3, Math.round(Math.min(TW, TH) * 0.03));
      mid = (cy[0] + cy[1]) >> 1;
      if (cx[0] - gap >= 0) steps.push(Math.abs(meanAt(cx[0] + gap, mid, 2) - meanAt(cx[0] - gap, mid, 2)));
      if (cx[1] + gap < TW) steps.push(Math.abs(meanAt(cx[1] - gap, mid, 2) - meanAt(cx[1] + gap, mid, 2)));
      mid = (cx[0] + cx[1]) >> 1;
      if (cy[0] - gap >= 0) steps.push(Math.abs(meanAt(mid, cy[0] + gap, 2) - meanAt(mid, cy[0] - gap, 2)));
      if (cy[1] + gap < TH) steps.push(Math.abs(meanAt(mid, cy[1] - gap, 2) - meanAt(mid, cy[1] + gap, 2)));
      if (!steps.length) return null;
      var strong = 0;
      for (i = 0; i < steps.length; i++) if (steps[i] > 10) strong++;
      if (strong < Math.min(2, steps.length)) return null;

      var k2 = 1 / sc;
      var L = Math.max(0, cx[0] * k2), R = Math.min(W, (cx[1] + 1) * k2);
      var T = Math.max(0, cy[0] * k2), Bm = Math.min(H, (cy[1] + 1) * k2);
      if (R - L < 8 || Bm - T < 8) return null;
      // S219 -- the size prior has the last word. A text block inside a bill is
      // not the shape of the bill: margins make it wider and shorter. So a
      // candidate that is not the page we came for is refused, and the caller
      // falls back to the guide rectangle -- which is the right SHAPE in roughly
      // the right place, and one drag from correct. Without a prior this is a
      // no-op and every existing caller behaves exactly as before.
      if (!arOK(R - L, Bm - T)) return null;
      return [[L, T], [R, T], [R, Bm], [L, Bm]];
    } catch (e) { return null; }
  } /*@end*/
  /*@copied enhanceGray*/ function enhanceGray(D, W, H){
    var Wp=W+1, integ=new Float64Array(Wp*(H+1)), x, y, i, p, gy;
    for (y=0;y<H;y++){ var rowsum=0;
      for (x=0;x<W;x++){ p=(y*W+x)*4; gy=0.3*D[p]+0.59*D[p+1]+0.11*D[p+2];
        rowsum+=gy; integ[(y+1)*Wp+(x+1)]=integ[y*Wp+(x+1)]+rowsum; } }
    var s=Math.max(15, Math.floor((W<H?W:H)/8)), half=s>>1;
    var minv=1e9, maxv=-1e9, out=new Float32Array(W*H);
    for (y=0;y<H;y++){ var y1=y-half<0?0:y-half, y2=y+half>=H?H-1:y+half;
      for (x=0;x<W;x++){ var x1=x-half<0?0:x-half, x2=x+half>=W?W-1:x+half;
        var cnt=(x2-x1+1)*(y2-y1+1);
        var sum=integ[(y2+1)*Wp+(x2+1)]-integ[y1*Wp+(x2+1)]-integ[(y2+1)*Wp+x1]+integ[y1*Wp+x1];
        var mean=sum/cnt; p=(y*W+x)*4; gy=0.3*D[p]+0.59*D[p+1]+0.11*D[p+2];
        var norm=mean>0?(gy/mean)*200:gy; if(norm>255)norm=255;
        out[y*W+x]=norm; if(norm<minv)minv=norm; if(norm>maxv)maxv=norm; } }
    var rng=maxv-minv; if(rng<1)rng=1;
    for (i=0;i<W*H;i++){ var g2=Math.round((out[i]-minv)*255/rng); if(g2<0)g2=0; if(g2>255)g2=255;
      p=i*4; D[p]=D[p+1]=D[p+2]=g2; } } /*@end*/
  /*@copied warp*/ function warp(){
    // Heckbert unit-square -> quad homography, inverse-sampled
    var c=corners, x0=c[0][0],y0=c[0][1],x1=c[1][0],y1=c[1][1],x2=c[2][0],y2=c[2][1],x3=c[3][0],y3=c[3][1];
    var W=Math.round((Math.hypot(x1-x0,y1-y0)+Math.hypot(x2-x3,y2-y3))/2);
    var H=Math.round((Math.hypot(x3-x0,y3-y0)+Math.hypot(x2-x1,y2-y1))/2);
    var s=Math.min(1,1600/Math.max(W,H)); W=Math.max(50,Math.round(W*s)); H=Math.max(50,Math.round(H*s));
    var dx1=x1-x2,dx2=x3-x2,dx3=x0-x1+x2-x3,dy1=y1-y2,dy2=y3-y2,dy3=y0-y1+y2-y3,a,b,cc,d,e,f,g,h;
    if (Math.abs(dx3)<1e-9 && Math.abs(dy3)<1e-9){ a=x1-x0;b=x3-x0;cc=x0;d=y1-y0;e=y3-y0;f=y0;g=0;h=0; }
    else { var den=dx1*dy2-dx2*dy1; g=(dx3*dy2-dx2*dy3)/den; h=(dx1*dy3-dx3*dy1)/den;
      a=x1-x0+g*x1; b=x3-x0+h*x3; cc=x0; d=y1-y0+g*y1; e=y3-y0+h*y3; f=y0; }
    var sd=ctx.getImageData(0,0,cv.width,cv.height).data, sw=cv.width, sh=cv.height;
    var out=document.createElement("canvas"); out.width=W; out.height=H;
    var oc=out.getContext("2d"), od=oc.createImageData(W,H), D=od.data, k=0;
    for (var r=0;r<H;r++){ var v=r/H;
      for (var q=0;q<W;q++){ var u=q/W, w=g*u+h*v+1;
        var X=Math.round((a*u+b*v+cc)/w), Y=Math.round((d*u+e*v+f)/w);
        if (X>=0 && Y>=0 && X<sw && Y<sh){ var si=(Y*sw+X)*4; D[k]=sd[si]; D[k+1]=sd[si+1]; D[k+2]=sd[si+2]; }
        else { D[k]=D[k+1]=D[k+2]=255; }
        D[k+3]=255; k+=4; } }
    if ($("bw").checked){ enhanceGray(D, W, H); }
    oc.putImageData(od,0,0); return out;
  } /*@end*/
  /*@copied cvLoad*/ function cvLoad(){
    if (!cvScanOn) return;
    try {
      var mem = navigator.deviceMemory;
      if (mem && mem < 2) { cvWhy = "memory"; return; }
      var con = navigator.connection || {};
      if (con.saveData) { cvWhy = "saveData"; return; }
    } catch (e) {}
    var s = document.createElement("script"); s.async = true; s.src = CFG.cvUrl;
    s.onload = function(){
      var tries = 0;
      (function wait(){
        var c = window.cv;
        if (c && c.Mat) { cvReadyNow(); return; }
        if (c && typeof c.then === "function") { c.then(function(){ cvReadyNow(); }, function(){ cvWhy = "init"; }); return; }
        if (++tries < 300) setTimeout(wait, 100); else cvWhy = "init";
      })();
    };
    s.onerror = function(){ cvWhy = "download"; };
    document.head.appendChild(s);
  } /*@end*/
  /*@copied cvReadyNow*/ function cvReadyNow(){
    if (cvReady) return;
    if (!(window.cv && window.cv.Mat)) { cvWhy = "init"; return; }
    CV = window.cv; cvReady = true; cvWhy = "";
    renderPages();
    if (stream) liveStart();
    var h = $("hint"); if (h && autoPage) h.textContent = "Har photo ek page hai — kaagaz ka outline khud banega; bill ke saare page kheencho, phir Save.";
  } /*@end*/
  /*@copied orderQuad*/ function orderQuad(pts){                     // TL, TR, BR, BL by sum / difference
    var s = pts.slice().sort(function(a, b){ return (a[0] + a[1]) - (b[0] + b[1]); });
    var tl = s[0], br = s[3];
    var d = pts.slice().sort(function(a, b){ return (a[0] - a[1]) - (b[0] - b[1]); });
    var bl = d[0], tr = d[3];
    return [tl, tr, br, bl];
  } /*@end*/
  /*@copied quadOK*/ function quadOK(q, w, h){
    var side = function(a, b){ return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    var top = side(q[0], q[1]), right = side(q[1], q[2]), bot = side(q[2], q[3]), left = side(q[3], q[0]);
    var mn = Math.min(w, h);
    if (Math.min(top, right, bot, left) < 0.12 * mn) return false;
    var ar = ((top + bot) / 2) / ((left + right) / 2);
    if (ar < 0.38 || ar > 2.7) return false;
    var area = Math.abs((q[0][0]*q[1][1] - q[1][0]*q[0][1]) + (q[1][0]*q[2][1] - q[2][0]*q[1][1]) +
                        (q[2][0]*q[3][1] - q[3][0]*q[2][1]) + (q[3][0]*q[0][1] - q[0][0]*q[3][1])) / 2;
    var frac = area / (w * h);
    if (frac < 0.10 || frac > 0.90) return false;
    // a box that hugs the frame is the frame, not a paper: three corners within 1.5% of the border = refused
    var hug = 0, m = 0.015 * mn;
    q.forEach(function(p){ if (p[0] < m || p[1] < m || p[0] > w - m || p[1] > h - m) hug++; });
    return hug < 3;
  } /*@end*/
  /*@copied brightInside*/ function brightInside(gray, q, w, h){
    /* paper is brighter than what lies just outside it: the mean inside the quad minus the mean of a ring round it */
    var mask = null, ring = null, k = null, inside = null, out = null;
    try {
      mask = CV.Mat.zeros(h, w, CV.CV_8U);
      var pts = CV.matFromArray(4, 1, CV.CV_32SC1 ? CV.CV_32SC2 : CV.CV_32SC2, [Math.round(q[0][0]), Math.round(q[0][1]), Math.round(q[1][0]), Math.round(q[1][1]),
                                                   Math.round(q[2][0]), Math.round(q[2][1]), Math.round(q[3][0]), Math.round(q[3][1])]);
      var pv = new CV.MatVector(); pv.push_back(pts);
      CV.fillPoly(mask, pv, new CV.Scalar(255));
      pv.delete(); pts.delete();
      var r = Math.max(6, Math.round(0.04 * Math.min(w, h)));
      k = CV.Mat.ones(r, r, CV.CV_8U); ring = new CV.Mat();
      CV.dilate(mask, ring, k);
      CV.subtract(ring, mask, ring);
      inside = CV.mean(gray, mask); out = CV.mean(gray, ring);
      return inside[0] - out[0];
    } catch (e) { return 0; }
    finally { [mask, ring, k].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
  } /*@end*/
  /*@copied quadFromContours*/ function quadFromContours(cs, w, h, eps, gray){
    /* every convex four-cornered contour that could be a paper; the brightest-inside one wins, size as the tie-break */
    var cands = [], i;
    for (i = 0; i < cs.size(); i++) {
      var c = cs.get(i), a = CV.contourArea(c);
      if (a < 0.10 * w * h || a > 0.90 * w * h) { continue; }
      var peri = CV.arcLength(c, true), ap = new CV.Mat();
      CV.approxPolyDP(c, ap, eps * peri, true);
      if (ap.rows === 4 && CV.isContourConvex(ap)) {
        var pts = []; for (var j = 0; j < 4; j++) pts.push([ap.data32S[j*2], ap.data32S[j*2+1]]);
        var q = orderQuad(pts);
        if (quadOK(q, w, h)) cands.push({q: q, a: a, b: gray ? brightInside(gray, q, w, h) : 0});
      }
      ap.delete();
    }
    if (!cands.length) return null;
    var lit = cands.filter(function(c){ return c.b >= 12; });        // clearly brighter inside: a paper on a desk
    var pool = lit.length ? lit : cands;
    pool.sort(function(x, y){ return (y.a - x.a); });
    return pool[0].q;
  } /*@end*/
  /*@copied cvFindQuad*/ function cvFindQuad(canvas, maxSide){
    /* The paper's four corners in the canvas's own coordinates, or null (never a guess). */
    if (!cvReady) return null;
    var sc = Math.min(1, (maxSide || CV_DETECT) / Math.max(canvas.width, canvas.height));
    var w = Math.max(32, Math.round(canvas.width * sc)), h = Math.max(32, Math.round(canvas.height * sc));
    var sm = document.createElement("canvas"); sm.width = w; sm.height = h;
    sm.getContext("2d").drawImage(canvas, 0, 0, w, h);
    var src = null, gray = null, blur = null, edges = null, k = null, cs = null, hier = null, th = null, found = null;
    try {
      src = CV.imread(sm); gray = new CV.Mat(); blur = new CV.Mat(); edges = new CV.Mat(); cs = new CV.MatVector(); hier = new CV.Mat();
      CV.cvtColor(src, gray, CV.COLOR_RGBA2GRAY);
      CV.GaussianBlur(gray, blur, new CV.Size(5, 5), 0);
      // 1. edges: the border of a sheet is the longest clean edge in the frame
      CV.Canny(blur, edges, 40, 120);
      k = CV.Mat.ones(3, 3, CV.CV_8U);
      CV.dilate(edges, edges, k);
      CV.findContours(edges, cs, hier, CV.RETR_LIST, CV.CHAIN_APPROX_SIMPLE);
      found = quadFromContours(cs, w, h, 0.03, blur);
      if (!found) {
        // 2. brightness: paper is the brightest large thing on a desk (Otsu), its hull a quad
        th = new CV.Mat(); CV.threshold(blur, th, 0, 255, CV.THRESH_BINARY + CV.THRESH_OTSU);
        CV.morphologyEx(th, th, CV.MORPH_CLOSE, k);
        cs.delete(); cs = new CV.MatVector();
        CV.findContours(th, cs, hier, CV.RETR_EXTERNAL, CV.CHAIN_APPROX_SIMPLE);
        var hulls = new CV.MatVector();
        for (var i = 0; i < cs.size(); i++) { var hu = new CV.Mat(); CV.convexHull(cs.get(i), hu, false, true); hulls.push_back(hu); hu.delete(); }
        found = quadFromContours(hulls, w, h, 0.04, blur) || quadFromContours(hulls, w, h, 0.08, blur);
        hulls.delete();
      }
      if (!found) found = quadFromPaper(src, w, h);                                 // S545: 3. the paper by its colour (F-890)
    } catch (e) { found = null; }
    finally { [src, gray, blur, edges, k, cs, hier, th].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
    if (!found) return null;
    return found.map(function(p){ return [p[0] / sc, p[1] / sc]; });
  } /*@end*/
  /*@copied quadFromPaper*/ function quadFromPaper(src, w, h){
    var rgb = null, hsv = null, mv = null, sM = null, vM = null, m = null, k1 = null, k2 = null, cs = null, hier = null, hull = null, ap = null, chS = null, chV = null, ct = null,
        mo = null, hm = null, hv = null, an = null;
    try {
      rgb = new CV.Mat(); hsv = new CV.Mat(); mv = new CV.MatVector();
      CV.cvtColor(src, rgb, CV.COLOR_RGBA2RGB); CV.cvtColor(rgb, hsv, CV.COLOR_RGB2HSV); CV.split(hsv, mv);
      chS = mv.get(1); chV = mv.get(2);                                                // fetched once, released below (the live outline runs every 0.3 s)
      sM = new CV.Mat(); vM = new CV.Mat(); m = new CV.Mat();
      CV.threshold(chS, sM, CV_PAPER_SAT, 255, CV.THRESH_BINARY_INV);          // little colour
      // the bright side of the colourless pixels; on a light table that side holds the table too, so split
      // it once more: paper is the brightest large thing in the frame
      var V = chV.data, S = sM.data, n = w * h, hist = new Array(256).fill(0), i, cnt = 0;
      for (i = 0; i < n; i++) if (S[i]) { hist[V[i]]++; cnt++; }
      var t = otsuRange(hist, 0, 255), above = 0;
      for (i = t + 1; i < 256; i++) above += hist[i];
      if (above > 0.75 * n) t = otsuRange(hist, t + 1, 255);
      CV.threshold(chV, vM, t, 255, CV.THRESH_BINARY);
      CV.bitwise_and(sM, vM, m);
      k1 = CV.Mat.ones(3, 3, CV.CV_8U);
      var r = Math.max(5, Math.round(0.025 * Math.min(w, h))); if (r % 2 === 0) r += 1;
      k2 = CV.Mat.ones(r, r, CV.CV_8U);
      CV.morphologyEx(m, m, CV.MORPH_OPEN, k1);
      mo = m.clone();                                                                   // before the close: the print still shows as holes
      CV.morphologyEx(m, m, CV.MORPH_CLOSE, k2);                                     // the print inside the paper closed
      cs = new CV.MatVector(); hier = new CV.Mat();
      CV.findContours(m, cs, hier, CV.RETR_EXTERNAL, CV.CHAIN_APPROX_SIMPLE);
      var order = [], i;
      for (i = 0; i < cs.size(); i++) { ct = cs.get(i); var a = CV.contourArea(ct); ct.delete(); ct = null;
        if (a >= 0.10 * w * h && a <= 0.985 * w * h) order.push([a, i]); }
      order.sort(function(x, y){ return y[0] - x[0]; });
      // a paper carries print: a bright, colourless region with no print on it (a wall, a cabinet, a white board) is never the paper
      for (var c = 0; c < order.length && c < 5; c++) {
        hull = new CV.Mat(); ct = cs.get(order[c][1]); CV.convexHull(ct, hull, false, true); ct.delete(); ct = null;
        hm = CV.Mat.zeros(h, w, CV.CV_8U); hv = new CV.MatVector(); hv.push_back(hull);
        CV.fillPoly(hm, hv, new CV.Scalar(255)); hv.delete(); hv = null;
        an = new CV.Mat(); CV.bitwise_and(mo, hm, an);
        var inHull = CV.countNonZero(hm), ink = inHull ? 1 - CV.countNonZero(an) / inHull : 0;
        an.delete(); an = null; hm.delete(); hm = null;
        var q = null;
        if (ink >= 0.005 && ink <= 0.5) {
          var ha = CV.contourArea(hull), peri = CV.arcLength(hull, true);
          for (var e = 0.02; e <= 0.121 && !q; e += 0.01) {
            ap = new CV.Mat(); CV.approxPolyDP(hull, ap, e * peri, true);
            if (ap.rows === 4 && CV.isContourConvex(ap) && CV.contourArea(ap) >= 0.97 * ha) {
              var pts = []; for (var j = 0; j < 4; j++) pts.push([ap.data32S[j*2], ap.data32S[j*2+1]]);
              q = orderQuad(pts);
            }
            ap.delete(); ap = null;
          }
          if (!q) {                                                                     // a box round the hull: never cuts the paper
            var bp = CV.RotatedRect.points(CV.minAreaRect(hull));
            q = orderQuad(bp.map(function(pp){ return [Math.max(0, Math.min(w, pp.x)), Math.max(0, Math.min(h, pp.y))]; }));
          }
          if (!(paperQuadOK(q, w, h) && edgesSharp(chV, q, w, h))) q = null;
        }
        hull.delete(); hull = null;
        if (q) return q;
      }
      return null;
    } catch (e) { return null; }
    finally { [rgb, hsv, mv, sM, vM, m, k1, k2, cs, hier, hull, ap, chS, chV, ct, mo, hm, hv, an].forEach(function(x){ try { if (x) x.delete(); } catch (e2) {} }); }
  } /*@end*/
  /*@copied edgesSharp*/ function edgesSharp(vm, q, w, h){
    /* a paper's edge is a sharp step in brightness; a shadow or uneven light fades over a long way.
       Every side that does not lie along the frame's border must show a clear step (median of 24 samples). */
    var V = vm.data, mg = 0.02 * Math.min(w, h), d = 4, checked = 0;
    var cx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, cy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
    var at = function(x, y){ x = Math.max(0, Math.min(w - 1, Math.round(x))); y = Math.max(0, Math.min(h - 1, Math.round(y))); return V[y * w + x]; };
    var onBorder = function(a, b){
      return (a[0] < mg && b[0] < mg) || (a[1] < mg && b[1] < mg) || (a[0] > w - mg && b[0] > w - mg) || (a[1] > h - mg && b[1] > h - mg);
    };
    for (var s = 0; s < 4; s++) {
      var a = q[s], b = q[(s + 1) % 4];
      if (onBorder(a, b)) continue;
      var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
      var mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      if ((cx - mx) * nx + (cy - my) * ny < 0) { nx = -nx; ny = -ny; }              // the normal points inside
      var steps = [];
      for (var k = 1; k <= 24; k++) {
        var f = 0.1 + 0.8 * k / 25, px = a[0] + dx * f, py = a[1] + dy * f;
        steps.push(at(px + nx * d, py + ny * d) - at(px - nx * d, py - ny * d));
      }
      steps.sort(function(x, y){ return x - y; });
      if (steps[12] < 12) return false;
      checked++;
    }
    return checked > 0;
  } /*@end*/
  /*@copied otsuRange*/ function otsuRange(hist, lo, hi){
    /* Otsu's threshold over hist[lo..hi]; returns lo when that range is empty */
    var tot = 0, sum = 0, i;
    for (i = lo; i <= hi; i++) { tot += hist[i]; sum += i * hist[i]; }
    if (!tot) return lo;
    var wB = 0, sB = 0, best = -1, bt = lo;
    for (i = lo; i <= hi; i++) {
      wB += hist[i]; if (!wB) continue;
      var wF = tot - wB; if (!wF) break;
      sB += i * hist[i];
      var mB = sB / wB, mF = (sum - sB) / wF, v = wB * wF * (mB - mF) * (mB - mF);
      if (v > best) { best = v; bt = i; }
    }
    return bt;
  } /*@end*/
  /*@copied paperQuadOK*/ function paperQuadOK(q, w, h){
    /* quadOK's size and shape, but a paper may touch the frame's edges; refused only when it IS the frame
       (three or more corners on the frame's own corners) */
    var side = function(a, b){ return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    var top = side(q[0], q[1]), right = side(q[1], q[2]), bot = side(q[2], q[3]), left = side(q[3], q[0]);
    var mn = Math.min(w, h);
    if (Math.min(top, right, bot, left) < 0.12 * mn) return false;
    var ar = ((top + bot) / 2) / ((left + right) / 2);
    if (ar < 0.38 || ar > 2.7) return false;
    var area = Math.abs((q[0][0]*q[1][1] - q[1][0]*q[0][1]) + (q[1][0]*q[2][1] - q[2][0]*q[1][1]) +
                        (q[2][0]*q[3][1] - q[3][0]*q[2][1]) + (q[3][0]*q[0][1] - q[0][0]*q[3][1])) / 2;
    var frac = area / (w * h);
    if (frac < 0.10 || frac > 0.985) return false;
    var onCorner = 0, mg = 0.03 * mn, fc = [[0, 0], [w, 0], [w, h], [0, h]];
    q.forEach(function(p, i){ if (Math.abs(p[0] - fc[i][0]) < mg && Math.abs(p[1] - fc[i][1]) < mg) onCorner++; });
    return onCorner < 3;
  } /*@end*/
  /*@copied cvUpright*/ function cvUpright(page){
    /* A wide bill shot with the phone upright comes out sideways. Lines of print make the row profile
       ripple; when the column profile ripples clearly more, the print runs up the page: turn it a quarter. */
    var g = null, sm = null, b = null, rp = null, cp = null, out = null, srcM = null;
    try {
      var s = Math.min(1, 600 / Math.max(page.width, page.height));
      var c = document.createElement("canvas"); c.width = Math.max(32, Math.round(page.width * s)); c.height = Math.max(32, Math.round(page.height * s));
      c.getContext("2d").drawImage(page, 0, 0, c.width, c.height);
      sm = CV.imread(c); g = new CV.Mat(); b = new CV.Mat();
      CV.cvtColor(sm, g, CV.COLOR_RGBA2GRAY);
      CV.threshold(g, b, 0, 1, CV.THRESH_BINARY_INV + CV.THRESH_OTSU);                 // ink = 1
      var W = b.cols, H = b.rows, ink = CV.countNonZero(b) / (W * H);
      if (ink < 0.01 || ink > 0.35) return page;
      rp = new CV.Mat(); cp = new CV.Mat();
      CV.reduce(b, rp, 1, CV.REDUCE_SUM, CV.CV_32F);                                   // one value per row
      CV.reduce(b, cp, 0, CV.REDUCE_SUM, CV.CV_32F);                                   // one value per column
      var ripple = function(arr, n, x0, x1){                                           // mean |step| of the profile, inner 80 %
        var t = 0, cnt = 0, mean = 0, i;
        for (i = x0; i < x1; i++) mean += arr[i]; mean = mean / Math.max(1, x1 - x0);
        if (mean <= 0) return 0;
        for (i = x0 + 1; i < x1; i++) { t += Math.abs(arr[i] - arr[i - 1]); cnt++; }
        return (t / Math.max(1, cnt)) / mean;
      };
      var r0 = Math.round(H * 0.1), r1 = Math.round(H * 0.9), c0 = Math.round(W * 0.1), c1 = Math.round(W * 0.9);
      var rr = ripple(rp.data32F, H, r0, r1), cr = ripple(cp.data32F, W, c0, c1);
      if (!(cr > 1.6 * rr && cr > 0.15)) return page;                                   // print already runs across: leave it
      // which way: the bill's heading is the heavier end; the left strip becomes the top when turned clockwise
      var lft = 0, rgt = 0, q4 = Math.max(1, Math.round(W / 4));
      for (var i = 0; i < W; i++) { if (i < q4) lft += cp.data32F[i]; else if (i >= W - q4) rgt += cp.data32F[i]; }
      srcM = CV.imread(page); out = new CV.Mat();
      CV.rotate(srcM, out, lft >= rgt ? CV.ROTATE_90_CLOCKWISE : CV.ROTATE_90_COUNTERCLOCKWISE);
      var o = document.createElement("canvas"); o.width = out.cols; o.height = out.rows;
      CV.imshow(o, out);
      return o;
    } catch (e) { return page; }
    finally { [g, sm, b, rp, cp, out, srcM].forEach(function(x){ try { if (x) x.delete(); } catch (e2) {} }); }
  } /*@end*/
  /*@copied cvWarp*/ function cvWarp(canvas, q, bw){
    /* canvas: the photo at full size; q: four corners in its coordinates. Returns a canvas up to CV_MAX_OUT. */
    var side = function(a, b){ return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    var W = Math.round((side(q[0], q[1]) + side(q[3], q[2])) / 2), H = Math.round((side(q[0], q[3]) + side(q[1], q[2])) / 2);
    var s = Math.min(1, CV_MAX_OUT / Math.max(W, H)); W = Math.max(50, Math.round(W * s)); H = Math.max(50, Math.round(H * s));
    var out = document.createElement("canvas"); out.width = W; out.height = H;
    var src = null, dst = null, M = null, a = null, b = null, g = null, mean = null, f = null, m2 = null;
    try {
      src = CV.imread(canvas); dst = new CV.Mat();
      a = CV.matFromArray(4, 1, CV.CV_32FC2, [q[0][0], q[0][1], q[1][0], q[1][1], q[2][0], q[2][1], q[3][0], q[3][1]]);
      b = CV.matFromArray(4, 1, CV.CV_32FC2, [0, 0, W, 0, W, H, 0, H]);
      M = CV.getPerspectiveTransform(a, b);
      CV.warpPerspective(src, dst, M, new CV.Size(W, H), CV.INTER_LINEAR, CV.BORDER_CONSTANT, new CV.Scalar(255, 255, 255, 255));
      if (bw) {
        // the same arithmetic as enhanceGray above: gray / local mean * 200, capped at 255, then a min-max stretch
        g = new CV.Mat(); CV.cvtColor(dst, g, CV.COLOR_RGBA2GRAY);
        var ks = Math.max(15, Math.floor(Math.min(W, H) / 8)); if (ks % 2 === 0) ks += 1;
        mean = new CV.Mat(); CV.blur(g, mean, new CV.Size(ks, ks));
        f = new CV.Mat(); m2 = new CV.Mat();
        g.convertTo(f, CV.CV_32F); mean.convertTo(m2, CV.CV_32F, 1, 1);          // +1: never divide by zero
        CV.divide(f, m2, f, 200);
        CV.threshold(f, f, 255, 255, CV.THRESH_TRUNC);
        CV.normalize(f, f, 0, 255, CV.NORM_MINMAX);
        f.convertTo(g, CV.CV_8U);
        CV.imshow(out, g);
      } else {
        CV.imshow(out, dst);
      }
    } finally { [src, dst, M, a, b, g, mean, f, m2].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
    return out;
  } /*@end*/
  /*@copied fullCanvas*/ function fullCanvas(img){
    var s = Math.min(1, CV_MAX_IN / Math.max(img.width, img.height));
    var c = document.createElement("canvas"); c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    return c;
  } /*@end*/
  /*@copied sharpS618*/ function sharpS618(page){
    var sm = null, g = null, g6 = null, lap = null, mean = null, sd = null;
    try {
      var s = Math.min(1, 600 / Math.max(page.width, page.height));
      sm = CV.imread(page); g = new CV.Mat(); g6 = new CV.Mat(); lap = new CV.Mat(); mean = new CV.Mat(); sd = new CV.Mat();
      CV.cvtColor(sm, g, CV.COLOR_RGBA2GRAY);
      // shrunk by the library's own area average (the same on every phone; a canvas shrink aliases and reads print as sharpness)
      CV.resize(g, g6, new CV.Size(Math.max(8, Math.round(page.width * s)), Math.max(8, Math.round(page.height * s))), 0, 0, CV.INTER_AREA);
      CV.Laplacian(g6, lap, CV.CV_64F, 1, 1, 0, CV.BORDER_DEFAULT);                    // ksize 1 = the 3x3 kernel [0 1 0; 1 -4 1; 0 1 0]
      CV.meanStdDev(lap, mean, sd);
      return sd.data64F[0] * sd.data64F[0];
    } catch (e) { return -1; }
    finally { [sm, g, g6, lap, mean, sd].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
  } /*@end*/
  /*@copied blurBoxS618*/ function blurBoxS618(on){
    var b = $("blurbox");
    if (!b && on) { b = document.createElement("div"); b.id = "blurbox"; b.setAttribute("role", "alert");
      b.style.cssText = "margin:8px 0;padding:10px 12px;border:2px solid #b23b3b;border-radius:8px;background:#fdecea;color:#8c1d18;font-weight:700;font-size:17px";
      var pg = $("pages"); pg.parentNode.insertBefore(b, pg); }
    if (!b) return;
    if (!on) { b.style.display = "none"; return; }
    b.innerHTML = 'Photo saaf nahi — phir se lijiye<button type=button class=btn id=blurretake style="display:block;width:100%;margin-top:8px;background:#b23b3b;color:#fff">📷 Retake</button>';
    b.style.display = "block";
    $("blurretake").onclick = function(){ blurBoxS618(false); if (!stream) openCam(); };
    try { b.scrollIntoView({behavior: "smooth", block: "nearest"}); } catch (e) {}
  } /*@end*/
  /*@copied blurRefuseS618*/ function blurRefuseS618(page){
    /* true = the photo is refused (not added); false = it is added (sharp, not measurable, or the third in a row) */
    var min = parseFloat(CFG.blurMin) || 0;
    if (!(min > 0) || !page) return false;
    var v = sharpS618(page);
    if (v < 0 || v >= min) { blurS618 = {slot: null, n: 0}; blurBoxS618(false); return false; }
    var slot = (retakeIdx >= 0 && retakeIdx < pages.length) ? ("r" + retakeIdx) : ("n" + pages.length);
    blurS618 = (blurS618.slot === slot) ? {slot: slot, n: blurS618.n + 1} : {slot: slot, n: 1};
    if (blurS618.n > 2) { blurS618 = {slot: null, n: 0}; blurForceS618 = true; blurBoxS618(false); return false; }   // never a dead end
    blurBoxS618(true);
    if (importQueue.length) setTimeout(loadNextImport, 60); else $("cam").value = "";   // a gallery import goes on with its next photo
    return true;
  } /*@end*/
  /*@copied autoAdd*/ function autoAdd(src){
    var img = new Image();
    img.onload = function(){
      var s = Math.min(1, 1400 / Math.max(img.width, img.height));
      cv.width = ov.width = Math.round(img.width * s);
      cv.height = ov.height = Math.round(img.height * s);
      ctx.drawImage(img, 0, 0, cv.width, cv.height); srcImg = img;
      var found = autoDetect(cv);
      corners = found || [[0,0],[cv.width,0],[cv.width,cv.height],[0,cv.height]];   // not found: the whole photo, never a guess
      var du = warp().toDataURL("image/jpeg", 0.85);
      var n;
      if (retakeIdx >= 0 && retakeIdx < pages.length) { pages[retakeIdx] = du; n = retakeIdx + 1; retakeIdx = -1; }
      else { pages.push(du); n = pages.length; }
      renderPages(); updateSaveBar();
      say("Page " + n + " ✓" + (found ? "" : " (poori photo)"));
      if (importQueue.length) setTimeout(loadNextImport, 60); else $("cam").value = "";
    };
    img.onerror = function(){ say("Could not read that image."); if (importQueue.length) setTimeout(loadNextImport, 60); };
    img.src = src;
  } /*@end*/
  /*@copied loadNextImport*/ function loadNextImport(){
    if (!importQueue.length) return;
    (autoPage ? (cvScanOn ? autoAddCV : autoAdd) : loadImage)(URL.createObjectURL(importQueue.shift()));        // S441; S523
  } /*@end*/
  /* ======================= copied from scanner_widget.js: the PDF, the upload queue, the stamps ======================= */
  /*@copied pagesToBlob*/ function pagesToBlob(pageList, cb){
    if (window.jspdf){
      var pdf = new window.jspdf.jsPDF({unit:"mm", format:"a4"});
      pageList.forEach(function(du, i){
        if (i>0) pdf.addPage();
        var im = new Image(); im.src = du;
        var pw = 210-16, ph = 297-16, ratio = (im.height/im.width) || 1.4;
        var w = pw, h = pw*ratio; if (h>ph){ h=ph; w=ph/ratio; }
        pdf.addImage(du, "JPEG", 8, 8, w, h);
      });
      cb(pdf.output("blob"), "pdf", "");
    } else {
      // CDN unreachable: fall back to first page as JPEG
      var bin = atob(pageList[0].split(",")[1]), arr = new Uint8Array(bin.length);
      for (var i=0;i<bin.length;i++) arr[i] = bin.charCodeAt(i);
      cb(new Blob([arr], {type:"image/jpeg"}), "jpg", "PDF library unreachable — saved page 1 as JPEG. ");
    }
  } /*@end*/
  /*@copied enqueue*/ function enqueue(list){
    var kS559 = list.length + ":" + list.join("|"), tS559 = Date.now();                                // S559: the same pages twice within 10 s: once
    if (lastQS559 && lastQS559.k === kS559 && tS559 - lastQS559.t < 10000) return;
    lastQS559 = {k: kS559, t: tS559};
    var it = {n: ++upSeq, thumb: list[0], pages: list.length, tok: token(), status: "wait", tries: 0, at: hhmm(),
              fields: Object.assign({}, CFG.uploadFields)};                                   // S531: the fields as they stood at Save
    if (blurKeptS618 >= 0 && blurKeptS618 < list.length) it.fields.blur_kept = "1";      // S618: a page kept after two blur refusals
    blurKeptS618 = -1; blurS618 = {slot: null, n: 0}; blurBoxS618(false);
    upq.unshift(it); renderStamps();
    pagesToBlob(list, function(blob, ext){ it.blob = blob; it.fname = cleanName(defaultName() + "_" + it.n, ext); pump(); });
  } /*@end*/
  /*@copied enqueueFile*/ function enqueueFile(f){
    var it = {n: ++upSeq, thumb: (/^image\//.test(f.type) ? URL.createObjectURL(f) : ""), pages: 0, tok: token(), status: "wait", tries: 0, at: hhmm(),
              blob: f, fname: f.name || ("bill_" + today() + ".pdf"), fields: Object.assign({}, CFG.uploadFields)};   // S531
    upq.unshift(it); renderStamps(); pump();
  } /*@end*/
  /*@copied DELAYS*/ var DELAYS = [0, 1500, 3000, 5000, 8000, 12000, 20000]; /*@end*/
  /*@copied sendOnce*/ function sendOnce(it){
    var fd = new FormData(), uf = it.fields || CFG.uploadFields;                            // S531: a retry sends what Save saw
    Object.keys(uf).forEach(function(k){ fd.append(k, uf[k]); });
    fd.append("client_token", it.tok);
    fd.append(CFG.fileField, it.blob, it.fname);
    var ctl = window.AbortController ? new AbortController() : null, tm = ctl ? setTimeout(function(){ ctl.abort(); }, 60000) : null;
    return fetch(CFG.uploadUrl, {method: "POST", body: fd, signal: ctl ? ctl.signal : undefined, headers: {"Accept": "application/json"}})
      .then(function(r){ if (tm) clearTimeout(tm);
        if (r.ok) return r.json().catch(function(){ return {ok: true}; });
        var e = new Error("HTTP " + r.status); e.final = (r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429); throw e; },
        function(err){ if (tm) clearTimeout(tm); throw err; });
  } /*@end*/
  /*@copied attempt*/ function attempt(it){
    var tries = retryUp ? DELAYS.length : 1;
    return new Promise(function(res, rej){
      (function go(k){
        setTimeout(function(){
          it.tries = k + 1; renderStamps();
          sendOnce(it).then(res, function(e){ if (e && e.final || k + 1 >= tries) rej(e); else go(k + 1); });
        }, retryUp ? DELAYS[k] : 0);
      })(0);
    });
  } /*@end*/
  /*@copied pump*/ function pump(){
    if (upBusy) return;
    var it = null;
    for (var i = upq.length - 1; i >= 0; i--) { if (upq[i].status === "wait" && upq[i].blob) { it = upq[i]; break; } }
    if (!it) return;
    upBusy = true; it.status = "up"; renderStamps();
    attempt(it).then(function(j){
      it.status = "ok"; it.stamp = j.stamp || ""; it.id = j.id; it.dup = j.first_stamp || ""; it.by = j.by || "";
      upBusy = false; renderStamps(); pump(); watch(it);
    }, function(e){
      it.status = "fail"; it.err = (e && e.message) || "error"; upBusy = false; renderStamps(); pump();
    });
  } /*@end*/
  /*@copied watch*/ function watch(it){                       // the OCR's duplicate verdict, as the stamp slip always asked; never a question
    if (!CFG.slipJsonUrl || !it.id || it.dup) return;
    var n = 0, t = setInterval(function(){
      n++; if (n > 12) { clearInterval(t); return; }
      fetch(CFG.slipJsonUrl.replace("{id}", it.id), {cache: "no-store"}).then(function(r){ return r.json(); }).then(function(j){
        if (j && j.first_stamp) { it.dup = j.first_stamp; clearInterval(t); renderStamps(); }
        else if (j && j.ocr_status && j.ocr_status !== "reading") { clearInterval(t); }
      }).catch(function(){});
    }, 3000);
  } /*@end*/
  /*@copied retryItem*/ function retryItem(n){ upq.forEach(function(it){ if (it.n === n && it.status === "fail") { it.status = "wait"; it.tries = 0; } }); renderStamps(); pump(); } /*@end*/
  /* ======================= copied from scanner_widget.js: the corner handles ======================= */
  /*@copied kScale*/ function kScale(){ var r = ov.getBoundingClientRect(); return r.width ? ov.width / r.width : 1; } /*@end*/
  /*@copied mid*/ function mid(i){ var a = corners[i], b = corners[(i+1)%4]; return [(a[0]+b[0])/2, (a[1]+b[1])/2]; } /*@end*/
  /*@copied clampPt*/ function clampPt(p){ return [Math.max(0,Math.min(ov.width,p[0])), Math.max(0,Math.min(ov.height,p[1]))]; } /*@end*/
  /*@copied drawOverlay*/ function drawOverlay(){
    var k = kScale();
    octx.clearRect(0,0,ov.width,ov.height);
    octx.save();
    octx.beginPath(); octx.rect(0,0,ov.width,ov.height);
    octx.moveTo(corners[0][0],corners[0][1]);
    for (var i=3;i>=0;i--){ octx.lineTo(corners[i][0],corners[i][1]); }
    octx.closePath(); octx.fillStyle = "rgba(0,0,0,.35)"; octx.fill("evenodd"); octx.restore();
    octx.strokeStyle = "#1f9dff"; octx.lineWidth = Math.max(2,3*k); octx.beginPath();
    octx.moveTo(corners[0][0],corners[0][1]);
    for (var j=1;j<5;j++){ var p = corners[j%4]; octx.lineTo(p[0],p[1]); }
    octx.stroke();
    for (var e=0;e<4;e++){ var m = mid(e), h = 11*k;
      octx.fillStyle = (drag && drag.type==="e" && drag.i===e) ? "#ff9500" : "rgba(31,157,255,.9)";
      octx.fillRect(m[0]-h,m[1]-h,h*2,h*2);
      octx.strokeStyle = "#fff"; octx.lineWidth = Math.max(1,2*k); octx.strokeRect(m[0]-h,m[1]-h,h*2,h*2); }
    corners.forEach(function(p,i){
      octx.fillStyle = (drag && drag.type==="c" && drag.i===i) ? "#ff9500" : "rgba(31,157,255,.9)";
      octx.beginPath(); octx.arc(p[0],p[1],15*k,0,7); octx.fill();
      octx.strokeStyle = "#fff"; octx.lineWidth = Math.max(1,2*k); octx.stroke(); });
  } /*@end*/
  /*@copied evPos*/ function evPos(e){ var r = ov.getBoundingClientRect(), t = (e.touches && e.touches[0]) ? e.touches[0] : e;
    return [(t.clientX-r.left)*ov.width/r.width, (t.clientY-r.top)*ov.height/r.height]; } /*@end*/
  /*@copied d2*/ function d2(a,b){ return (a[0]-b[0])*(a[0]-b[0]) + (a[1]-b[1])*(a[1]-b[1]); } /*@end*/
  /*@copied segD2*/ function segD2(p,a,b){ var vx=b[0]-a[0], vy=b[1]-a[1], L=vx*vx+vy*vy;
    if (!L) return d2(p,a);
    var t = Math.max(0,Math.min(1,((p[0]-a[0])*vx + (p[1]-a[1])*vy)/L));
    return d2(p,[a[0]+t*vx, a[1]+t*vy]); } /*@end*/
  /*@copied hitTest*/ function hitTest(p){ var k=kScale(), rc=Math.pow(26*k,2), re=Math.pow(22*k,2), rl=Math.pow(16*k,2), i;
    for (i=0;i<4;i++){ if (d2(p,corners[i])<rc) return {type:"c",i:i}; }
    for (i=0;i<4;i++){ if (d2(p,mid(i))<re) return {type:"e",i:i}; }
    for (i=0;i<4;i++){ if (segD2(p,corners[i],corners[(i+1)%4])<rl) return {type:"e",i:i}; }
    return null; } /*@end*/
  /*@copied moveEdge*/ function moveEdge(i,dx,dy){ var a=corners[i], b=corners[(i+1)%4];
    var ex=b[0]-a[0], ey=b[1]-a[1], L=Math.hypot(ex,ey)||1, nx=-ey/L, ny=ex/L, d=dx*nx+dy*ny;
    corners[i]=clampPt([a[0]+nx*d,a[1]+ny*d]); corners[(i+1)%4]=clampPt([b[0]+nx*d,b[1]+ny*d]); } /*@end*/
  /*@copied showLoupe*/ function showLoupe(p){ var L=$("loupe"), lc=L.getContext("2d"), z=3.2, s=L.width/z;
    lc.clearRect(0,0,L.width,L.height);
    lc.drawImage(cv, p[0]-s/2, p[1]-s/2, s, s, 0, 0, L.width, L.height);
    lc.strokeStyle="#1f9dff"; lc.lineWidth=1.5; lc.beginPath();
    lc.moveTo(L.width/2-12,L.height/2); lc.lineTo(L.width/2+12,L.height/2);
    lc.moveTo(L.width/2,L.height/2-12); lc.lineTo(L.width/2,L.height/2+12); lc.stroke();
    var rightHalf = p[0] > ov.width/2;
    L.style.right = rightHalf ? "auto" : "8px"; L.style.left = rightHalf ? "8px" : "auto";
    L.style.display = "block"; } /*@end*/
  /*@copied hideLoupe*/ function hideLoupe(){ $("loupe").style.display = "none"; } /*@end*/
  /*@copied resetCorners*/ function resetCorners(){
    // S219: with a size prior, an unconfident detection falls back to the
    // EXPECTED PAGE rather than a fixed 8% inset. The inset is the wrong shape
    // for a half-A4 bill, so it always needed four drags; the guide needs at
    // most a nudge.
    var g = guideRect(ov.width, ov.height);
    if (g) {
      corners = [[g[0], g[1]], [g[0] + g[2], g[1]],
                 [g[0] + g[2], g[1] + g[3]], [g[0], g[1] + g[3]]];
      drawOverlay(); return;
    }
    var mx=ov.width*0.08, my=ov.height*0.08;
    corners=[[mx,my],[ov.width-mx,my],[ov.width-mx,ov.height-my],[mx,ov.height-my]]; drawOverlay(); } /*@end*/
  /*@copied down*/ function down(e){ var p=evPos(e); drag=hitTest(p);
    if (drag){ last=p; e.preventDefault(); drawOverlay(); showLoupe(p); } } /*@end*/
  /*@copied move*/ function move(e){ if (!drag) return; e.preventDefault(); var p=evPos(e);
    if (drag.type==="c"){ corners[drag.i]=clampPt(p); } else { moveEdge(drag.i, p[0]-last[0], p[1]-last[1]); }
    last=p; drawOverlay(); showLoupe(p); } /*@end*/
  /*@copied up*/ function up(){ if (drag){ drag=null; hideLoupe(); drawOverlay(); } } /*@end*/
  /*@copied stageCloseS559*/ function stageCloseS559(){ $("stage").style.display = "none"; $("addpage").textContent = "\u2714 Add this page"; adjustIdx = -1; adjustImg = null; adjGenS559++; } /*@end*/
  /*@copied adjustOpen*/ function adjustOpen(i){
    if (!cvReady || !pageSrc[i]) return;
    var img = new Image();
    var genS559 = ++adjGenS559;                                                                          // S559_FIX1 C1
    img.onload = function(){
      if (genS559 !== adjGenS559 || !pageSrc[i]) return;                                                  // S559_FIX1 C1: Saved meanwhile
      adjustIdx = i; adjustImg = img; retakeIdx = -1;
      var s = Math.min(1, 1400 / Math.max(img.width, img.height)); adjustScale = s;
      cv.width = ov.width = Math.round(img.width * s); cv.height = ov.height = Math.round(img.height * s);
      ctx.drawImage(img, 0, 0, cv.width, cv.height); srcImg = img;
      var q = pageCorners[i];
      if (q) corners = q.map(function(p){ return clampPt([p[0] * s, p[1] * s]); });
      else { var mx = cv.width * 0.08, my = cv.height * 0.08; corners = [[mx, my], [cv.width - mx, my], [cv.width - mx, cv.height - my], [mx, cv.height - my]]; }
      $("addpage").textContent = "✔ Theek hai — page " + (i + 1);
      $("stage").style.display = "block"; drawOverlay(); renderPages();
      $("stage").scrollIntoView({behavior: "smooth", block: "nearest"});
      say("Page " + (i + 1) + ": kone kheench kar kaagaz par lagao, phir Theek hai.");
    };
    img.onerror = function(){ say("Could not open that page again."); };
    img.src = pageSrc[i];
  } /*@end*/
  /*@copied adjustDone*/ function adjustDone(){
    var i = adjustIdx; if (i < 0 || !adjustImg) { adjustIdx = -1; return; }
    if (i >= pages.length) { stageCloseS559(); return; }                                                  // S559_FIX1 C2
    var full = fullCanvas(adjustImg), k = 1 / adjustScale;
    var fs = Math.min(1, CV_MAX_IN / Math.max(adjustImg.width, adjustImg.height));   // fullCanvas may have shrunk it
    var q = corners.map(function(p){ return [Math.max(0, Math.min(full.width, p[0] * k * fs)), Math.max(0, Math.min(full.height, p[1] * k * fs))]; });
    try { pages[i] = cvUpright(cvWarp(full, q, $("bw").checked)).toDataURL("image/jpeg", 0.88); pageCorners[i] = q; }   // S545
    catch (e) { say("Could not cut that page (" + (e && e.message ? e.message : "error") + ")."); }
    adjustIdx = -1; adjustImg = null; $("addpage").textContent = "✔ Add this page";
    $("stage").style.display = "none"; renderPages(); updateSaveBar();
    say("Page " + (i + 1) + " theek ✓");
  } /*@end*/
  /*@copied camSupported*/ function camSupported(){ return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia); } /*@end*/
  /* ======================= end of the copied functions; everything below is this screen's own ======================= */

  /* ---- S1738 (30-Dec-2026, his look 10:07): a stapled bill, page 1 turned back over the staple -- a triangle of it stays over the corner,
     so the sheet under the camera has no fourth corner to find. The four long sides are still there: each side is taken as a line, and the
     corner is where two of them meet. Used only when the widget's finder finds nothing, or an outline whose sides do not lie on the paper's
     edges; a plain sheet goes the old way, untouched. */
  function findPage(canvas, maxSide){
    var q = cvFindQuad(canvas, maxSide); if (!cvReady) return q;
    var sc = Math.min(1, (maxSide || CV_DETECT) / Math.max(canvas.width, canvas.height)), w = Math.max(32, Math.round(canvas.width * sc)), h = Math.max(32, Math.round(canvas.height * sc));
    var c = document.createElement("canvas"); c.width = w; c.height = h; c.getContext("2d").drawImage(canvas, 0, 0, w, h);
    var src = null, g = null, best = null;
    try {
      src = CV.imread(c); g = new CV.Mat(); CV.cvtColor(src, g, CV.COLOR_RGBA2GRAY); CV.GaussianBlur(g, g, new CV.Size(3, 3), 0);
      var q0 = q && q.map(function(p){ return [p[0] * sc, p[1] * sc]; }), have = q0 ? onEdge(g.data, q0, w, h) : null;
      if (have && have.all >= 0.9 && have.min >= 0.7) return q;
      best = pageByLines(src, g, w, h);
      if (!best || (have && have.min >= 0.4 && best.on.all < have.all + 0.04 && !(best.on.all >= have.all && best.on.min >= have.min + 0.1))) return q;                 // an outline with a side on no edge at all is not kept
    } catch (e) { return q; }
    finally { [src, g].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
    return best.q.map(function(p){ return [p[0] / sc, p[1] / sc]; });
  }
  function onEdge(V, q, w, h){                    // how much of each side lies on a real edge: lighter just inside than just outside
    var d = Math.max(3, Math.round(0.011 * Math.max(w, h))), sum = 0, min = 1, sides = [], cx = 0, cy = 0;
    q.forEach(function(p){ cx += p[0] / 4; cy += p[1] / 4; });
    var at = function(x, y){ x = Math.max(0, Math.min(w - 1, Math.round(x))); y = Math.max(0, Math.min(h - 1, Math.round(y))); return V[y * w + x]; };
    for (var s = 0; s < 4; s++) {
      var a = q[s], b = q[(s + 1) % 4], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L, n = 0, N = 40;
      if ((cx - a[0]) * nx + (cy - a[1]) * ny < 0) { nx = -nx; ny = -ny; }
      for (var k = 0; k < N; k++) { var f = 0.02 + 0.96 * (k + 0.5) / N, x = a[0] + dx * f, y = a[1] + dy * f;
        if (at(x + nx * d, y + ny * d) - at(x - nx * d, y - ny * d) >= 14) n++; }
      sides.push(n / N); sum += n / N * L; min = Math.min(min, n / N);
    }
    var per = 0; for (s = 0; s < 4; s++) per += quadLen(q[s], q[(s + 1) % 4]);
    return {all: sum / per, min: min, sides: sides};
  }
  function pageByLines(src, g, w, h){
    var rgb = null, hsv = null, mv = null, S = null, V = null, m = null, sm = null, k = null, cs = null, hi = null, lines = [], best = null, i, j;
    try {
      rgb = new CV.Mat(); hsv = new CV.Mat(); mv = new CV.MatVector(); CV.cvtColor(src, rgb, CV.COLOR_RGBA2RGB); CV.cvtColor(rgb, hsv, CV.COLOR_RGB2HSV); CV.split(hsv, mv); S = mv.get(1); V = mv.get(2);
      m = new CV.Mat(); sm = new CV.Mat(); CV.threshold(V, m, 0, 255, CV.THRESH_BINARY + CV.THRESH_OTSU); CV.threshold(S, sm, CV_PAPER_SAT, 255, CV.THRESH_BINARY_INV); CV.bitwise_and(m, sm, m);
      var r = Math.max(5, Math.round(0.02 * Math.min(w, h))); k = CV.Mat.ones(r, r, CV.CV_8U); CV.morphologyEx(m, m, CV.MORPH_CLOSE, k);
      cs = new CV.MatVector(); hi = new CV.Mat(); CV.findContours(m, cs, hi, CV.RETR_EXTERNAL, CV.CHAIN_APPROX_NONE);
      for (i = 0; i < cs.size(); i++) { var c = cs.get(i), ap = new CV.Mat(); if (CV.contourArea(c) >= 0.08 * w * h) {
          CV.approxPolyDP(c, ap, 0.010 * Math.max(w, h), true); for (j = 0; j < ap.rows; j++) { var n = (j + 1) % ap.rows, a = [ap.data32S[2*j], ap.data32S[2*j+1]], b = [ap.data32S[2*n], ap.data32S[2*n+1]], L = quadLen(a, b);
            var brd = function(p){ return p[0] <= 1 || p[1] <= 1 || p[0] >= w - 2 || p[1] >= h - 2; };
            if (L >= 0.11 * Math.max(w, h) && !(brd(a) && brd(b))) lines.push(lineFit(c, a, b, L)); } }
        ap.delete(); c.delete(); }
      lines.sort(function(x, y){ return y.L - x.L; }); lines = lines.slice(0, 9);
      var ang = function(x, y){ var d = Math.abs(x.t - y.t) % Math.PI; return Math.min(d, Math.PI - d) * 180 / Math.PI; }, N = lines.length, D = g.data;
      for (var p = 0; p < N; p++) for (var q = p + 1; q < N; q++) { if (ang(lines[p], lines[q]) > 16) continue;
        for (var u = 0; u < N; u++) for (var v = u + 1; v < N; v++) { if (u === p || u === q || v === p || v === q || ang(lines[u], lines[v]) > 16 || ang(lines[p], lines[u]) < 68) continue;
          var pts = [meet(lines[p], lines[u]), meet(lines[p], lines[v]), meet(lines[q], lines[v]), meet(lines[q], lines[u])];
          if (pts.some(function(z){ return !z || z[0] < -0.02 * w || z[1] < -0.02 * h || z[0] > 1.02 * w || z[1] > 1.02 * h; })) continue;
          var Q = orderQuad(pts); if (!paperQuadOK(Q, w, h)) continue;
          var on = onEdge(D, Q, w, h), full = on.sides.filter(function(z){ return z >= 0.85; }).length;
          if (on.min < 0.4 || full < 2 || on.all < 0.72) continue;                                     // two whole sides at least, and no side half made up
          if (!best || on.all > best.on.all + 0.01) best = {q: Q, on: on}; } }
      return best;
    } finally { [rgb, hsv, mv, S, V, m, sm, k, cs, hi].forEach(function(x){ try { if (x) x.delete(); } catch (e) {} }); }
  }
  function lineFit(c, a, b, L){                   // the contour's own points between a and b, away from the ends: a straight line through them
    var D = c.data32S, n = c.rows, ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L, sx = 0, sy = 0, m = 0, P = [], i;
    for (i = 0; i < n; i++) { var x = D[2*i] - a[0], y = D[2*i+1] - a[1], f = x * ux + y * uy, d = Math.abs(-x * uy + y * ux); if (f > 0.06 * L && f < 0.94 * L && d < 0.012 * L + 2) { P.push([D[2*i], D[2*i+1]]); sx += D[2*i]; sy += D[2*i+1]; m++; } }
    if (m < 6) return {x: a[0], y: a[1], t: Math.atan2(uy, ux), L: L};
    sx /= m; sy /= m; var xx = 0, xy = 0, yy = 0; P.forEach(function(p){ var x = p[0] - sx, y = p[1] - sy; xx += x * x; xy += x * y; yy += y * y; });
    return {x: sx, y: sy, t: 0.5 * Math.atan2(2 * xy, xx - yy), L: L};
  }
  function meet(p, q){ var a = Math.cos(p.t), b = Math.sin(p.t), c = Math.cos(q.t), d = Math.sin(q.t), z = a * d - b * c; if (Math.abs(z) < 0.2) return null;
    var f = ((q.x - p.x) * d - (q.y - p.y) * c) / z; return [p.x + a * f, p.y + b * f]; }
  /* ---- end S1738 ---- */

  // ---------------------------------------------------------------- the hint line
  var hintT = 0, hintNow = "";
  function setHint(t, off){ if (hintNow === t + !!off) return; hintNow = t + !!off; var h = $("hint"); h.textContent = t; h.className = off ? "off" : ""; }
  function hintFor(t, ms, off){ hintT = Date.now() + ms; setHint(t, off); }
  function calm(t, off){ if (Date.now() >= hintT) setHint(t, off); }

  // ---------------------------------------------------------------- the camera
  function openCam(){
    if (stream) return;
    if (!camSupported()) { hintFor("Is browser mein camera nahi khulta \u2014 Gallery ya File dabao", 60000, true); return; }
    var want = {video: {facingMode: {ideal: "environment"}, width: {ideal: cvScanOn ? 3264 : 1920}, height: {ideal: cvScanOn ? 2448 : 1440}}, audio: false};
    navigator.mediaDevices.getUserMedia(want).then(startStream, function(){
      return navigator.mediaDevices.getUserMedia({video: true, audio: false}).then(startStream);
    }).catch(function(err){ hintFor("Camera nahi khula (" + ((err && err.name) || "error") + ") \u2014 camera allow karo, ya Gallery / File dabao", 60000, true); });
  }
  function startStream(s){
    if (!isOpen) { s.getTracks().forEach(function(t){ t.stop(); }); return; }                         // closed while the phone was asking
    stream = s; hintT = 0; seenPaper = 0; openedAt = Date.now();
    var v = $("vid"); v.srcObject = s; var p = v.play(); if (p && p.catch) p.catch(function(){});
    liveStart();
  }
  function stopStream(){ liveStop(); if (stream) { stream.getTracks().forEach(function(t){ t.stop(); }); stream = null; } }
  window.addEventListener("pagehide", stopStream);
  document.addEventListener("visibilitychange", function(){
    if (document.hidden || !isOpen) return;
    var t = stream && stream.getVideoTracks()[0];
    if (!t || t.readyState === "ended") { stopStream(); openCam(); }                                  // the phone was locked: the camera again
  });

  // ---------------------------------------------------------------- the live outline
  var liveT = null, hist = [], ringT0 = 0, state = "none", lq = null, lastQAt = 0, seenPaper = 0, openedAt = 0, taking = false, offTaps = 0;
  var armed = true, sigs = [], lastSig = null, seenTill = 0, refused = false;
  function liveStart(){ if (!liveT) liveT = setTimeout(tick, 60); }
  function liveStop(){ if (liveT) { clearTimeout(liveT); liveT = null; } ringStop(); hist = []; lq = null; state = "none"; draw(null); }
  function ringStop(){ if (ringT0) { ringT0 = 0; $("sfring").classList.remove("go"); } }
  function tick(){
    var t0 = Date.now(); liveT = null;
    if (!stream || !isOpen) return;
    try { if (scr === "aim" && !taking && !asking && !document.hidden) look(); } catch (e) {}
    liveT = setTimeout(tick, Math.max(40, TICK_MS - (Date.now() - t0), Math.round((Date.now() - t0) * 0.6)));
  }
  function look(){
    var v = $("vid"); if (!v.videoWidth) return;
    var now = Date.now();
    if (!cvReady) { calm(cvScanOn && !cvWhy ? "Kaagaz rakho, phir button dabao (kinare dhoondhne wala aa raha hai\u2026)" : "Kaagaz rakho, phir button dabao"); return; }
    var sc = Math.min(1, CV_LIVE / Math.max(v.videoWidth, v.videoHeight));
    var c = document.createElement("canvas"); c.width = Math.round(v.videoWidth * sc); c.height = Math.round(v.videoHeight * sc);
    c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
    var w = c.width, h = c.height, q = findPage(c, CV_LIVE);
    var off = !!q && q.some(function(p){ return p[0] < EDGE * w || p[1] < EDGE * h || p[0] > w - EDGE * w || p[1] > h - EDGE * h; });
    if (off && !paperSure(c, q, w, h)) q = null;                                                       // the bare desk to its border, not a paper running off it
    if (!q) {
      if (lq && now - lastQAt < LOST_MS) return;                                                     // a look or two missed is not a paper gone
      ringStop(); hist = []; lq = null;
      if (paperFills(c)) { state = "full"; draw([[2, 2], [w - 2, 2], [w - 2, h - 2], [2, h - 2]], w, h, "off"); calm("Thoda peeche \u2014 poora kaagaz dikhao", true); return; }
      state = "none"; offTaps = 0; draw(null);
      if (now - Math.max(lastQAt, 0) >= GONE_MS) { armed = true; }                                    // the paper was taken away: the next one may come by itself
      calm(pages.length ? "Agla page rakho, ya Save" : (now - openedAt < 3000 || now - lastQAt > 6000 ? "Kaagaz desk par rakho" : "Thoda hilao\u2026 kinare dhoondh raha hoon"));
      return;
    }
    lastQAt = now; lq = {q: q, w: w, h: h, t: now};
    if (off) { ringStop(); hist = []; state = "off"; draw(q, w, h, "off"); calm("Thoda peeche \u2014 poora kaagaz dikhao", true); return; }
    offTaps = 0;
    hist.push({t: now, q: q}); while (hist.length > 1 && now - hist[1].t >= HOLD_MS) hist.shift();
    var mv = 0; hist.forEach(function(x){ mv = Math.max(mv, quadGap(x.q, q)); });
    var still = now - hist[0].t >= HOLD_MS && mv < STILL * w;
    if (ringT0 && mv < 2 * STILL * w) still = true;                                                    // a ring already filling forgives a little more
    if (!still) { ringStop(); seenTill = 0; state = "move"; draw(q, w, h, "move"); calm("Steady rakho\u2026"); return; }
    var sure = paperSure(c, q, w, h);
    state = sure ? "steady" : "weak"; draw(q, w, h, sure ? "steady" : "move");
    if (!sure || !autoOn) { ringStop(); calm("Kinare mil gaye \u2014 button dabao"); return; }
    if (!ringT0) {
      if (now < seenTill) { calm(SEEN()); return; }                                                    // looked a moment ago: the same page
      var s = pageSig(v, q, w, h);
      if (!armed && s && lastSig && sigSame(s, lastSig) < SAME) armed = true;                           // another page is under the camera now
      if (!armed || sigs.some(function(x){ return sigSame(s, x) >= SAME; })) { seenTill = now + 700; calm(SEEN()); return; }
      ringT0 = now; $("sfring").classList.add("go"); calm("Steady rakho\u2026"); return;
    }
    if (now - ringT0 >= RING_MS) capture();
  }
  function SEEN(){ return refused ? "Photo saaf nahi \u2014 Retake dabao" : "Yeh page aa chuka \u2014 agla rakho" + (pages.length ? ", ya Save" : ""); }
  function quadGap(a, b){ var m = 0; for (var i = 0; i < 4; i++) m = Math.max(m, Math.hypot(a[i][0] - b[i][0], a[i][1] - b[i][1])); return m; }
  function paperSure(c, q, w, h){                 // lighter inside than round it: a sheet on a desk, not a box of printing on the sheet
    var s = null, g = null;
    try { s = CV.imread(c); g = new CV.Mat(); CV.cvtColor(s, g, CV.COLOR_RGBA2GRAY); return brightInside(g, q, w, h) >= 12; }
    catch (e) { return false; } finally { [s, g].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
  }
  function paperFills(c){                         // no outline because the paper runs off the picture: bright, colourless, and its print goes on to the border
    var W = 90, H = Math.max(8, Math.round(90 * c.height / c.width)), t = document.createElement("canvas"); t.width = W; t.height = H;
    var g = t.getContext("2d"); g.drawImage(c, 0, 0, W, H);
    var D = g.getImageData(0, 0, W, H).data, n = 0, ink = 0, bn = 0, bi = 0, B = Math.round(0.12 * W);
    for (var y = 1; y < H; y++) for (var x = 0; x < W; x++) {
      var i = (y * W + x) * 4, mx = Math.max(D[i], D[i+1], D[i+2]), mn = Math.min(D[i], D[i+1], D[i+2]);
      if (mx <= 120 || mx - mn >= 55) continue;
      n++; var st = Math.abs(D[i+1] - D[i+1-W*4]) > 14; if (st) ink++;                                   // a step from one row to the next: a line of print
      if (x < B || y < B || x >= W - B || y >= H - B) { bn++; if (st) bi++; }
    }
    return n / (W * H) > 0.6 && ink / n > 0.03 && bn > 0 && bi / bn > 0.03;                                 // a pale desk has no print at the border
  }
  // "Yeh page aa chuka": the paper still lying there after its capture (or with its number just written on it) is never taken twice by itself
  var SS = 240, SL = 340, BL = 40, SR = 5;         // the page straightened small; compared block by block, each block free to move a little
  function pageSig(src, q, w, h){                // src: the video or a canvas; q: the outline in a w x h picture of it
    var wide = quadLen(q[0], q[1]) + quadLen(q[3], q[2]) > quadLen(q[0], q[3]) + quadLen(q[1], q[2]), nx = wide ? SL : SS, ny = wide ? SS : SL;
    var c = document.createElement("canvas"), f = Math.min(1, 900 / Math.max(src.videoWidth || src.width, src.videoHeight || src.height));
    c.width = Math.round((src.videoWidth || src.width) * f); c.height = Math.round((src.videoHeight || src.height) * f);
    c.getContext("2d").drawImage(src, 0, 0, c.width, c.height);
    var fx = c.width / w, fy = c.height / h, s = null, g = null, d = null, a = null, b = null, M = null;
    try {
      s = CV.imread(c); g = new CV.Mat(); d = new CV.Mat(); CV.cvtColor(s, g, CV.COLOR_RGBA2GRAY);
      a = CV.matFromArray(4, 1, CV.CV_32FC2, [q[0][0]*fx, q[0][1]*fy, q[1][0]*fx, q[1][1]*fy, q[2][0]*fx, q[2][1]*fy, q[3][0]*fx, q[3][1]*fy]);
      b = CV.matFromArray(4, 1, CV.CV_32FC2, [0, 0, nx, 0, nx, ny, 0, ny]); M = CV.getPerspectiveTransform(a, b);
      CV.warpPerspective(g, d, M, new CV.Size(nx, ny), CV.INTER_AREA, CV.BORDER_REPLICATE);
      return {nx: nx, ny: ny, a: new Uint8Array(d.data)};
    } catch (e) { return null; }
    finally { [s, g, d, a, b, M].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
  }
  function quadLen(a, b){ return Math.hypot(a[0] - b[0], a[1] - b[1]); }
  function sigSame(p, q){                         // 1 = the same print in the same places: the middle one of the printed blocks' agreements
    if (!p || !q || p.nx !== q.nx) return 0;
    var P = null, Q = null, out = null, sc = [];
    try {
      P = CV.matFromArray(p.ny, p.nx, CV.CV_8U, p.a); Q = CV.matFromArray(q.ny, q.nx, CV.CV_8U, q.a); out = new CV.Mat();
      for (var y = SR; y + BL + SR <= p.ny; y += BL) for (var x = SR; x + BL + SR <= p.nx; x += BL) {
        var s = 0, ss = 0; for (var j = 0; j < BL; j += 2) for (var i = 0; i < BL; i += 2) { var v = p.a[(y + j) * p.nx + x + i]; s += v; ss += v * v; }
        var n = BL * BL / 4; if (ss / n - (s / n) * (s / n) < 60) continue;                              // no print in this block
        var A = P.roi(new CV.Rect(x, y, BL, BL)), B = Q.roi(new CV.Rect(x - SR, y - SR, BL + 2 * SR, BL + 2 * SR));
        CV.matchTemplate(B, A, out, CV.TM_CCOEFF_NORMED); sc.push(CV.minMaxLoc(out).maxVal); A.delete(); B.delete();
      }
    } catch (e) { return 0; }
    finally { [P, Q, out].forEach(function(m){ try { if (m) m.delete(); } catch (e2) {} }); }
    if (sc.length < 3) return 0; sc.sort(function(a, b){ return a - b; }); return sc[sc.length >> 1];
  }
  var INK = {off: "#ff4d4d", steady: "#43d17a", move: "#ffcc33"};
  function draw(q, w, h, how){
    var o = $("sfov"), r = o.getBoundingClientRect(), g = o.getContext("2d");
    if (o.width !== Math.round(r.width) || o.height !== Math.round(r.height)) { o.width = Math.round(r.width); o.height = Math.round(r.height); }
    g.clearRect(0, 0, o.width, o.height);
    if (!q) { var v = $("vid"); if (!stream || !v.videoWidth) return;                                      // no paper yet: the faint frame to lay it in, desk showing all round
      var z = Math.min(o.width / v.videoWidth, o.height / v.videoHeight), a = v.videoWidth * z, b = v.videoHeight * z;
      g.strokeStyle = "#ffffff55"; g.lineWidth = 2; g.setLineDash([12, 10]); g.strokeRect((o.width - a) / 2 + a * 0.08, (o.height - b) / 2 + b * 0.08, a * 0.84, b * 0.84); g.setLineDash([]); return; }
    var f = Math.min(o.width / w, o.height / h), ox = (o.width - w * f) * 0.5, oy = (o.height - h * f) * 0.5;      // where object-fit puts the picture
    var p = q.map(function(z){ return [ox + z[0] * f, oy + z[1] * f]; });
    g.strokeStyle = g.fillStyle = INK[how]; g.lineWidth = 4; g.setLineDash(how === "steady" ? [] : [10, 8]);
    g.beginPath(); g.moveTo(p[0][0], p[0][1]); for (var k = 1; k < 4; k++) g.lineTo(p[k][0], p[k][1]); g.closePath(); g.stroke(); g.setLineDash([]);
    p.forEach(function(z){ g.beginPath(); g.arc(z[0], z[1], 7, 0, 7); g.fill(); });
  }

  // ---------------------------------------------------------------- a page taken
  function shoot(){
    var v = $("vid");
    if (!stream) { openCam(); return; }
    if (!v.videoWidth || taking) return;
    if ((state === "off" || state === "full") && ++offTaps < 3) { hintFor(offTaps < 2 ? "Pehle thoda peeche \u2014 kinare frame ke bahar hain" : "Kinare bahar hain \u2014 phir bhi lena ho to ek baar aur dabao", 2200, true); return; }
    offTaps = 0; capture();                                                                       // never a dead end: the third press takes it as it is
  }
  function capture(){
    var v = $("vid"), c = document.createElement("canvas"); c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
    var live = (lq && Date.now() - lq.t < LOST_MS + 100 && (state === "steady" || state === "move")) ? lq : null, s = null;
    if (live && cvReady) {
      s = pageSig(c, live.q, live.w, live.h);
    }
    taking = true; armed = false; refused = false; lastSig = s; if (s) { sigs.push(s); if (sigs.length > 12) sigs.shift(); }
    ringStop(); hist = [];
    $("sfflash").style.opacity = 0.9; setTimeout(function(){ $("sfflash").style.opacity = 0; }, 120);
    setTimeout(function(){ try { autoAddCV(c, live); } catch (e) { hintFor("Photo nahi li \u2014 phir se dabao", 2600, true); } taking = false; }, 40);
  }
  function autoAddCV(src, live){
    /* the widget's autoAddCV with one thing more: the outline the person SAW. src: a canvas (the camera) or an image URL (Gallery).
       The full-size finder is the finer one and is used when it agrees with the live outline; when it finds nothing, or something else
       (a box of printing), the live outline is the page. */
    if (!cvReady) { if (retakeIdx >= 0) pageSrc[retakeIdx] = null; autoAdd(typeof src === "string" ? src : src.toDataURL("image/jpeg", 0.92)); return; }
    var go = function(full){
      var q = findPage(full), du, n, whole = false;
      if (live) { var L = live.q.map(function(p){ return [p[0] * full.width / live.w, p[1] * full.height / live.h]; });
        if (!q || quadGap(q, L) > 0.04 * Math.max(full.width, full.height)) q = L; }
      if (!q) {
        var s = Math.min(1, 1400 / Math.max(full.width, full.height));
        var c2 = document.createElement("canvas"); c2.width = Math.round(full.width * s); c2.height = Math.round(full.height * s);
        c2.getContext("2d").drawImage(full, 0, 0, c2.width, c2.height);
        var f2 = autoDetect(c2);
        if (f2) q = f2.map(function(p){ return [p[0] / s, p[1] / s]; });
      }
      if (!q) { q = [[0, 0], [full.width, 0], [full.width, full.height], [0, full.height]]; whole = true; }
      var pg = null;
      try { pg = cvUpright(cvWarp(full, q, $("bw").checked)); du = pg.toDataURL("image/jpeg", 0.88); }
      catch (e) { if (retakeIdx >= 0) pageSrc[retakeIdx] = null; autoAdd(full.toDataURL("image/jpeg", 0.92)); return; }
      if (blurRefuseS618(pg)) { if (lastSig) { sigs.pop(); lastSig = null; } armed = false; refused = true; return; }    // the red box; it comes by itself again after Retake or a moved paper
      var orig = full.toDataURL("image/jpeg", 0.92);
      if (retakeIdx >= 0 && retakeIdx < pages.length) { n = retakeIdx; retakeIdx = -1; pages[n] = du; pageSrc[n] = orig; pageCorners[n] = q; pageRot[n] = 0; pageWhole[n] = whole; landed(n); }
      else { n = pages.length; pages.push(du); pageSrc[n] = orig; pageCorners[n] = q; pageRot[n] = 0; pageWhole[n] = whole; }
      renderPages(); updateSaveBar();
      if (blurForceS618) { blurKeptS618 = n; blurForceS618 = false; } else if (blurKeptS618 === n) { blurKeptS618 = -1; }
      if (importQueue.length) setTimeout(loadNextImport, 60); else $("cam").value = "";
    };
    if (typeof src === "string") {
      var img = new Image();
      img.onload = function(){ go(fullCanvas(img)); };
      img.onerror = function(){ say("Yeh photo khuli nahi"); if (importQueue.length) setTimeout(loadNextImport, 60); };
      img.src = src;
    } else { go(fullCanvas(src)); }
  }
  function landed(n){                             // the page seen dropping into the stack, and the words
    hintFor("Page " + (n + 1) + " aa gaya \u2014 agla page rakho, ya Save", 2600);
    var now = Date.now(); upq.forEach(function(it){ if (it.status === "ok" && it.sfOk) it.sfHide = Math.min(it.sfHide, Math.max(now, it.sfOk + 4000)); }); renderStamps();
    if (scr !== "aim" || !isOpen) return;
    var d = $("sfdrop"), h = root.clientHeight; d.src = pages[n];
    d.style.cssText = "display:block;transition:none"; void d.offsetWidth;
    setTimeout(function(){ d.style.cssText = "display:block;transition:all .5s cubic-bezier(.4,0,.2,1);left:18px;margin-left:0;top:" + (h - 114) + "px;width:64px;height:84px"; }, 180);
    setTimeout(function(){ d.style.cssText = ""; }, 720);
  }

  // ---------------------------------------------------------------- the stack, the review
  function renderPages(){
    while (pageSrc.length < pages.length) pageSrc.push(null);
    while (pageCorners.length < pages.length) pageCorners.push(null);
    while (pageRot.length < pages.length) pageRot.push(0);
    while (pageWhole.length < pages.length) pageWhole.push(false);
    var n = pages.length, up1 = n > lastLen; lastLen = n;
    $("sfstack").style.display = n ? "block" : "none"; $("sfgal").style.display = n ? "none" : "flex";
    if (n) { $("sfthumb").src = pages[n - 1]; $("sfcnt").textContent = n; }
    if (up1) landed(n - 1);
    if (sel >= n) sel = -1;
    $("sfttl").textContent = n + " page"; $("sfrev").classList.toggle("sel", sel >= 0);
    var g = $("sfgrid"); g.innerHTML = "";
    pages.forEach(function(du, i){
      var t = document.createElement("button"); t.type = "button"; t.className = "sfth" + (i === sel ? " sel" : "");
      t.innerHTML = '<img alt=""><span class=no>' + (i + 1) + '</span>' + (pageWhole[i] ? '<span class=wh>poori photo \u2014 Kinare se kaato</span>' : "");
      t.firstChild.src = du; t.onclick = function(){ sel = (sel === i) ? -1 : i; renderPages(); }; g.appendChild(t);
    });
    var a = document.createElement("button"); a.type = "button"; a.className = "sfth add"; a.textContent = "+"; a.onclick = function(){ show("aim"); }; g.appendChild(a);
    var kb = root.querySelector("[data-t=corners]"); kb.disabled = !(cvReady && sel >= 0 && pageSrc[sel]);
    root.querySelector("[data-t=move]").disabled = !(sel > 0);
  }
  function updateSaveBar(){
    var n = pages.length;
    $("camsave").style.display = n ? "block" : "none"; $("camsave").textContent = "\uD83D\uDCBE Save (" + n + " page)";
    $("savebtn").textContent = "\uD83D\uDCBE Save karo \u2014 " + n + " page, ek bill"; $("savebtn").disabled = !n;
  }
  function forget(){ seenTill = 0; sigs = []; lastSig = null; armed = true; }                                          // a page taken out or asked again: the same paper may come again
  var tools = {
    corners: function(){ if (!cvReady || !pageSrc[sel]) return; $("sfadjttl").textContent = "Page " + (sel + 1) + " \u2014 kinare"; scr = "stage"; adjustOpen(sel); },
    rotate: function(){ var i = sel; pageRot[i] = ((pageRot[i] || 0) + 1) % 4; turn(i, 1); },
    retake: function(){ retakeIdx = sel; sel = -1; forget(); show("aim"); hintFor("Woh page phir se rakho", 3000); },
    move: function(){ var i = sel; if (i < 1) return;
      [pages, pageSrc, pageCorners, pageRot, pageWhole].forEach(function(a){ var t = a[i]; a[i] = a[i - 1]; a[i - 1] = t; });
      if (blurKeptS618 === i) blurKeptS618 = i - 1; else if (blurKeptS618 === i - 1) blurKeptS618 = i;
      sel = i - 1; renderPages(); },
    del: function(){ var i = sel; [pages, pageSrc, pageCorners, pageRot, pageWhole].forEach(function(a){ a.splice(i, 1); });
      retakeIdx = -1; blurS618 = {slot: null, n: 0}; if (blurKeptS618 === i) blurKeptS618 = -1; else if (blurKeptS618 > i) blurKeptS618--;
      adjGenS559++; forget(); sel = -1; lastLen = pages.length; renderPages(); updateSaveBar(); }
  };
  function turn(i, k){                            // page i turned k quarters to the right
    var key = pages[i], im = new Image(); turning++;
    im.onload = function(){ var c = document.createElement("canvas"), odd = k % 2 === 1; c.width = odd ? im.height : im.width; c.height = odd ? im.width : im.height;
      var g = c.getContext("2d"); g.translate(c.width / 2, c.height / 2); g.rotate(k * Math.PI / 2); g.drawImage(im, -im.width / 2, -im.height / 2);
      var at = pages.indexOf(key); if (at >= 0) pages[at] = c.toDataURL("image/jpeg", 0.92); turning--; renderPages(); };
    im.onerror = function(){ turning--; };
    im.src = key;
  }
  function adjOk(){ var i = adjustIdx; if (i < 0) { stageBack(); return; } var r = pageRot[i] || 0; adjustDone(); pageWhole[i] = false; if (r) turn(i, r); else renderPages(); scr = "rev"; }
  function stageBack(){ stageCloseS559(); scr = "rev"; }

  // ---------------------------------------------------------------- Save, File, the stamps over the camera
  function pill(){ return $("sfpill").textContent; }
  function tag(fn){ var n = upSeq, l = pill(); fn(); if (upSeq > n && upq[0]) { upq[0].at = l + " \u00b7 " + upq[0].at; renderStamps(); } }      // the lane beside the time, on the stamp
  function doSave(){
    if (!pages.length) return;
    if (turning) return;                                                                                // a page is being turned: the button works again in a moment
    tag(function(){ enqueue(pages.slice()); });
    pages = []; pageSrc = []; pageCorners = []; pageRot = []; pageWhole = []; retakeIdx = -1; sel = -1; lastLen = 0; adjGenS559++; armed = false;
    renderPages(); updateSaveBar(); show("aim"); hintFor("Agla kaagaz rakho", 3500);
  }
  // S1751 (his 20:22, 30-Dec): a number is one thin line for STAMP_MS, then a small chip beside Challan -- never a big tile; on the card, one line
  function stampRow(it, now){
    var pic = it.thumb ? '<img src="' + it.thumb + '" alt="">' : "<u>\uD83D\uDCC4</u>", pg = it.pages ? it.pages + " page" : "file";
    if (it.status === "fail") return '<div class="sfst bad f">' + pic + '<b>Upload nahi hua</b><button type=button class=btn data-retry="' + it.n + '">\uD83D\uDD01 Dobara bhejo</button></div>';
    if (it.status !== "ok") return '<div class="sfst go">' + pic + "<b>Bhej rahe hain\u2026" + (it.tries > 1 ? " (koshish " + it.tries + ")" : "") + "</b><i>" + pg + "</i></div>";
    if (now >= it.sfHide) return "";
    if (it.dup) return '<div class="sfst bad">' + pic + "<b>" + esc(it.dup) + "</b><i>pehle scan ho chuka \u2014 wahi number likho</i></div>";
    return '<div class=sfst>' + pic + "<b>" + esc(it.stamp || "\u2713") + "</b><i>kaagaz par likho \u00b7 " + pg + "</i></div>";
  }
  var stampT = 0;
  function renderStamps(){
    var now = Date.now(), h = "", next = 0, done = [], small = [], box = $("stampbox"), last = $("sflast");
    upq.slice(0, 8).forEach(function(it){
      if (it.status === "ok") { if (!it.sfOk) { it.sfOk = now; it.sfHide = now + (it.dup ? 3 : 1) * STAMP_MS; } done.push(it.dup || it.stamp || "\u2713"); if (now >= it.sfHide) small.push(done[done.length - 1]); if (now < it.sfHide) next = next ? Math.min(next, it.sfHide) : it.sfHide; }
      h += stampRow(it, now); });
    if (!isOpen && small.length) h += '<div class=sfnums>Abhi ke number: <b>' + small.map(esc).join(" \u00b7 ") + "</b></div>";
    box.innerHTML = h; var row = !!box.querySelector(".sfst");
    last.style.display = done.length && !row ? "" : "none"; last.textContent = done.length ? "\u2713 " + done[0] : "";
    Array.prototype.forEach.call(box.querySelectorAll("[data-retry]"), function(b){ b.onclick = function(){ retryItem(parseInt(b.getAttribute("data-retry"), 10)); }; });
    clearTimeout(stampT); if (next) stampT = setTimeout(renderStamps, next - now + 20);
  }

  // ---------------------------------------------------------------- the screens, opening and closing
  function show(s){ scr = s; stageCloseS559(); $("sfaim").classList.toggle("on", s === "aim"); $("sfrev").classList.toggle("on", s === "rev");
    hist = []; ringStop(); if (s === "aim") { hintT = 0; if (isOpen && !stream) openCam(); } else { renderPages(); } }
  function relabel(text){ if (text != null) lane = text; var f = CFG.uploadFields, ch = f.challan === "1", su = f.summary === "1";
    $("sfpill").textContent = lane + (ch ? " \u00b7 challan" : su ? " \u00b7 summary" : "");
    root.querySelectorAll(".sfch").forEach(function(b){ b.classList.toggle("on", ch); }); root.querySelectorAll(".sfsu").forEach(function(b){ b.classList.toggle("on", su); b.style.display = summaryLane ? "" : "none"; }); }
  function open(label, sanj){
    summaryLane = !!sanj; relabel(label || "");
    if (isOpen) return;
    isOpen = true; document.body.classList.add("sf-open"); root.style.display = "block"; $("sfstamps").appendChild($("stampbox")); renderStamps();
    if (!pushed) { try { history.pushState({sf: 1}, ""); pushed = true; } catch (e) {} }                // the phone's own Back closes the camera, never the page
    renderPages(); updateSaveBar(); setHint("Kaagaz desk par rakho"); show("aim");
  }
  function close(){
    isOpen = false; asking = false; $("sfask").style.display = "none"; stopStream(); blurBoxS618(false);
    root.style.display = "none"; document.body.classList.remove("sf-open"); $("sfhome").insertBefore($("stampbox"), $("sfhome").firstChild); renderStamps();
    if (pushed) { pushed = false; leaving = true; try { history.back(); } catch (e) { leaving = false; } }
  }
  var afterAsk = null;
  function band(then){                            // pages in the stack are never dropped without the question
    if (!pages.length) { then(); return; }
    afterAsk = then; asking = true; ringStop(); $("sfaskq").textContent = pages.length + " page bina save ke \u2014 chhodein?"; $("sfask").style.display = "block";
  }
  function askEnd(yes){ asking = false; $("sfask").style.display = "none"; if (!yes) { afterAsk = null; return; }
    pages = []; pageSrc = []; pageCorners = []; pageRot = []; pageWhole = []; retakeIdx = -1; sel = -1; lastLen = 0; blurS618 = {slot: null, n: 0}; blurKeptS618 = -1; forget(); renderPages(); updateSaveBar();
    var f = afterAsk; afterAsk = null; if (f) f(); }
  window.addEventListener("popstate", function(){
    if (leaving) { leaving = false; return; }
    if (!isOpen) return;
    pushed = false;
    if (asking) { askEnd(false); } else if (scr === "stage") { stageBack(); } else if (scr === "rev") { show("aim"); }
    else if (!pages.length) { close(); return; } else { band(close); }
    try { history.pushState({sf: 1}, ""); pushed = true; } catch (e) {}
  });
  window.addEventListener("online", function(){ upq.forEach(function(it){ if (it.status === "fail") { it.status = "wait"; it.tries = 0; } }); pump(); });
  window.addEventListener("beforeunload", function(e){ if (upq.some(function(it){ return it.status === "wait" || it.status === "up"; }) || pages.length) { e.preventDefault(); e.returnValue = ""; } });

  // ---------------------------------------------------------------- the buttons
  $("shootbtn").addEventListener("click", shoot);
  $("camsave").addEventListener("click", doSave);
  $("savebtn").addEventListener("click", doSave);
  $("sfstack").addEventListener("click", function(){ sel = -1; show("rev"); });
  $("sfback").addEventListener("click", function(){ show("aim"); });
  $("sfmore").addEventListener("click", function(){ show("aim"); });
  $("sfband").addEventListener("click", function(){ band(close); });
  $("sfaskyes").addEventListener("click", function(){ askEnd(true); });
  $("sfaskno").addEventListener("click", function(){ askEnd(false); });
  $("sfadjback").addEventListener("click", stageBack);
  $("addpage").addEventListener("click", adjOk);
  $("resetcorners").addEventListener("click", resetCorners);
  $("sftools").addEventListener("click", function(e){ var b = e.target.closest("[data-t]"); if (b && !b.disabled && sel >= 0 && !turning) tools[b.getAttribute("data-t")](); });
  $("sfnote").addEventListener("click", function(e){ if (e.target.id === "blurretake") { armed = true; } });
  $("cam").addEventListener("change", function(e){ var f = Array.prototype.slice.call(e.target.files || []); if (!f.length) return; importQueue = f; loadNextImport(); });
  $("directfile").addEventListener("change", function(e){ var f = (e.target.files || [])[0]; if (!f) return; tag(function(){ enqueueFile(f); }); hintFor("Agla kaagaz rakho", 3500); e.target.value = ""; });
  root.querySelectorAll(".sfch").forEach(function(b){ b.addEventListener("click", function(){ var on = CFG.uploadFields.challan !== "1"; if (window._challanSet) window._challanSet(on); if (on && window._summarySet) window._summarySet(false); relabel(); }); });
  root.querySelectorAll(".sfsu").forEach(function(b){ b.addEventListener("click", function(){ if (window._summarySet) window._summarySet(CFG.uploadFields.summary !== "1"); relabel(); }); });
  if (V3.oldUrl) $("sfold").firstChild.addEventListener("click", function(e){ var u = this.href; e.preventDefault(); band(function(){ window.location.replace(u); }); });
  ov.addEventListener("mousedown", down); ov.addEventListener("mousemove", move); addEventListener("mouseup", up);
  ov.addEventListener("touchstart", down, {passive: false}); ov.addEventListener("touchmove", move, {passive: false});
  ov.addEventListener("touchend", up); ov.addEventListener("touchcancel", up);

  window.scannerFull = {version: "S1734", open: open, relabel: relabel,
    state: function(){ return {open: isOpen, screen: scr, paper: state, pages: pages.length, ready: cvReady, why: cvWhy, armed: armed, ring: !!ringT0, auto: autoOn, queue: upq.map(function(i){ return i.status; }), hint: $("hint").textContent}; },
    _t: {find: function(c, m){ return findPage(c, m); }, plain: function(c, m){ return cvFindQuad(c, m); }, sig: pageSig, same: sigSame, fills: paperFills, sure: paperSure, sharp: sharpS618, pages: function(){ return pages.slice(); }, corners: function(){ return pageCorners.slice(); }}};
  renderPages(); updateSaveBar(); cvLoad();
})();
