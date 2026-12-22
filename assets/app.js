/* ==========================================================================
   Громада.Освіта — Minimal, secure client script (zero innerHTML, strict CSP)
   ========================================================================== */
(function () {
    'use strict';

    var toastTimer = null;

    function showToast(message) {
        var toast = document.getElementById('toast');
        if (!toast) return;
        toast.textContent = message;
        toast.classList.add('is-visible');
        if (toastTimer) clearTimeout(toastTimer);
        toastTimer = setTimeout(function () {
            toast.classList.remove('is-visible');
        }, 2800);
    }

    /* Theme toggle */
    var themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) {
        themeBtn.addEventListener('click', function () {
            var isDark = document.documentElement.classList.toggle('dark');
            try {
                localStorage.setItem('hromada_theme', isDark ? 'dark' : 'light');
            } catch (e) {
                /* Ignore storage errors */
            }
        });
    }

    /* Reading progress bar on article pages */
    var progressBar = document.getElementById('reading-progress');
    var articleContent = document.getElementById('article-content');
    if (progressBar && articleContent) {
        var updateProgress = function () {
            var scrollTop = window.scrollY || window.pageYOffset;
            var docHeight = document.documentElement.scrollHeight - window.innerHeight;
            var pct = docHeight > 0 ? Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)) : 0;
            progressBar.style.width = pct + '%';
        };
        window.addEventListener('scroll', updateProgress, { passive: true });
        updateProgress();
    }

    /* Copy / Share link buttons */
    var shareButtons = document.querySelectorAll('[data-share-url]');
    shareButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
            var url = btn.getAttribute('data-share-url') || window.location.href;
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(url).then(function () {
                    showToast('Посилання скопійовано!');
                }).catch(function () {
                    fallbackCopy(url);
                });
            } else {
                fallbackCopy(url);
            }
        });
    });

    function fallbackCopy(text) {
        var input = document.createElement('input');
        input.value = text;
        input.setAttribute('readonly', '');
        input.style.position = 'absolute';
        input.style.left = '-9999px';
        document.body.appendChild(input);
        input.select();
        try {
            document.execCommand('copy');
            showToast('Посилання скопійовано!');
        } catch (e) {
            showToast('Скопіюйте адресу з рядка браузера');
        }
        document.body.removeChild(input);
    }

    /* Category filter & search on home page */
    var cards = Array.prototype.slice.call(document.querySelectorAll('[data-article-card]'));
    var pills = Array.prototype.slice.call(document.querySelectorAll('[data-filter-category]'));
    var desktopSearch = document.getElementById('search-input');
    var mobileSearch = document.getElementById('search-input-mobile');
    var emptyState = document.getElementById('empty-state');
    var resultsMeta = document.getElementById('results-meta');
    var resetBtn = document.getElementById('reset-filters');
    var featuredSection = document.getElementById('featured-section');

    if (cards.length > 0 && pills.length > 0) {
        var state = {
            category: 'all',
            query: ''
        };

        /* Read initial category from URL hash (e.g. #analityka) */
        var initialHash = (window.location.hash || '').replace('#', '').trim();
        var validCategories = ['all', 'osvita', 'analityka', 'hromada', 'ukraine'];
        if (validCategories.indexOf(initialHash) !== -1) {
            state.category = initialHash;
        }

        function applyFilters() {
            var q = state.query.trim().toLowerCase();
            var visibleCount = 0;
            var featuredVisible = false;

            pills.forEach(function (pill) {
                var active = pill.getAttribute('data-filter-category') === state.category;
                pill.classList.toggle('is-active', active);
                pill.setAttribute('aria-pressed', active ? 'true' : 'false');
            });

            cards.forEach(function (card) {
                var cat = card.getAttribute('data-category') || '';
                var text = (card.getAttribute('data-search') || '').toLowerCase();
                var matchesCat = state.category === 'all' || cat === state.category;
                var matchesQuery = !q || text.indexOf(q) !== -1;
                var show = matchesCat && matchesQuery;

                card.hidden = !show;
                if (show) {
                    visibleCount++;
                    if (card.getAttribute('data-featured') === 'true') {
                        featuredVisible = true;
                    }
                }
            });

            if (featuredSection) {
                featuredSection.hidden = !featuredVisible;
            }

            if (emptyState) {
                emptyState.hidden = visibleCount > 0;
            }

            if (resultsMeta) {
                if (state.category === 'all' && !q) {
                    resultsMeta.hidden = true;
                } else {
                    resultsMeta.hidden = false;
                    resultsMeta.textContent = 'Знайдено матеріалів: ' + visibleCount;
                }
            }
        }

        pills.forEach(function (pill) {
            pill.addEventListener('click', function () {
                state.category = pill.getAttribute('data-filter-category') || 'all';
                if (history.replaceState) {
                    var target = state.category === 'all' ? window.location.pathname : '#' + state.category;
                    history.replaceState(null, '', target);
                }
                applyFilters();
            });
        });

        /* Header/mobile category jump links */
        document.querySelectorAll('[data-jump-category]').forEach(function (link) {
            link.addEventListener('click', function (ev) {
                ev.preventDefault();
                state.category = link.getAttribute('data-jump-category') || 'all';
                applyFilters();
                var anchor = document.getElementById('category-filters');
                if (anchor) anchor.scrollIntoView({ behavior: 'smooth', block: 'start' });
            });
        });

        function handleSearchInput(val) {
            state.query = val;
            if (desktopSearch && desktopSearch.value !== val) desktopSearch.value = val;
            if (mobileSearch && mobileSearch.value !== val) mobileSearch.value = val;
            applyFilters();
        }

        if (desktopSearch) {
            desktopSearch.addEventListener('input', function () {
                handleSearchInput(desktopSearch.value);
            });
        }

        if (mobileSearch) {
            mobileSearch.addEventListener('input', function () {
                handleSearchInput(mobileSearch.value);
            });
        }

        if (resetBtn) {
            resetBtn.addEventListener('click', function () {
                state.category = 'all';
                state.query = '';
                if (desktopSearch) desktopSearch.value = '';
                if (mobileSearch) mobileSearch.value = '';
                if (history.replaceState) {
                    history.replaceState(null, '', window.location.pathname);
                }
                applyFilters();
            });
        }

        applyFilters();
    }
})();
