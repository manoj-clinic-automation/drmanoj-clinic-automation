<?php
/*
 * Plugin Name: S1307 - WhatsApp chat widget picture from this site
 * Description: The WhatsApp chat widget (api-wa.co, widget aaauuj) carries its brand picture from drmanojagarwal.in, a domain that is not being renewed (D422). This points that picture (and any other image under drmanojagarwal.in/wp-content/uploads/) to the same file on drmanojagarwal.com. Kit S1307_WEBSITE_WA_BRAND_IMG, session S697, 14-Dec-2026. To undo: delete this one file.
 */
if (!defined('ABSPATH')) {
    exit;
}
function s1307_wa_brand_img_script() {
    if (is_admin()) {
        return;
    }
    ?>
<script id="s1307-wa-brand-img">(function(){var O="https://drmanojagarwal.in/wp-content/uploads/",N="https://drmanojagarwal.com/wp-content/uploads/";function g(i){var s=i&&i.getAttribute&&i.getAttribute("src");if(s&&s.indexOf(O)===0){i.setAttribute("src",N+s.slice(O.length));}}function f(r){if(!r||!r.querySelectorAll)return;if(r.tagName==="IMG"){g(r);return;}var l=r.querySelectorAll("img");for(var i=0;i<l.length;i++){g(l[i]);}}f(document);if(window.MutationObserver){new MutationObserver(function(ms){for(var j=0;j<ms.length;j++){var m=ms[j];if(m.type==="attributes"){if(m.target.tagName==="IMG"){g(m.target);}continue;}var a=m.addedNodes;for(var k=0;k<a.length;k++){if(a[k].nodeType===1){f(a[k]);}}}}).observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:["src"]});}})();</script>
    <?php
}
add_action('wp_footer', 's1307_wa_brand_img_script', 99);
