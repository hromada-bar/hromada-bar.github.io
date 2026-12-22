/* Minimal reading progress indicator for article pages (strict CSP safe) */
(function () {
    'use strict';

    var bar = document.getElementById('reading-progress');
    var body = document.getElementById('article-content');
    if (!bar || !body) return;

    function update() {
        var top = window.scrollY || window.pageYOffset;
        var height = document.documentElement.scrollHeight - window.innerHeight;
        var pct = height > 0 ? Math.min(100, Math.max(0, (top / height) * 100)) : 0;
        bar.style.width = pct + '%';
    }

    window.addEventListener('scroll', update, { passive: true });
    update();
})();
