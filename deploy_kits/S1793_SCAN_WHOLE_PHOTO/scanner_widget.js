/* scanner_widget.js — shared document-scanner widget (Stage 1A)
 * ----------------------------------------------------------------------------
 * Reusable across apps (Asset Register now; Casepack next). The host page mounts
 * it by (a) placing <div id=scanroot></div>, (b) setting window.SCANNER_CONFIG,
 * (c) loading jsPDF, then this file. NOTHING app-specific lives here.
 *
 * window.SCANNER_CONFIG = {
 *   title:        "Scan → Office Printer",     // heading
 *   uploadUrl:    "/files/upload",             // where each file POSTs
 *   fileField:    "file",                      // multipart field name for the blob
 *   uploadFields: { entity:"asset", entity_id:"5", sensitive:"1" }, // sent with every file
 *   nameBase:     "Office_Printer",            // sanitised filename stem (date appended)
 *   backUrl:      "/asset/5",                  // where "finish"/"done" returns
 *   allowIdCard:  true, allowBatch: true       // optional feature gates (default true)
 * }
 *
 * Camera / homography-warp / loupe / edge-handle logic is carried VERBATIM from
 * Asset Register v1.2.0. New in 1A: multi-photo import, add-whole-image (no crop),
 * per-page delete, ID-card 2-up, batch (one file each, renamable), editable
 * filename before every save.
 *
 * ===========================================================================
 * v2 (S207, 28-Aug-2026) -- three faults found by scanning a real driving licence.
 * The SCANNER_CONFIG contract above is UNCHANGED; this is a drop-in replacement.
 *
 *   1. NO AUTOCROP. resetCorners() set a fixed 8% inset and that was the whole
 *      of it -- the header of v1 said auto-detect was "Stage 1B and deliberately
 *      NOT here". A licence fills perhaps a third of the frame, so all four
 *      corners had to be dragged a long way, every single time. autoDetect()
 *      below now places the outline on the document. Manual dragging is
 *      untouched and remains the fallback it always was.
 *
 *   2. THE CAMERA HID THE BUTTONS. <video> carried max-width:100% and NO height
 *      limit. Held upright a phone returns a portrait stream, so on a 390px
 *      screen the video rendered ~520px tall; with the heading, three mode
 *      radios, the hint and the open-camera row above it, Capture sat about
 *      700px down -- below the fold, with Save further down still.
 *
 *   3. THE BUTTONS WERE TOO SMALL TO HIT. .btn is ~33px tall and .btn.small
 *      ~22px, against ~44px for a reliable finger. Three of the four buttons in
 *      the stage row were the small variant.
 *
 * Everything below the marked v2 blocks is v1, byte for byte. BASELINE.md5
 * records the file this was cut from.
 *
 * S441 (01-Oct-2026, D643) -- FOUR OPT-IN SWITCHES, all absent for every caller
 * that does not set them, so the asset pages, Casepack and the finance scan
 * surfaces behave exactly as before. Only the bill intake sets them:
 *   autoPage     every photo becomes a page by itself (the detected outline,
 *                else the whole photo); no "Add this page" tap; the camera
 *                stays open; each thumbnail carries a small Retake.
 *   inlineStamp  Save does not leave the page: the bill joins an upload queue,
 *                its stamp number shows big as soon as the server gives it,
 *                and the camera is ready for the next bill at once.
 *   retryUpload  a slow or failed upload retries by itself (6 tries, about a
 *                minute), carrying one client_token, so a retry that crosses a
 *                late success can never make a second bill.
 *   directFile   "PDF / file": a bill from WhatsApp or e-mail goes up as it
 *                is -- one bill, one stamp, no paper.
 * ------------------------------------------------------------------------- */
(function () {
  var CFG = window.SCANNER_CONFIG || {};
  CFG.fileField = CFG.fileField || "file";
  CFG.uploadFields = CFG.uploadFields || {};
  CFG.nameBase = (CFG.nameBase || "scan").toString();
  CFG.backUrl = CFG.backUrl || "/";
  var allowId = CFG.allowIdCard !== false;
  var allowBatch = CFG.allowBatch !== false;
  var autoPage = CFG.autoPage === true, inlineStamp = CFG.inlineStamp === true;      // S441
  var retryUp = CFG.retryUpload === true, directFile = CFG.directFile === true;      // S441
  var cvScanOn = (CFG.cvScan === true) && !!CFG.cvUrl;                                  // S523: the smart outline (set below)

  // S219 -- THE SIZE PRIOR (opt-in; absent for every caller that does not set it,
  // so nothing that works today changes).
  //
  // The owner measured it: >95% of pharmacy purchase bills are HALF A4. A page
  // of print offers the detector a rectangle every bit as convincing as the
  // paper, and which one wins turns out to depend on the printed content -- so
  // telling it what shape to expect removes the ambiguity instead of trying to
  // out-think the pixels. A5 is 148x210mm, aspect 0.705 portrait.
  //
  // expectAspect  width/height of the page we expect (0.705 for half A4)
  // expectLabel   what to call it on screen
  // expectTol     how far off that ratio may be. Default 0.15, and that number
  //               is measured, not chosen: the text blocks this exists to reject
  //               came out at 0.82 and 0.59 against a page of 0.705 -- 0.16 away
  //               -- while an axis-aligned box round a page tilted 8 degrees is
  //               only 0.09 away, and 13 degrees 0.15. So 0.15 rejects the
  //               printing and still accepts a bill laid down a little crooked;
  //               beyond that the user gets the guide, which is no worse than
  //               the inset they get today.
  var wantAR = parseFloat(CFG.expectAspect) || 0;
  var wantTol = parseFloat(CFG.expectTol) || 0.15;
  var wantLbl = CFG.expectLabel || "";
  function arOK(w, h){
    var wantAR = parseFloat(CFG.expectAspect) || 0, wantTol = parseFloat(CFG.expectTol) || 0.15;   // S618: CFG read at call time
    if (!wantAR || w <= 0 || h <= 0) return true;      // no prior -> judge nothing
    var a = w / h;
    var d = Math.min(Math.abs(a - wantAR) / wantAR,
                     Math.abs(a - 1 / wantAR) * wantAR);   // portrait OR landscape
    return d <= wantTol;
  }
  // The rectangle we ask the user to fill: the expected shape, inset enough to
  // leave the margin the surface fit needs in order to see the desk at all.
  function guideRect(W, H){
    var wantAR = parseFloat(CFG.expectAspect) || 0;                    // S618: CFG read at call time
    if (!wantAR) return null;
    var m = 0.80, w = W * m, h = w / wantAR;
    if (h > H * m) { h = H * m; w = h * wantAR; }
    return [(W - w) / 2, (H - h) / 2, w, h];
  }

  var root = document.getElementById("scanroot");
  if (!root) { return; }

  /* ============== v2: STYLES, INJECTED SO THE HOST PAGE NEED NOT CHANGE =====
     The widget is shared -- Asset Register today, Casepack next -- so its
     contract must not move. These rules are scoped to #scanroot and override
     the host stylesheet without touching it.

     THE TWO FIXES THAT MATTER
       * #vid gets a max-height. Without one, a portrait phone stream rendered
         ~520px tall and pushed Capture below the fold. 55vh leaves room for the
         button under it on every phone we have.
       * The capture and save bars are sticky. Even if something above them is
         tall, the thing you must press next is on screen.

     And every control a finger has to find is at least 44px tall. .btn was 33px
     and .btn.small was 22px, which is why they felt crude -- they were not ugly
     so much as hard to hit while holding a document in the other hand.
  */
  (function injectStyle(){
    if (document.getElementById("scanner-v2-style")) return;
    var st = document.createElement("style");
    st.id = "scanner-v2-style";
    st.textContent = [
      "#scanroot .btn,#scanroot button{min-height:44px;padding:11px 18px;font-size:15px;",
        "border-radius:7px;line-height:1.2}",
      "#scanroot .btn.small{min-height:44px;padding:11px 14px;font-size:14px;",
        "background:#e8edf6;color:#1f3864}",
      "#scanroot .btn.small:active{background:#d6dfef}",
      "#scanroot .btnrow{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}",
      "#scanroot .btnrow .btn{flex:1 1 auto}",
      "#scanroot .btnrow.stack .btn{flex:1 1 100%}",
      "#scanroot #vid{width:100%;max-height:55vh;object-fit:contain;display:block;",
        "border:1px solid #999;background:#000;border-radius:6px}",
      "#scanroot #cambar,#scanroot #savebar{position:sticky;bottom:0;z-index:5;",
        "background:#fff;padding:10px 0 8px;border-top:1px solid #d5deee}",
      "#scanroot #modebar{display:flex;flex-direction:column;gap:6px;margin-bottom:10px}",
      "#scanroot #modebar label{display:flex;align-items:center;gap:8px;min-height:40px;margin:0}",
      "#scanroot #modebar input{width:20px;height:20px;flex:0 0 auto}",
      "#scanroot #cv,#scanroot #ov{max-width:100%;height:auto}",
      "#scanroot input[type=text]{min-height:44px;font-size:16px;padding:8px 10px;width:100%;",
        "max-width:320px;box-sizing:border-box}",
      "#scanroot .hintline{margin:6px 0 10px}",
      "@media (prefers-color-scheme:dark){#scanroot #cambar,#scanroot #savebar{background:#161f1d}}"
    ].join("");
    document.head.appendChild(st);
  })();
  /* ===================== end v2: STYLES =================================== */

  // ---------------------------------------------------------------- UI markup
  root.innerHTML =
    '<div class=card>' +
      '<h2 style="margin-top:0">' + esc(CFG.title || "Scan document") + '</h2>' +

      // S219: a radio group with ONE option is not a choice -- it is a control
      // that cannot be operated, and every live caller (asset intake, and all
      // five finance scan surfaces) sets allowIdCard:false + allowBatch:false,
      // so on EVERY production screen this bar held a single unusable radio,
      // 40px tall, below the 44px thumb target v2 exists to guarantee. The
      // S207 suite never saw it because host.html leaves both gates at their
      // default of true -- a green suite proving a configuration nothing runs.
      // With only one mode there is nothing to choose, so the bar is not drawn;
      // camChrome() already guards its lookups with `if (e)`.
      ((allowId || allowBatch) ?
      '<div id=modebar style="margin-bottom:8px">' +
        '<label style="margin-right:14px"><input type=radio name=scanmode value=doc checked style="width:auto"> Document <span class=muted>(pages \u2192 one PDF)</span></label>' +
        (allowId ? '<label style="margin-right:14px"><input type=radio name=scanmode value=idcard style="width:auto"> ID card <span class=muted>(front + back on one page)</span></label>' : '') +
        (allowBatch ? '<label><input type=radio name=scanmode value=batch style="width:auto"> Batch <span class=muted>(each scan = own file)</span></label>' : '') +
      '</div>' : '') +

      '<p id=hint class="muted hintline"></p>' +
      (inlineStamp ? '<div id=stampbox></div>' : '') +                                   // S441

      '<div class="btnrow" id=opencamrow>' +
        '<button type=button class=btn id=opencam style="flex:2 1 60%">\uD83D\uDCF7 Open camera</button>' +
        '<label class="btn small" style="margin:0;display:flex;align-items:center;justify-content:center">Choose photo' +
        '<input type=file id=cam accept="image/*" multiple style="display:none"></label>' +
        (directFile ? '<label class="btn small" style="margin:0;display:flex;align-items:center;justify-content:center">\uD83D\uDCC4 PDF / file' +
          '<input type=file id=directfile accept="application/pdf,image/*" style="display:none"></label>' : '') +       // S441
      '</div>' +

      '<div id=camwrap style="display:none">' +
        '<video id=vid playsinline autoplay muted></video>' +
        // S219: framing advice, shown only when a page size is expected. The
        // margin is not politeness -- the detector fits the desk from a ring
        // around the frame, so if the paper reaches the edges there is no desk
        // left to fit, and it locks onto the printing instead.
        (wantAR ? '<p id=guidehint class=muted style="margin:6px 0 0">Lay the ' +
          esc(wantLbl || 'bill') + ' flat and keep a little desk visible all ' +
          'the way round \u2014 fill about three quarters of the screen.</p>' : '') +
        '<div id=cambar class="btnrow">' +
          '<button type=button class=btn id=shootbtn style="flex:2 1 60%">\u25CF Capture</button>' +
          (autoPage ? '<button type=button class=btn id=camsave style="display:none;flex:1 1 100%;background:#2e7d5b">\uD83D\uDCBE Save</button>' : '') +   // S441
          '<button type=button class="btn small" id=cancelcam>Cancel</button>' +
          '<select id=camsel style="max-width:220px;display:none"></select>' +
        '</div>' +
      '</div>' +

      '<div id=stage style="display:none">' +
        '<div style="position:relative;display:inline-block;touch-action:none">' +
          '<canvas id=cv style="max-width:100%;border:1px solid #999"></canvas>' +
          '<canvas id=ov style="position:absolute;left:0;top:0;max-width:100%"></canvas>' +
          '<canvas id=loupe width=150 height=150 style="position:absolute;top:8px;right:8px;border:3px solid #1f9dff;border-radius:75px;background:#fff;display:none;pointer-events:none"></canvas>' +
        '</div>' +
        '<p class=muted>Drag a <b>round corner</b> or a <b>square edge</b> handle (or the line) to move a whole side. A magnifier appears while you drag.</p>' +
        '<label><input type=checkbox id=bw checked style="width:auto"> Document mode (B&amp;W, flatten shadows + boost contrast)</label>' +
        '<div class="btnrow stack">' +
          '<button type=button class=btn id=addpage>\u2714 Add this page</button>' +
        '</div>' +
        // S219 -- PAGE PRESETS, on the review screen rather than the aim screen.
        // Before the shot a preset is a promise; after it you can see the photo,
        // tap the shape and have the outline land on it -- one nudge instead of
        // four drags. "Free" is not decoration: >95% of purchase bills are half
        // A4, and the day one is not, a preset without an escape is an obstacle.
        '<p class=muted style="margin:8px 0 4px">Snap the outline to a page size:</p>' +
        '<div class="btnrow" id=presetrow>' +
          '<button type=button class="btn small preset" data-ar="0.7048" id=preA5>Medical bill (A5)</button>' +
          '<button type=button class="btn small preset" data-ar="0.7071" id=preA4>A4</button>' +
          '<button type=button class="btn small preset" data-ar="0.35" id=preStrip>Strip</button>' +
          '<button type=button class="btn small preset" data-ar="0" id=preFree>Free</button>' +
        '</div>' +
        '<div class="btnrow">' +
          '<button type=button class="btn small" id=addwhole>\u2795 Add whole image</button>' +
          '<button type=button class="btn small" id=resetcorners>Reset outline</button>' +
          '<button type=button class="btn small" id=retake>Retake</button>' +
        '</div>' +
      '</div>' +

      '<div id=pages style="margin:6px 0"></div>' +

      '<div id=savebar style="display:none;border-top:1px solid #d5deee;padding-top:8px;margin-top:6px">' +
        '<label style="display:block">File name' +
          '<span style="display:inline-flex;align-items:center;max-width:100%">' +
          '<input type=text id=fname style="max-width:280px" autocomplete=off>' +
          '<span id=fext class=muted style="margin-left:4px">.pdf</span></span>' +
        '</label>' +
        '<p><button type=button class=btn id=savebtn disabled>\uD83D\uDCBE Save</button> ' +
           '<span id=msg class=muted></span></p>' +
      '</div>' +

      '<div id=batchlist style="display:none;margin-top:8px"></div>' +
      '<p><a id=backlink href="' + esc(CFG.backUrl) + '">\u2190 back</a></p>' +
    '</div>';

  // ---------------------------------------------------------------- elements
  function $(id){ return document.getElementById(id); }
  var cv = $("cv"), ov = $("ov");
  var ctx = cv.getContext("2d"), octx = ov.getContext("2d");

  // ---------------------------------------------------------------- state
  var srcImg = null, corners = [], drag = null, last = null, stream = null;
  var pages = [];           // captured page dataURLs for the CURRENT file
  var mode = "doc";         // 'doc' | 'idcard' | 'batch'
  var idStep = 0;           // 0 = expecting front, 1 = expecting back (id mode)
  var batchSeq = 1;         // running file number in batch mode
  var savedCount = 0;
  var SCANNER_V2 = "S207.1";     // so a live page can be identified at a glance

  // ---------------------------------------------------------------- helpers
  function esc(s){ return String(s).replace(/[&<>"']/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function say(t){ $("msg").textContent = t || ""; }
  function today(){ var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2,"0") + "-" + String(d.getDate()).padStart(2,"0"); }
  function defaultName(){
    if (mode === "idcard") return CFG.nameBase + "_ICard";
    if (mode === "batch")  return CFG.nameBase + "_" + today() + "_" + batchSeq;
    return CFG.nameBase + "_" + today();
  }
  function refreshHint(){
    var h = $("hint");
    if (mode === "idcard") h.textContent = idStep === 0
      ? "ID card: capture / choose the FRONT first, add it, then the BACK."
      : "Now capture / choose the BACK. Both sides go on one page.";
    else if (mode === "batch") h.textContent = "Batch: each saved file is separate (auto-named, you can rename). File #" + batchSeq + ".";
    else if (autoPage) h.textContent = "Har photo ek page hai \u2014 bill ke saare page kheencho, phir Save.";   // S441
    else h.textContent = "Add one or more pages, then Save as a single PDF.";
  }

  // ---------------------------------------------------------------- mode radios
  Array.prototype.forEach.call(document.getElementsByName("scanmode"), function(r){
    r.addEventListener("change", function(){
      mode = this.value; idStep = 0;
      pages = []; renderPages(); resetShot(); say("");
      $("batchlist").style.display = (mode === "batch" && savedCount) ? "block" : "none";
      refreshHint(); updateSaveBar();
    });
  });

  /* ======================= v2: AUTO-DETECT THE DOCUMENT ====================
     Dependency-free. No OpenCV, nothing downloaded -- this runs on the phone
     the staff already hold, on a page served from our own VPS.

     HOW IT WORKS, AND WHY THIS METHOD
       A document on a desk has one property nothing else in the frame has: a
       long, straight, high-contrast border with quiet space outside it. So:
       downscale to 320px, take the gradient magnitude, keep only the strongest
       edges, then project that energy onto the rows and the columns. The
       OUTERMOST strong column is the document's left or right edge; the
       outermost strong row is its top or bottom.

       Projecting is what makes interior text harmless. Printing inside the card
       generates plenty of gradient, but it is all INSIDE the border, so it never
       moves an outer boundary. That is the whole trick, and it is why this
       works on a driving licence, which is mostly text.

     WHAT IT DOES NOT DO
       It finds an upright rectangle, not a perspective quadrilateral. Hold the
       phone at a steep angle and the box will be honest but loose, and you drag
       the corners as before. Fixing that properly means OpenCV.js and an 8MB
       download on a phone in a pharmacy -- worth doing on evidence that this is
       not enough, not before.

     IT REFUSES RATHER THAN GUESSES
       A box smaller than 4% or larger than 96% of the frame is not a document,
       it is a failure to find one. In that case it returns null and the old
       8% inset is used, exactly as before. A wrong outline placed confidently
       is worse than the neutral one, because nobody checks a confident answer.
  */
  function autoDetect(source){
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
  }
  function inkOutside(source, q){
    /* S1793 (F-2572): the share of print OUTSIDE an outline, 0 to 1. A paper on a desk has hardly any round it; an outline set on a part of
       the bill (the stamp, a table) has the rest of the bill's print round it. partOfBill says when that is too much. */
    var k = Math.min(1, 640 / Math.max(source.width, source.height)), w = Math.max(8, Math.round(source.width * k)), h = Math.max(8, Math.round(source.height * k));
    var t = document.createElement("canvas"); t.width = w; t.height = h; t.getContext("2d").drawImage(source, 0, 0, w, h);
    var D = t.getContext("2d").getImageData(0, 0, w, h).data, G = new Float32Array(w * h), I = new Float64Array((w + 1) * (h + 1)), x, y, i;
    for (i = 0; i < w * h; i++) G[i] = 0.299 * D[i * 4] + 0.587 * D[i * 4 + 1] + 0.114 * D[i * 4 + 2];
    for (y = 0; y < h; y++) { var row = 0; for (x = 0; x < w; x++) { row += G[y * w + x]; I[(y + 1) * (w + 1) + x + 1] = I[y * (w + 1) + x + 1] + row; } }
    var cx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, cy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
    var e = q.map(function(p){ return [(cx + (p[0] - cx) * 1.05) * k, (cy + (p[1] - cy) * 1.05) * k]; }), n = 0, ink = 0;
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) {
      var pos = 0; for (i = 0; i < 4; i++) { var a = e[i], b = e[(i + 1) % 4]; if ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0) pos++; }
      if (pos === 4 || pos === 0) continue;                                          // inside the outline
      var x0 = Math.max(0, x - 12), x1 = Math.min(w, x + 13), y0 = Math.max(0, y - 12), y1 = Math.min(h, y + 13);
      var m = (I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0]) / ((x1 - x0) * (y1 - y0));
      n++; if (G[y * w + x] < m - 15) ink++;
    }
    return n < 0.02 * w * h ? 0 : ink / n;
  }
  function partOfBill(source, q){                                                       // a small outline needs less print round it to be refused
    var s = 0, i, p, n; for (i = 0; i < 4; i++) { p = q[i]; n = q[(i + 1) % 4]; s += p[0] * n[1] - n[0] * p[1]; }
    return inkOutside(source, q) > (Math.abs(s) / 2 < 0.35 * source.width * source.height ? 0.02 : 0.07);
  }
  window.__scannerS1793 = {version: "S1793.1", inkOutside: inkOutside};
  window.__scannerAutoDetect = autoDetect;   // exposed so the selftest can drive it
  /* ===================== end v2: AUTO-DETECT ============================== */

  // ---------------------------------------------------------------- image load
  function loadImage(src){
    var img = new Image();
    img.onload = function(){
      var s = Math.min(1, 1400 / Math.max(img.width, img.height));
      cv.width = ov.width = Math.round(img.width * s);
      cv.height = ov.height = Math.round(img.height * s);
      ctx.drawImage(img, 0, 0, cv.width, cv.height); srcImg = img;
      // v2: put the outline ON the document. Falls back to the old 8% inset
      // whenever detection is not confident -- see autoDetect above.
      var found = autoDetect(cv);
      if (found) {
        corners = found;
        say("Outline placed automatically \u2014 drag a corner if it needs nudging.");
      } else {
        var mx = cv.width * 0.08, my = cv.height * 0.08;
        corners = [[mx,my],[cv.width-mx,my],[cv.width-mx,cv.height-my],[mx,cv.height-my]];
        say("Could not find the edges \u2014 drag the corners onto the document.");
      }
      $("stage").style.display = "block"; drawOverlay();
      $("stage").scrollIntoView({behavior:"smooth", block:"nearest"});
    };
    img.onerror = function(){ say("Could not read that image."); };
    img.src = src;
  }
  // multi-file import: queue them; when one is added the next auto-loads
  var importQueue = [];
  function loadNextImport(){
    if (!importQueue.length) return;
    (autoPage ? (cvScanOn ? autoAddCV : autoAdd) : loadImage)(URL.createObjectURL(importQueue.shift()));        // S441; S523
  }
  $("cam").addEventListener("change", function(e){
    var files = Array.prototype.slice.call(e.target.files || []);
    if (!files.length) return;
    importQueue = files; loadNextImport();
  });

  // ---------------------------------------------------------------- live camera (verbatim v1.2.0)
  function camSupported(){ return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia); }
  function openCam(){
    if (!camSupported()){ say('This browser has no camera access (needs https). Use "Choose photo(s)".'); return; }
    var want = {video:{facingMode:{ideal:"environment"}, width:{ideal: cvScanOn ? 3264 : 1920}, height:{ideal: cvScanOn ? 2448 : 1440}}, audio:false};   // S523: 8 MP with the smart outline
    navigator.mediaDevices.getUserMedia(want).then(startStream).catch(function(){
      navigator.mediaDevices.getUserMedia({video:true, audio:false}).then(startStream).catch(function(err){
        say('Camera unavailable (' + (err && err.name ? err.name : "error") + '). Use "Choose photo(s)".');
      });
    });
  }
  function startStream(st){
    stream = st;
    var v = $("vid"); v.srcObject = st; v.play();
    $("camwrap").style.display = "block";
    // v2: while you are aiming, nothing else on the page is any use -- the mode
    // radios, the hint and the open-camera row are ~160px of screen that push
    // Capture toward the fold. Measured at 390x780 the button cleared the
    // bottom by 8px with them showing, which is no margin at all once a browser
    // puts its own bars on the screen. They come straight back on cancel.
    camChrome(false);
    say(""); listCams();
    if (cvScanOn) liveStart();                                                        // S523
  }
  function camChrome(show){
    var d = show ? "" : "none";
    ["modebar", "hint", "opencamrow"].forEach(function(id){
      var e = $(id); if (e) e.style.display = d;
    });
  }
  function listCams(){
    if (!navigator.mediaDevices.enumerateDevices) return;
    navigator.mediaDevices.enumerateDevices().then(function(ds){
      var cams = ds.filter(function(d){ return d.kind === "videoinput"; });
      if (cams.length < 2) return;
      var sel = $("camsel"); sel.innerHTML = "";
      cams.forEach(function(c,i){ var o = document.createElement("option");
        o.value = c.deviceId; o.textContent = c.label || ("Camera " + (i+1)); sel.appendChild(o); });
      sel.style.display = "inline-block";
      sel.onchange = function(){
        stopStream();
        navigator.mediaDevices.getUserMedia({video:{deviceId:{exact:sel.value}}, audio:false})
          .then(function(st){ stream = st; $("vid").srcObject = st; });
      };
    }).catch(function(){});
  }
  function shoot(){
    var v = $("vid");
    if (!v.videoWidth){ say("Camera still starting — try again in a second."); return; }
    var c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
    if (autoPage && cvScanOn) { autoAddCV(c); return; }                                 // S523: the camera stays open, the smart outline
    if (autoPage) { autoAdd(c.toDataURL("image/jpeg", 0.92)); return; }               // S441: the camera stays open
    loadImage(c.toDataURL("image/jpeg", 0.92)); closeCam();
  }
  function stopStream(){ if (cvScanOn) liveStop();                                                            // S523
    if (stream){ stream.getTracks().forEach(function(t){ t.stop(); }); stream = null; } }
  function closeCam(){
    stopStream();
    $("camwrap").style.display = "none";
    camChrome(true);
    $("opencam").textContent = "\uD83D\uDCF7 Open camera";
  }
  window.addEventListener("pagehide", stopStream);
  window.addEventListener("beforeunload", stopStream);
  if (!camSupported()) $("opencam").style.display = "none";

  // ---------------------------------------------------------------- crop overlay (verbatim v1.2.0)
  function kScale(){ var r = ov.getBoundingClientRect(); return r.width ? ov.width / r.width : 1; }
  function mid(i){ var a = corners[i], b = corners[(i+1)%4]; return [(a[0]+b[0])/2, (a[1]+b[1])/2]; }
  function clampPt(p){ return [Math.max(0,Math.min(ov.width,p[0])), Math.max(0,Math.min(ov.height,p[1]))]; }
  function drawOverlay(){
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
  }
  function evPos(e){ var r = ov.getBoundingClientRect(), t = (e.touches && e.touches[0]) ? e.touches[0] : e;
    return [(t.clientX-r.left)*ov.width/r.width, (t.clientY-r.top)*ov.height/r.height]; }
  function d2(a,b){ return (a[0]-b[0])*(a[0]-b[0]) + (a[1]-b[1])*(a[1]-b[1]); }
  function segD2(p,a,b){ var vx=b[0]-a[0], vy=b[1]-a[1], L=vx*vx+vy*vy;
    if (!L) return d2(p,a);
    var t = Math.max(0,Math.min(1,((p[0]-a[0])*vx + (p[1]-a[1])*vy)/L));
    return d2(p,[a[0]+t*vx, a[1]+t*vy]); }
  function hitTest(p){ var k=kScale(), rc=Math.pow(26*k,2), re=Math.pow(22*k,2), rl=Math.pow(16*k,2), i;
    for (i=0;i<4;i++){ if (d2(p,corners[i])<rc) return {type:"c",i:i}; }
    for (i=0;i<4;i++){ if (d2(p,mid(i))<re) return {type:"e",i:i}; }
    for (i=0;i<4;i++){ if (segD2(p,corners[i],corners[(i+1)%4])<rl) return {type:"e",i:i}; }
    return null; }
  function moveEdge(i,dx,dy){ var a=corners[i], b=corners[(i+1)%4];
    var ex=b[0]-a[0], ey=b[1]-a[1], L=Math.hypot(ex,ey)||1, nx=-ey/L, ny=ex/L, d=dx*nx+dy*ny;
    corners[i]=clampPt([a[0]+nx*d,a[1]+ny*d]); corners[(i+1)%4]=clampPt([b[0]+nx*d,b[1]+ny*d]); }
  function showLoupe(p){ var L=$("loupe"), lc=L.getContext("2d"), z=3.2, s=L.width/z;
    lc.clearRect(0,0,L.width,L.height);
    lc.drawImage(cv, p[0]-s/2, p[1]-s/2, s, s, 0, 0, L.width, L.height);
    lc.strokeStyle="#1f9dff"; lc.lineWidth=1.5; lc.beginPath();
    lc.moveTo(L.width/2-12,L.height/2); lc.lineTo(L.width/2+12,L.height/2);
    lc.moveTo(L.width/2,L.height/2-12); lc.lineTo(L.width/2,L.height/2+12); lc.stroke();
    var rightHalf = p[0] > ov.width/2;
    L.style.right = rightHalf ? "auto" : "8px"; L.style.left = rightHalf ? "8px" : "auto";
    L.style.display = "block"; }
  function hideLoupe(){ $("loupe").style.display = "none"; }
  // S219 -- where is the paper?  Not "what shape is it" (that is what the
  // detector argues with the printing about) but simply: which part of the
  // frame is bright.  Paper is the brightest large thing in a photograph of a
  // bill on a desk, and its bounding box is enough to place a rectangle of a
  // KNOWN shape.  Falls back to null when the answer is not obvious, and the
  // caller then centres the shape instead.
  function contentBox(canvas){
    try {
      var sc = Math.min(1, 320 / Math.max(canvas.width, canvas.height));
      var w = Math.max(24, Math.round(canvas.width * sc)),
          h = Math.max(24, Math.round(canvas.height * sc));
      var c = document.createElement("canvas"); c.width = w; c.height = h;
      var g = c.getContext("2d"); g.drawImage(canvas, 0, 0, w, h);
      var D = g.getImageData(0, 0, w, h).data, i, x, y, v;
      var lum = new Float32Array(w * h), mx = 0, sum = 0;
      for (i = 0; i < w * h; i++) {
        v = 0.3 * D[i*4] + 0.59 * D[i*4+1] + 0.11 * D[i*4+2];
        lum[i] = v; sum += v; if (v > mx) mx = v;
      }
      var mean = sum / (w * h);
      // halfway between the average of the scene and its brightest point: above
      // this is paper, below it is desk. Deliberately crude -- it only has to
      // find WHERE the paper is, not trace its edge.
      var thr = (mean + mx) / 2;
      var x0 = w, y0 = h, x1 = -1, y1 = -1, n = 0;
      for (y = 0; y < h; y++) for (x = 0; x < w; x++) {
        if (lum[y*w+x] >= thr) { n++;
          if (x < x0) x0 = x; if (x > x1) x1 = x;
          if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
      if (n < w * h * 0.03 || x1 <= x0 || y1 <= y0) return null;
      var k = 1 / sc;
      return [x0 * k, y0 * k, (x1 - x0 + 1) * k, (y1 - y0 + 1) * k];
    } catch (e) { return null; }
  }

  // Place a rectangle of aspect `ar` over the paper: same centre, big enough to
  // cover what was found, clamped to the image.  ar of 0 means "leave it alone".
  function fitAspect(ar){
    if (!ar) return;
    var W = ov.width, H = ov.height;
    var box = contentBox(cv);
    var cxp, cyp, w, h;
    if (box) {
      cxp = box[0] + box[2] / 2; cyp = box[1] + box[3] / 2;
      w = box[2]; h = w / ar;
      if (h < box[3]) { h = box[3]; w = h * ar; }   // cover it in both directions
    } else {
      cxp = W / 2; cyp = H / 2; w = W * 0.75; h = w / ar;
      if (h > H * 0.75) { h = H * 0.75; w = h * ar; }
    }
    if (w > W) { w = W; h = w / ar; }
    if (h > H) { h = H; w = h * ar; }
    var L = Math.max(0, Math.min(W - w, cxp - w / 2));
    var T = Math.max(0, Math.min(H - h, cyp - h / 2));
    corners = [[L, T], [L + w, T], [L + w, T + h], [L, T + h]];
    try { localStorage.setItem("scanPresetAR", String(ar)); } catch (e) {}
    drawOverlay();
  }

  // exposed for the same reason autoDetect is: so a test can assert where the
  // outline actually lands, instead of a human squinting at it.
  window.__scannerFit = function(ar){ fitAspect(ar); return corners; };
  window.__scannerContentBox = function(){ return contentBox(cv); };
  window.__scannerCorners = function(){ return corners; };

  function resetCorners(){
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
    corners=[[mx,my],[ov.width-mx,my],[ov.width-mx,ov.height-my],[mx,ov.height-my]]; drawOverlay(); }
  function down(e){ var p=evPos(e); drag=hitTest(p);
    if (drag){ last=p; e.preventDefault(); drawOverlay(); showLoupe(p); } }
  function move(e){ if (!drag) return; e.preventDefault(); var p=evPos(e);
    if (drag.type==="c"){ corners[drag.i]=clampPt(p); } else { moveEdge(drag.i, p[0]-last[0], p[1]-last[1]); }
    last=p; drawOverlay(); showLoupe(p); }
  function up(){ if (drag){ drag=null; hideLoupe(); drawOverlay(); } }
  // S219: the preset row. Remembering the last one used matters more than it
  // looks -- reception scans a run of bills at a time, and choosing the same
  // shape twenty times is the kind of small friction that gets a tool dropped.
  Array.prototype.forEach.call(document.querySelectorAll("#presetrow .preset"), function(btn){
    btn.addEventListener("click", function(){
      var ar = parseFloat(this.getAttribute("data-ar")) || 0;
      if (!ar) { try { localStorage.removeItem("scanPresetAR"); } catch (e) {} return; }
      fitAspect(ar);
      say("Outline snapped to " + (this.textContent || "the page") + " \u2014 drag a corner if it needs nudging.");
    });
  });
  ov.addEventListener("mousedown",down); ov.addEventListener("mousemove",move); addEventListener("mouseup",up);
  ov.addEventListener("touchstart",down,{passive:false}); ov.addEventListener("touchmove",move,{passive:false});
  ov.addEventListener("touchend",up); ov.addEventListener("touchcancel",up);

  // ---------------------------------------------------------------- image enhance (A-D18)
  // Flatten uneven lighting/shadows (common in phone bill photos) via integral-image
  // local-mean normalization, then a global contrast stretch. Preserves grays (stamps,
  // handwriting) far better than a global-only stretch -> cleaner OCR input.
  function enhanceGray(D, W, H){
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
      p=i*4; D[p]=D[p+1]=D[p+2]=g2; } }

  // ---------------------------------------------------------------- warp (verbatim v1.2.0)
  function warp(){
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
  }
  // whole-image, no perspective correction (for already-clean photos)
  function wholeImage(){
    var out=document.createElement("canvas"); out.width=cv.width; out.height=cv.height;
    out.getContext("2d").drawImage(cv,0,0);
    if ($("bw").checked){
      var oc=out.getContext("2d"), od=oc.getImageData(0,0,out.width,out.height);
      enhanceGray(od.data, out.width, out.height);
      oc.putImageData(od,0,0);
    }
    return out;
  }

  // ---------------------------------------------------------------- pages
  function addCaptured(canvas){
    pages.push(canvas.toDataURL("image/jpeg", 0.85));
    renderPages(); resetShot();
    if (mode === "idcard"){
      idStep = pages.length >= 1 ? 1 : 0;
      if (pages.length >= 2){ idStep = 1; }
      refreshHint();
    }
    updateSaveBar();
  }
  function addPage(){ if (cvScanOn && adjustIdx >= 0) { adjustDone(); return; } if (staleS559()) { stageCloseS559(); return; } addCaptured(warp()); }   // S523; S559
  function addWhole(){ if (cvScanOn && adjustIdx >= 0) { corners = [[0,0],[ov.width,0],[ov.width,ov.height],[0,ov.height]]; adjustDone(); return; }
    if (staleS559()) { stageCloseS559(); return; }                                                                      // S559
    addCaptured(wholeImage()); }

  function renderPages(){
    var box = $("pages"); box.innerHTML = "";
    pages.forEach(function(du, i){
      var wrap = document.createElement("span");
      wrap.style.cssText = "position:relative;display:inline-block;margin:3px";
      var t = document.createElement("img"); t.src = du;
      t.style.cssText = "height:90px;border:1px solid #999;display:block";
      var lbl = document.createElement("span");
      lbl.textContent = (mode === "idcard" ? (i===0?"Front":i===1?"Back":("Pg "+(i+1))) : ("Pg "+(i+1)));
      lbl.style.cssText = "position:absolute;left:2px;bottom:2px;background:rgba(0,0,0,.6);color:#fff;font-size:11px;padding:0 4px;border-radius:3px";
      var x = document.createElement("button"); x.type="button"; x.textContent="\u2715";
      x.title = "Delete this page";
      x.style.cssText = "position:absolute;top:-8px;right:-8px;width:22px;height:22px;border-radius:11px;border:none;background:#c0392b;color:#fff;cursor:pointer;line-height:1";
      x.onclick = function(){ pages.splice(i,1); retakeIdx = -1; if (cvScanOn) dropSrc(i);                           // S523
        blurS618 = {slot: null, n: 0}; if (blurKeptS618 === i) blurKeptS618 = -1; else if (blurKeptS618 > i) blurKeptS618--;   // S618
        if (mode==="idcard"){ idStep = pages.length>=2?1:pages.length; }
        renderPages(); refreshHint(); updateSaveBar(); };
      wrap.appendChild(t); wrap.appendChild(lbl); wrap.appendChild(x);
      if (autoPage) {                                                                     // S441: a small Retake per page
        var rt = document.createElement("button"); rt.type = "button"; rt.textContent = (retakeIdx === i) ? "\u25CF agli photo" : "Retake";
        rt.style.cssText = "display:block;width:100%;min-height:30px;margin-top:3px;padding:2px 4px;font-size:12px;border:1px solid #9ab;border-radius:5px;background:" + (retakeIdx === i ? "#ffe08a" : "#eef2f8") + ";color:#1f3864";
        rt.onclick = function(){ retakeIdx = (retakeIdx === i) ? -1 : i; renderPages();
          if (retakeIdx >= 0) { say("Agli photo page " + (i + 1) + " ki jagah lagegi."); if (!stream) openCam(); } else { say(""); } };
        wrap.appendChild(rt);
        if (cvScanOn && cvReady && pageSrc[i]) {                                                              // S523: Adjust
          var aj = document.createElement("button"); aj.type = "button"; aj.textContent = (adjustIdx === i) ? "\u270E adjust ho raha" : "Adjust";
          aj.style.cssText = rt.style.cssText.replace(/background:[^;]*/, "background:" + (adjustIdx === i ? "#ffe08a" : "#eef2f8"));
          aj.onclick = function(){ if (adjustIdx === i) { adjustIdx = -1; $("stage").style.display = "none"; $("addpage").textContent = "\u2714 Add this page"; renderPages(); say(""); } else { adjustOpen(i); } };
          wrap.appendChild(aj);
        }
      }
      box.appendChild(wrap);
    });
  }

  function resetShot(){ $("stage").style.display = "none"; $("cam").value = "";
    if (cvScanOn && adjustIdx >= 0) { adjustIdx = -1; adjustImg = null; $("addpage").textContent = "\u2714 Add this page"; renderPages(); }   // S523
    // continue a multi-file import if more were queued
    if (importQueue.length) setTimeout(loadNextImport, 150); }

  // ---------------------------------------------------------------- save bar
  function updateSaveBar(){
    var ready = pages.length > 0 && (mode !== "idcard" || pages.length >= 2);
    $("savebar").style.display = pages.length ? "block" : "none";
    $("savebtn").disabled = !ready;
    $("fname").value = defaultName();
    $("savebtn").textContent = (mode === "batch") ? "\uD83D\uDCBE Save this file" : "\uD83D\uDCBE Save";
    if (autoPage) {                                                                       // S441
      var cs = $("camsave"); if (cs) { cs.style.display = pages.length ? "block" : "none";
        cs.textContent = "\uD83D\uDCBE Save (" + pages.length + " page)"; }
      if (pages.length) $("savebtn").textContent = "\uD83D\uDCBE Save (" + pages.length + " page)";
    }
  }

  // ---------------------------------------------------------------- compose ID card (2-up, one A4 page)
  function composeIdCard(cb){
    var page = document.createElement("canvas"); page.width = 1240; page.height = 1754; // ~A4 @150dpi
    var pc = page.getContext("2d"); pc.fillStyle = "#fff"; pc.fillRect(0,0,page.width,page.height);
    var slots = [[0.06,0.06,0.88,0.42],[0.06,0.52,0.88,0.42]]; // x,y,w,h as fractions (top / bottom)
    var loaded = 0, imgs = [];
    var take = Math.min(2, pages.length);
    for (var i=0;i<take;i++){
      (function(idx){
        var im = new Image();
        im.onload = function(){ imgs[idx] = im; if (++loaded === take) paint(); };
        im.onerror = function(){ if (++loaded === take) paint(); };
        im.src = pages[idx];
      })(i);
    }
    function paint(){
      for (var i=0;i<take;i++){
        var im = imgs[i]; if (!im) continue;
        var s = slots[i], bx = s[0]*page.width, by = s[1]*page.height, bw = s[2]*page.width, bh = s[3]*page.height;
        var r = Math.min(bw/im.width, bh/im.height), w = im.width*r, h = im.height*r;
        pc.drawImage(im, bx+(bw-w)/2, by+(bh-h)/2, w, h);
      }
      cb(page.toDataURL("image/jpeg", 0.9));
    }
  }

  // ---------------------------------------------------------------- PDF assembly
  function pagesToBlob(pageList, cb){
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
  }

  // ---------------------------------------------------------------- upload
  function upload(blob, filename){
    var fd = new FormData();
    Object.keys(CFG.uploadFields).forEach(function(k){ fd.append(k, CFG.uploadFields[k]); });
    fd.append(CFG.fileField, blob, filename);
    say("Uploading\u2026");
    return fetch(CFG.uploadUrl, {method:"POST", body:fd}).then(function(r){
      if (!r.ok) throw new Error("HTTP " + r.status);
      return true;
    });
  }
  function cleanName(v, ext){
    v = (v || defaultName()).trim().replace(/[\\/:*?"<>|]+/g, "_").replace(/\s+/g, "_");
    if (!v) v = defaultName();
    if (v.toLowerCase().slice(-(ext.length+1)) !== ("." + ext)) v = v + "." + ext;
    return v;
  }

  // ---------------------------------------------------------------- save actions
  function doSave(){
    if (!pages.length) return;
    if (inlineStamp && mode === "doc") { if (cvScanOn && adjustIdx >= 0) adjustDone();                                 // S559: the adjustment first
      enqueue(pages.slice()); pages = []; retakeIdx = -1; if (cvScanOn) clearSrc(); stageCloseS559(); renderPages(); updateSaveBar(); return; }   // S441; S523; S559: the stage closes
    $("savebtn").disabled = true;
    var assemble = function(list){
      pagesToBlob(list, function(blob, ext, note){
        var fname = cleanName($("fname").value, ext);
        upload(blob, fname).then(function(){
          if (mode === "batch"){
            savedCount++; batchSeq++;
            addBatchRow(fname);
            pages = []; renderPages(); updateSaveBar();
            say(note + "Saved \u2713 — ready for the next.");
          } else {
            say(note + "Saved \u2713");
            window.location = CFG.backUrl;
          }
        }).catch(function(err){ say("Upload failed (" + err.message + ")"); $("savebtn").disabled = false; });
      });
    };
    if (mode === "idcard"){ composeIdCard(function(du){ assemble([du]); }); }
    else { assemble(pages.slice()); }
  }
  function addBatchRow(fname){
    var box = $("batchlist"); box.style.display = "block";
    if (!box.dataset.init){ box.dataset.init = "1";
      box.innerHTML = "<b>Saved this session:</b>"; }
    var d = document.createElement("div"); d.className = "muted";
    d.textContent = "\u2713 " + fname; box.appendChild(d);
  }

  /* ======================= S441: AUTO PAGE, THE UPLOAD QUEUE, THE STAMP ========
     Nothing below runs unless the host sets autoPage / inlineStamp / retryUpload /
     directFile. */
  var retakeIdx = -1, upq = [], upBusy = false, upSeq = 0;
  // S559 (one paper, two stamps): on the intake (smart outline + auto page) the stage is only an Adjust stage; with no page under it, a leftover
  var lastQS559 = null, adjGenS559 = 0;                                                                 // S559_FIX1 C1: the Adjust image's generation
  function staleS559(){ return cvScanOn && autoPage && adjustIdx < 0; }
  function stageCloseS559(){ $("stage").style.display = "none"; $("addpage").textContent = "\u2714 Add this page"; adjustIdx = -1; adjustImg = null; adjGenS559++; }
  if (inlineStamp) window.__scannerS559 = {version: "S559.1"};
  function autoAdd(src){
    var img = new Image();
    img.onload = function(){
      var s = Math.min(1, 1400 / Math.max(img.width, img.height));
      cv.width = ov.width = Math.round(img.width * s);
      cv.height = ov.height = Math.round(img.height * s);
      ctx.drawImage(img, 0, 0, cv.width, cv.height); srcImg = img;
      var found = autoDetect(cv);
      if (found && partOfBill(cv, found)) found = null;                       // S1793: a part of the bill, not the paper: the whole photo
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
  }
  function token(){ var a = new Uint8Array(12); (window.crypto || {getRandomValues: function(x){ for (var i=0;i<x.length;i++) x[i]=Math.floor(Math.random()*256); return x; }}).getRandomValues(a);
    return Array.prototype.map.call(a, function(b){ return ("0" + b.toString(16)).slice(-2); }).join(""); }
  function hhmm(){ var d = new Date(); return String(d.getHours()).padStart(2,"0") + ":" + String(d.getMinutes()).padStart(2,"0"); }
  function enqueue(list){
    var kS559 = list.length + ":" + list.join("|"), tS559 = Date.now();                                // S559: the same pages twice within 10 s: once
    if (lastQS559 && lastQS559.k === kS559 && tS559 - lastQS559.t < 10000) return;
    lastQS559 = {k: kS559, t: tS559};
    var it = {n: ++upSeq, thumb: list[0], pages: list.length, tok: token(), status: "wait", tries: 0, at: hhmm(),
              fields: Object.assign({}, CFG.uploadFields)};                                   // S531: the fields as they stood at Save
    if (blurKeptS618 >= 0 && blurKeptS618 < list.length) it.fields.blur_kept = "1";      // S618: a page kept after two blur refusals
    blurKeptS618 = -1; blurS618 = {slot: null, n: 0}; blurBoxS618(false);
    upq.unshift(it); renderStamps();
    pagesToBlob(list, function(blob, ext){ it.blob = blob; it.fname = cleanName(defaultName() + "_" + it.n, ext); pump(); });
  }
  function enqueueFile(f){
    var it = {n: ++upSeq, thumb: (/^image\//.test(f.type) ? URL.createObjectURL(f) : ""), pages: 0, tok: token(), status: "wait", tries: 0, at: hhmm(),
              blob: f, fname: f.name || ("bill_" + today() + ".pdf"), fields: Object.assign({}, CFG.uploadFields)};   // S531
    upq.unshift(it); renderStamps(); pump();
  }
  var DELAYS = [0, 1500, 3000, 5000, 8000, 12000, 20000];
  function sendOnce(it){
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
  }
  function attempt(it){
    var tries = retryUp ? DELAYS.length : 1;
    return new Promise(function(res, rej){
      (function go(k){
        setTimeout(function(){
          it.tries = k + 1; renderStamps();
          sendOnce(it).then(res, function(e){ if (e && e.final || k + 1 >= tries) rej(e); else go(k + 1); });
        }, retryUp ? DELAYS[k] : 0);
      })(0);
    });
  }
  function pump(){
    if (upBusy) return;
    var it = null;
    for (var i = upq.length - 1; i >= 0; i--) { if (upq[i].status === "wait" && upq[i].blob) { it = upq[i]; break; } }
    if (!it) return;
    upBusy = true; it.status = "up"; renderStamps();
    attempt(it).then(function(j){
      it.status = "ok"; it.stamp = j.stamp || ""; it.id = j.id; it.dup = j.first_stamp || ""; it.dupLine = j.first_line || ""; it.by = j.by || "";
      upBusy = false; renderStamps(); pump(); watch(it);
    }, function(e){
      it.status = "fail"; it.err = (e && e.message) || "error"; upBusy = false; renderStamps(); pump();
    });
  }
  function watch(it){                       // the OCR's duplicate verdict, as the stamp slip always asked; never a question
    if (!CFG.slipJsonUrl || !it.id || it.dup) return;
    var n = 0, t = setInterval(function(){
      n++; if (n > 12) { clearInterval(t); return; }
      fetch(CFG.slipJsonUrl.replace("{id}", it.id), {cache: "no-store"}).then(function(r){ return r.json(); }).then(function(j){
        if (j && j.first_stamp) { it.dup = j.first_stamp; it.dupLine = j.first_line || ""; clearInterval(t); renderStamps(); }
        else if (j && j.ocr_status && j.ocr_status !== "reading") { clearInterval(t); }
      }).catch(function(){});
    }, 3000);
  }
  function retryItem(n){ upq.forEach(function(it){ if (it.n === n && it.status === "fail") { it.status = "wait"; it.tries = 0; } }); renderStamps(); pump(); }
  window.addEventListener("online", function(){ upq.forEach(function(it){ if (it.status === "fail") { it.status = "wait"; it.tries = 0; } }); pump(); });
  function renderStamps(){
    var box = $("stampbox"); if (!box) return;
    var h = "", first = true;
    upq.slice(0, 8).forEach(function(it){
      var th = it.thumb ? '<img src="' + it.thumb + '" style="width:54px;height:70px;object-fit:cover;border:1px solid #aaa;border-radius:5px;flex:0 0 54px">'
                        : '<div style="width:54px;height:70px;border:1px solid #aaa;border-radius:5px;flex:0 0 54px;display:flex;align-items:center;justify-content:center;font-size:26px">📄</div>';
      var meta = it.at + (it.pages ? " · " + it.pages + " page" : " · file") + (it.by ? " · " + esc(it.by) : "");
      var body;
      if (it.status === "ok" && it.dup) {
        body = '<div style="color:#b23b3b;font-weight:700">Yeh bill pehle se scan hai</div>' + (it.dupLine ? '<div style="font-weight:700">' + esc(it.dupLine) + '</div>' : '') +
               '<div style="font-size:' + (first ? 48 : 26) + 'px;font-weight:800;color:#1f3864;letter-spacing:2px;line-height:1.15">' + esc(it.dup) + '</div><div style="font-weight:700">us kaagaz par yahi number likho</div>' +
               '<div style="margin-top:4px;color:#7a5b00">Doosra bill daalna tha? Photo galat chuni gayi &mdash; us bill ki photo dobara daalo.</div><div class=muted>' + meta + '</div>';
      } else if (it.status === "ok") {
        body = '<div style="font-size:' + (first ? 56 : 26) + 'px;font-weight:800;color:#1f3864;letter-spacing:2px;line-height:1.1">' + esc(it.stamp || "✓") + '</div>' +
               (first ? '<div style="font-weight:700;color:#2e6b34">kaagaz par likho</div>' : '') + '<div class=muted>' + meta + '</div>';
      } else if (it.status === "fail") {
        body = '<div style="color:#b23b3b;font-weight:700">Upload nahi hua — net dekho</div><div class=muted>' + meta + '</div>' +
               '<button type=button class=btn data-retry="' + it.n + '" style="margin-top:4px">🔁 Dobara bhejo</button>';
      } else {
        body = '<div style="font-weight:700;color:#7a5b00">Bhej rahe hain…' + (it.tries > 1 ? ' (koshish ' + it.tries + ')' : '') + '</div><div class=muted>' + meta + '</div>';
      }
      h += '<div style="display:flex;gap:10px;align-items:center;padding:8px;margin:0 0 8px;border-radius:8px;' +
           (it.status === "ok" && !it.dup ? (first ? "background:#e4f2e6;border:2px solid #2e7d5b" : "background:#f3f8f3;border:1px solid #cfe3d2")
            : it.status === "fail" || it.dup ? "background:#fdecea;border:2px solid #b23b3b" : "background:#fff8e1;border:1px solid #e0c46a") + '">' + th + '<div>' + body + '</div></div>';
      if (it.status === "ok") first = false;
    });
    box.innerHTML = h;
    Array.prototype.forEach.call(box.querySelectorAll("[data-retry]"), function(b){ b.onclick = function(){ retryItem(parseInt(b.getAttribute("data-retry"), 10)); }; });
  }
  if (autoPage) { var st441 = document.createElement("style");
    st441.textContent = "#scanroot #vid{max-height:45vh}#scanroot #pages{display:flex;flex-wrap:wrap;gap:4px}"; document.head.appendChild(st441); }
  if (autoPage && $("camsave")) $("camsave").addEventListener("click", doSave);
  if (directFile && $("directfile")) $("directfile").addEventListener("change", function(e){
    var f = (e.target.files || [])[0]; if (!f) return;
    if (inlineStamp) { enqueueFile(f); } else { $("savebtn").disabled = true; upload(f, f.name).then(function(){ window.location = CFG.backUrl; }, function(err){ say("Upload failed (" + err.message + ")"); }); }
    e.target.value = "";
  });
  window.addEventListener("beforeunload", function(e){
    if (upq.some(function(it){ return it.status === "wait" || it.status === "up"; })) { e.preventDefault(); e.returnValue = ""; }
  });
  /* ======================= end S441 ======================================= */
  /* ======================= S523: THE SMART OUTLINE (OpenCV.js), OPT-IN ==========
     Nothing below runs unless the host sets cvScan:true AND cvUrl. Only the bill
     intake does (behind the owner's switch scan.cv on /scanapp/admin); the asset
     pages, Casepack and the five finance scan surfaces never set it, so for them
     this file behaves exactly as before, byte for byte in effect.

     WHY (F-842, measured on the 11-Oct backup): the light outline finder above
     found no outline on 33 of the last 40 real scans -- the whole photo, desk and
     all, went into the PDF -- and every photo was shrunk to 1400 px before it was
     looked at, so no PDF ever carried the camera's resolution.

     WHAT THIS DOES, when the library has arrived on this phone:
       * the camera is asked for 8 MP instead of 2.7 MP (openCam);
       * a live outline is drawn on the camera preview while aiming;
       * each capture is read at full size: the paper found as a true four-cornered
         shape (edges, then a brightness fallback), straightened by perspective,
         kept up to 2400 px on its long side, the B&W flattening done the same way
         as enhanceGray but in the library (fast at this size);
       * the original photo of every page is kept until Save, so a page can be
         ADJUSTED: the existing corner handles open on it, "Theek hai" re-warps;
       * a phone that cannot carry it (deviceMemory < 2 GB, Data Saver on, or the
         download never arrives) keeps the path above unchanged -- autoAddCV hands
         straight to autoAdd.
     The library is served by our own app (cvUrl), cached once per phone. */
  var CV = null, cvReady = false, cvWhy = "", pageSrc = [], pageCorners = [], adjustIdx = -1, adjustImg = null, adjustScale = 1;
  var CV_MAX_IN = 3300, CV_MAX_OUT = 2400, CV_DETECT = 640, CV_LIVE = 360;
  window.__scannerS523 = {version: "S523.1", on: cvScanOn, ready: function(){ return cvReady; }, why: function(){ return cvWhy; }};
  function cvLoad(){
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
  }
  function cvReadyNow(){
    if (cvReady) return;
    if (!(window.cv && window.cv.Mat)) { cvWhy = "init"; return; }
    CV = window.cv; cvReady = true; cvWhy = "";
    renderPages();
    if (stream) liveStart();
    var h = $("hint"); if (h && autoPage) h.textContent = "Har photo ek page hai — kaagaz ka outline khud banega; bill ke saare page kheencho, phir Save.";
  }
  function orderQuad(pts){                     // TL, TR, BR, BL by sum / difference
    var s = pts.slice().sort(function(a, b){ return (a[0] + a[1]) - (b[0] + b[1]); });
    var tl = s[0], br = s[3];
    var d = pts.slice().sort(function(a, b){ return (a[0] - a[1]) - (b[0] - b[1]); });
    var bl = d[0], tr = d[3];
    return [tl, tr, br, bl];
  }
  function quadOK(q, w, h){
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
  }
  function brightInside(gray, q, w, h){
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
  }
  function boxOnPaper(gray, q, w, h){
    /* S1793 (F-2572): a box PRINTED on the bill is not the bill. Where two sides or more have the same ground just outside as just inside
       (the paper goes on beyond the line), the outline is such a box. */
    var V = gray.data, d = Math.max(5, Math.round(0.035 * Math.min(w, h))), same = 0;
    var cx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, cy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
    var ground = function(z){ z.sort(function(m, n){ return m - n; }); return z[Math.floor(z.length * 0.7)]; };
    for (var s = 0; s < 4; s++) {
      var a = q[s], b = q[(s + 1) % 4], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L, ins = [], out = [];
      if ((cx - a[0]) * nx + (cy - a[1]) * ny < 0) { nx = -nx; ny = -ny; }
      for (var i = 0; i <= 40; i++) for (var t = 2; t <= d; t++) {
        var f = 0.06 + 0.88 * i / 40, px = a[0] + dx * f, py = a[1] + dy * f;
        var x = Math.round(px + nx * t), y = Math.round(py + ny * t); if (x >= 0 && y >= 0 && x < w && y < h) ins.push(V[y * w + x]);
        x = Math.round(px - nx * t); y = Math.round(py - ny * t); if (x >= 0 && y >= 0 && x < w && y < h) out.push(V[y * w + x]);
      }
      if (out.length >= 82 && ins.length >= 82 && Math.abs(ground(ins) - ground(out)) < 12) same++;
    }
    return same >= 2;
  }
  function quadFromContours(cs, w, h, eps, gray){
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
        if (quadOK(q, w, h) && !(gray && boxOnPaper(gray, q, w, h))) cands.push({q: q, a: a, b: gray ? brightInside(gray, q, w, h) : 0});
      }
      ap.delete();
    }
    if (!cands.length) return null;
    var lit = cands.filter(function(c){ return c.b >= 12; });        // clearly brighter inside: a paper on a desk
    var pool = lit.length ? lit : cands;
    pool.sort(function(x, y){ return (y.a - x.a); });
    return pool[0].q;
  }
  function cvFindQuad(canvas, maxSide){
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
  }
  /* ---- S545 (F-890): the paper found by its colour, and the page turned upright -------------------------
     Steps 1 and 2 above refuse a bill that a hand holds (the fingers break its outline into 5-10 corners) or
     that touches the frame. Step 3: paper is bright and has almost no colour; skin, wood, trays have colour,
     keyboards are dark. The largest such region that carries print (a blank wall never does), its hull, and four
     corners that keep at least 97 % of it -- else a box round it. */
  var CV_PAPER_SAT = 70;
  function quadFromPaper(src, w, h){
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
  }
  function edgesSharp(vm, q, w, h){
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
  }
  function otsuRange(hist, lo, hi){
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
  }
  function paperQuadOK(q, w, h){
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
  }
  function cvUpright(page){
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
  }
  window.__scannerS545 = {version: "S545.1", paper: function(canvas){ var s = null; try { s = CV.imread(canvas); return quadFromPaper(s, canvas.width, canvas.height); } finally { if (s) s.delete(); } },
                          upright: function(c){ return cvUpright(c); }};
  /* ---- end S545 ---------------------------------------------------------------------------------------- */
  function cvWarp(canvas, q, bw){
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
  }
  function fullCanvas(img){
    var s = Math.min(1, CV_MAX_IN / Math.max(img.width, img.height));
    var c = document.createElement("canvas"); c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    return c;
  }
  /* ---- S618 (22-Oct-2026): a badly blurred photo is stopped on the phone -- the OpenCV path only -------------------------------------
     The sharpness of the page as it will be saved: the variance of a 3x3 Laplacian on the page shrunk to 600 px on its long side. Below
     CFG.blurMin (the owner's setting scan.blur_min, sent by the intake; absent or 0 = no check) the page is not added and the phone says
     "Photo saaf nahi -- phir se lijiye" with Retake. Never a dead end: after two refusals in a row of the same page slot (reset by a kept
     page, Save or a delete) the third photo is kept and its upload carries blur_kept=1 (the server lists it). Not in autoAdd (the library
     is not there), not in adjustDone (the person placed the corners), not for PDF / file (uploaded as it is). */
  var blurS618 = {slot: null, n: 0}, blurKeptS618 = -1, blurForceS618 = false;
  function sharpS618(page){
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
  }
  function blurBoxS618(on){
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
  }
  function blurRefuseS618(page){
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
  }
  window.__scannerS618 = {version: "S618.1", sharp: function(c){ return cvReady ? sharpS618(c) : -1; }, arOK: function(w, h){ return arOK(w, h); },
                          state: function(){ return {slot: blurS618.slot, n: blurS618.n, kept: blurKeptS618, pages: pages.length, retake: retakeIdx}; }};
  /* ---- end S618 ---------------------------------------------------------------------------------------- */
  function autoAddCV(src){
    /* src: a canvas (from the camera) or an image URL (a chosen photo). */
    if (!cvReady) {                                                   // the library is not here: the S441 path, unchanged
      autoAdd(typeof src === "string" ? src : src.toDataURL("image/jpeg", 0.92)); return;
    }
    var go = function(full){
      var q = cvFindQuad(full), du, n, whole = false;
      if (!q) {
        // the light finder as the second opinion, on a 1400-px copy, as autoAdd does
        var s = Math.min(1, 1400 / Math.max(full.width, full.height));
        var c2 = document.createElement("canvas"); c2.width = Math.round(full.width * s); c2.height = Math.round(full.height * s);
        c2.getContext("2d").drawImage(full, 0, 0, c2.width, c2.height);
        var f2 = autoDetect(c2);
        if (f2 && !partOfBill(c2, f2)) q = f2.map(function(p){ return [p[0] / s, p[1] / s]; });
      }
      if (!q) { q = [[0, 0], [full.width, 0], [full.width, full.height], [0, full.height]]; whole = true; }
      var pgS618 = null;
      try { pgS618 = cvUpright(cvWarp(full, q, $("bw").checked)); du = pgS618.toDataURL("image/jpeg", 0.88); }     // S545: a sideways bill turned upright
      catch (e) { autoAdd(full.toDataURL("image/jpeg", 0.92)); return; }
      if (blurRefuseS618(pgS618)) return;                                               // S618: a badly blurred photo is not added
      var orig = full.toDataURL("image/jpeg", 0.92);
      if (retakeIdx >= 0 && retakeIdx < pages.length) { pages[retakeIdx] = du; pageSrc[retakeIdx] = orig; pageCorners[retakeIdx] = q; n = retakeIdx + 1; retakeIdx = -1; }
      else { pages.push(du); pageSrc.push(orig); pageCorners.push(q); n = pages.length; }
      renderPages(); updateSaveBar();
      if (blurForceS618) { blurKeptS618 = n - 1; blurForceS618 = false; } else if (blurKeptS618 === n - 1) { blurKeptS618 = -1; }   // S618
      say("Page " + n + " ✓" + (whole ? " (poori photo — Adjust se kaato)" : ""));
      if (importQueue.length) setTimeout(loadNextImport, 60); else $("cam").value = "";
    };
    if (typeof src === "string") {
      var img = new Image();
      img.onload = function(){ go(fullCanvas(img)); };
      img.onerror = function(){ say("Could not read that image."); if (importQueue.length) setTimeout(loadNextImport, 60); };
      img.src = src;
    } else { go(fullCanvas(src)); }
  }
  function dropSrc(i){ pageSrc.splice(i, 1); pageCorners.splice(i, 1); adjGenS559++;                    // S563: a late Adjust picture of a deleted page is ignored
    if (adjustIdx === i) adjustIdx = -1;
    else if (adjustIdx > i) { adjustIdx--; $("addpage").textContent = "\u2714 Theek hai \u2014 page " + (adjustIdx + 1); }   // S523; S559_FIX1 C2; S563: the stage names the page now adjusted
  }
  function clearSrc(){ pageSrc = []; pageCorners = []; adjustIdx = -1; adjustImg = null; adjGenS559++; }   // S523; S559_FIX1 C1
  function adjustOpen(i){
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
  }
  function adjustDone(){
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
  }
  // ---- the live outline on the camera preview
  var liveT = null, liveC = null, liveBusy = false;
  function liveStart(){
    if (!cvScanOn || !cvReady || liveT) return;
    var wrap = $("camwrap"), v = $("vid"); if (!wrap || !v) return;
    wrap.style.position = "relative";
    if (!liveC) { liveC = document.createElement("canvas"); liveC.id = "livov";
      liveC.style.cssText = "position:absolute;pointer-events:none;left:0;top:0"; wrap.appendChild(liveC); }
    liveC.style.display = "block";
    liveT = setInterval(liveTick, 300);
  }
  function liveStop(){ if (liveT) { clearInterval(liveT); liveT = null; } if (liveC) { liveC.style.display = "none"; } }
  function liveTick(){
    if (liveBusy || !stream) return;
    var v = $("vid"); if (!v || !v.videoWidth) return;
    liveBusy = true;
    try {
      var r = v.getBoundingClientRect(), wr = $("camwrap").getBoundingClientRect();
      liveC.style.left = (r.left - wr.left) + "px"; liveC.style.top = (r.top - wr.top) + "px";
      liveC.style.width = r.width + "px"; liveC.style.height = r.height + "px";
      if (liveC.width !== Math.round(r.width) || liveC.height !== Math.round(r.height)) { liveC.width = Math.round(r.width); liveC.height = Math.round(r.height); }
      var sc = Math.min(1, CV_LIVE / Math.max(v.videoWidth, v.videoHeight));
      var c = document.createElement("canvas"); c.width = Math.round(v.videoWidth * sc); c.height = Math.round(v.videoHeight * sc);
      c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
      var q = cvFindQuad(c, CV_LIVE);
      var g = liveC.getContext("2d"); g.clearRect(0, 0, liveC.width, liveC.height);
      if (q) {
        // object-fit:contain -- the frame sits centred inside the element
        var fit = Math.min(r.width / v.videoWidth, r.height / v.videoHeight);
        var ox = (r.width - v.videoWidth * fit) / 2, oy = (r.height - v.videoHeight * fit) / 2, f = fit / sc;
        g.strokeStyle = "#2ecc71"; g.lineWidth = 3; g.beginPath();
        for (var i = 0; i < 5; i++) { var p = q[i % 4]; var x = ox + p[0] * f, y = oy + p[1] * f; if (i) g.lineTo(x, y); else g.moveTo(x, y); }
        g.stroke();
      }
    } catch (e) {}
    liveBusy = false;
  }
  window.__scannerCV = {find: function(canvas, max){ return cvFindQuad(canvas, max); }, warp: function(canvas, q, bw){ return cvWarp(canvas, q, bw); },
                        pages: function(){ return pages.slice(); }, corners: function(){ return pageCorners.slice(); }, add: autoAddCV,
                        adjustOpen: adjustOpen, adjustDone: adjustDone, state: function(){ return {ready: cvReady, why: cvWhy, on: cvScanOn, adjust: adjustIdx}; }};
  cvLoad();
  /* ======================= end S523 ======================================= */

  // ---------------------------------------------------------------- wire buttons
  $("opencam").addEventListener("click", openCam);
  $("shootbtn").addEventListener("click", shoot);
  $("cancelcam").addEventListener("click", closeCam);
  $("addpage").addEventListener("click", addPage);
  $("addwhole").addEventListener("click", addWhole);
  $("resetcorners").addEventListener("click", resetCorners);
  $("retake").addEventListener("click", resetShot);
  $("savebtn").addEventListener("click", doSave);

  refreshHint(); updateSaveBar();
})();
