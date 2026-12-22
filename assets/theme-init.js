/* Sets saved/preferred theme before paint — kept external for strict CSP (no inline scripts) */
(function () {
    try {
        var saved = localStorage.getItem('hromada_theme');
        if (saved === 'dark' || (!saved && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
            document.documentElement.classList.add('dark');
        }
    } catch (e) {
        /* Ignore storage errors in restricted browsing modes */
    }
})();
