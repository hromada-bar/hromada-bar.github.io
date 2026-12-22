#!/usr/bin/env python3
"""
Static site generator for Громада.Освіта (zero external dependencies).
Reads content/articles.json and writes clean, CSP-strict static HTML pages:
  - index.html
  - about.html
  - 404.html
  - articles/<slug>.html
  - sitemap.xml
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "content" / "articles.json"
ARTICLES_DIR = ROOT / "articles"

CSP_META = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' https: data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self';"
)


def esc(value: str) -> str:
    return html.escape(str(value or ""), quote=True)


def render_head(
    *,
    site: dict,
    title: str,
    description: str,
    canonical_url: str,
    prefix: str,
    og_type: str = "website",
) -> str:
    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Content-Security-Policy" content="{CSP_META}">
    <meta http-equiv="X-Content-Type-Options" content="nosniff">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}">
    <link rel="canonical" href="{esc(canonical_url)}">

    <!-- OpenGraph previews for Telegram / Viber / Facebook -->
    <meta property="og:type" content="{esc(og_type)}">
    <meta property="og:site_name" content="{esc(site['full_name'])}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(description)}">
    <meta property="og:url" content="{esc(canonical_url)}">
    <meta property="og:locale" content="uk_UA">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(description)}">

    <!-- Typography (CSS only, zero third-party JS) -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Lora:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">

    <script src="{prefix}assets/theme-init.js"></script>
    <link rel="stylesheet" href="{prefix}assets/styles.css">
</head>"""


def render_header(*, site: dict, prefix: str, active: str, show_search: bool = False) -> str:
    is_home = active == "home"
    is_about = active == "about"

    def nav_link(label: str, cat: str) -> str:
        if is_home:
            return f'<a href="#{cat}" data-jump-category="{cat}">{esc(label)}</a>'
        return f'<a href="{prefix}index.html#{cat}">{esc(label)}</a>'

    search_desktop = ""
    search_mobile = ""
    if show_search:
        search_desktop = """
                <div class="search-box">
                    <svg class="search-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
                    </svg>
                    <label for="search-input" class="sr-only">Пошук матеріалів</label>
                    <input type="search" id="search-input" class="search-input" placeholder="Пошук матеріалів..." autocomplete="off">
                </div>"""
        search_mobile = """
                <label for="search-input-mobile" class="sr-only">Пошук</label>
                <input type="search" id="search-input-mobile" class="mobile-search-input" placeholder="Пошук..." autocomplete="off">"""

    home_href = f"{prefix}index.html"
    about_href = f"{prefix}about.html"
    about_class = ' class="is-active"' if is_about else ""

    return f"""    <div id="reading-progress" aria-hidden="true"></div>
    <header class="site-header">
        <div class="container header-inner">
            <a href="{home_href}" class="brand" aria-label="{esc(site['full_name'])} — на головну">
                <span class="brand-mark" aria-hidden="true">Г</span>
                <span class="brand-name">{esc(site['name'])}<span class="brand-accent">{esc(site['accent'])}</span></span>
            </a>

            <nav class="main-nav" aria-label="Головна навігація">
                {nav_link('Освіта', 'osvita')}
                {nav_link('Аналітика рішень', 'analityka')}
                {nav_link('Новини громади', 'hromada')}
                {nav_link('Україна', 'ukraine')}
                <a href="{about_href}"{about_class}>Про проєкт</a>
            </nav>

            <div class="header-actions">{search_desktop}
                <button type="button" id="theme-toggle" class="icon-btn" aria-label="Перемкнути світлу або темну тему">
                    <svg class="icon-sun" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"></path>
                    </svg>
                    <svg class="icon-moon" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"></path>
                    </svg>
                </button>
            </div>
        </div>

        <div class="mobile-bar">
            <div class="container mobile-bar-inner">
                <nav class="mobile-nav" aria-label="Мобільна навігація">
                    {nav_link('Освіта', 'osvita')}
                    {nav_link('Аналітика', 'analityka')}
                    {nav_link('Громада', 'hromada')}
                    {nav_link('Україна', 'ukraine')}
                    <a href="{about_href}"{about_class}>Про нас</a>
                </nav>{search_mobile}
            </div>
        </div>
    </header>"""


def render_footer(*, site: dict, prefix: str) -> str:
    return f"""    <footer class="site-footer">
        <div class="container footer-inner">
            <div class="footer-brand">
                <strong>{esc(site['full_name'])}</strong>
                <span>© {site['year']}</span>
            </div>
            <div class="footer-links">
                <a href="{prefix}index.html#osvita">Освіта</a>
                <a href="{prefix}index.html#analityka">Аналітика</a>
                <a href="{prefix}index.html#hromada">Новини громади</a>
                <a href="{prefix}index.html#ukraine">Україна</a>
                <a href="{prefix}about.html">Про проєкт і безпеку</a>
            </div>
        </div>
    </footer>

    <div id="toast" class="toast" role="status" aria-live="polite"></div>
    <script src="{prefix}assets/app.js"></script>
</body>
</html>"""


def render_cover_inner(article: dict, cat_map: dict, *, large: bool = False) -> str:
    cat = cat_map.get(article["category"], {"glyph": "Г", "label": article["tag"]})
    img_src = article.get("cover_image", "").strip()
    img_html = f'<img src="{esc(img_src)}" alt="{esc(article["title"])}" loading="lazy">' if img_src else ""
    if large:
        label = article.get("cover_label") or article["tag"]
        return f'{img_html}<span class="article-cover-text">{esc(label)}</span>'
    return (
        f'{img_html}'
        f'<span class="cover-glyph" aria-hidden="true">{esc(cat.get("glyph", "Г"))}</span>'
        f'<span class="cover-label">{esc(article["tag"])}</span>'
    )


def render_card(article: dict, cat_map: dict, *, featured: bool = False) -> str:
    cls = "card-featured" if featured else "card"
    cat_id = article["category"]
    search_blob = " ".join(
        [article["title"], article["subtitle"], article["tag"], article["author"]]
    )
    href = f"articles/{esc(article['id'])}.html"
    feat_attr = "true" if featured else "false"
    return f"""            <a href="{href}" class="{cls}" data-article-card data-featured="{feat_attr}" data-category="{esc(cat_id)}" data-search="{esc(search_blob)}">
                <div class="card-cover cover-{esc(cat_id)}">
                    {render_cover_inner(article, cat_map, large=False)}
                </div>
                <div class="card-body">
                    <div class="card-top">
                        <span class="cat-badge cat-{esc(cat_id)}">{esc(article['tag'])}</span>
                        <span class="card-readtime">{esc(article['read_time'])}</span>
                    </div>
                    <h2 class="card-title">{esc(article['title'])}</h2>
                    <p class="card-excerpt">{esc(article['subtitle'])}</p>
                    <div class="card-footer">
                        <span class="card-author">{esc(article['author'])}</span>
                        <span>{esc(article['date'])}</span>
                    </div>
                </div>
            </a>"""


def build_index(data: dict, cat_map: dict) -> str:
    site = data["site"]
    articles = data["articles"]
    featured = next((a for a in articles if a.get("featured")), None)
    others = [a for a in articles if a is not featured]

    pills_html = "\n".join(
        f'            <button type="button" class="filter-pill{" is-active" if c["id"] == "all" else ""}" '
        f'data-filter-category="{esc(c["id"])}" aria-pressed="{"true" if c["id"] == "all" else "false"}">'
        f'{esc(c["label"])}</button>'
        for c in data["categories"]
    )

    featured_html = ""
    if featured:
        featured_html = f"""        <section id="featured-section" class="featured-section" aria-label="Головний матеріал">
{render_card(featured, cat_map, featured=True)}
        </section>"""

    cards_html = "\n".join(render_card(a, cat_map, featured=False) for a in others)

    head = render_head(
        site=site,
        title=f"{site['full_name']} — {site['tagline']}",
        description=site["description"],
        canonical_url=f"{site['base_url']}/",
        prefix="",
    )
    header = render_header(site=site, prefix="", active="home", show_search=True)
    footer = render_footer(site=site, prefix="")

    return f"""{head}
<body>
{header}
    <main class="container">
        <section class="hero">
            <span class="hero-badge">Незалежна платформа громади</span>
            <h1 class="hero-title">Знання, аналітика рішень та перевірені новини — у форматі спокійного читання</h1>
            <p class="hero-subtitle">{esc(site['description'])}</p>
            <div class="hero-pillars" aria-label="Основні напрямки">
                <span class="pillar-item"><span class="pillar-dot dot-osvita" aria-hidden="true"></span>Освітні гайди</span>
                <span class="pillar-item"><span class="pillar-dot dot-analityka" aria-hidden="true"></span>Аналітика міського управління</span>
                <span class="pillar-item"><span class="pillar-dot dot-hromada" aria-hidden="true"></span>Новини громади</span>
                <span class="pillar-item"><span class="pillar-dot dot-ukraine" aria-hidden="true"></span>Новини України</span>
            </div>
        </section>

        <div id="category-filters" class="filters" role="group" aria-label="Фільтр за розділами">
{pills_html}
        </div>

        <p id="results-meta" class="results-meta" hidden></p>

{featured_html}

        <section class="articles-grid" aria-label="Останні публікації">
{cards_html}
        </section>

        <section id="empty-state" class="empty-state" hidden>
            <h2>Матеріалів за вашим запитом не знайдено</h2>
            <p>Спробуйте інше ключове слово або оберіть категорію «Усі».</p>
            <button type="button" id="reset-filters" class="btn">Скинути фільтри</button>
        </section>
    </main>
{footer}
"""


def build_article(article: dict, data: dict, cat_map: dict) -> str:
    site = data["site"]
    cat_id = article["category"]
    canonical = f"{site['base_url']}/articles/{article['id']}.html"
    avatar = (article["author"].strip()[:1] or "Г").upper()
    doc_badge = article.get("doc_badge", "").strip()
    doc_badge_html = f'<span class="doc-badge">{esc(doc_badge)}</span>' if doc_badge else ""

    caption = article.get("cover_caption", "").strip()
    caption_html = f'<p class="article-cover-caption">{esc(caption)}</p>' if caption else ""

    related = [a for a in data["articles"] if a["id"] != article["id"]][:2]
    related_html = "\n".join(
        f"""                    <a href="{esc(r['id'])}.html" class="related-card">
                        <span class="cat-badge cat-{esc(r['category'])}">{esc(r['tag'])}</span>
                        <h3 class="related-card-title">{esc(r['title'])}</h3>
                        <span class="related-card-meta">{esc(r['date'])} · {esc(r['read_time'])}</span>
                    </a>"""
        for r in related
    )

    head = render_head(
        site=site,
        title=f"{article['title']} — {site['full_name']}",
        description=article["subtitle"],
        canonical_url=canonical,
        prefix="../",
        og_type="article",
    )
    header = render_header(site=site, prefix="../", active="article", show_search=False)
    footer = render_footer(site=site, prefix="../")

    return f"""{head}
<body>
{header}
    <main class="article-page">
        <article>
            <div class="container-read article-topbar">
                <a href="../index.html" class="back-link">
                    <span aria-hidden="true">←</span>
                    <span>Усі матеріали</span>
                </a>
                <button type="button" class="btn btn-sm" data-share-url="{esc(canonical)}">
                    <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z"></path>
                    </svg>
                    <span>Поділитися</span>
                </button>
            </div>

            <header class="container-read article-header">
                <span class="cat-badge cat-{esc(cat_id)}">{esc(article['tag'])}</span>
                <h1 class="article-title">{esc(article['title'])}</h1>
                <p class="article-subtitle">{esc(article['subtitle'])}</p>

                <div class="article-meta">
                    <div class="author-block">
                        <div class="author-avatar" aria-hidden="true">{esc(avatar)}</div>
                        <div>
                            <div class="author-name">{esc(article['author'])}</div>
                            <div class="author-sub">
                                <time datetime="{esc(article.get('iso_date', ''))}">{esc(article['date'])}</time>
                                <span aria-hidden="true">·</span>
                                <span>{esc(article['read_time'])}</span>
                            </div>
                        </div>
                    </div>
                    {doc_badge_html}
                </div>
            </header>

            <div class="container-wide article-cover-wrap">
                <div class="article-cover cover-{esc(cat_id)}">
                    {render_cover_inner(article, cat_map, large=True)}
                </div>
                {caption_html}
            </div>

            <div id="article-content" class="container-read article-body">
                {article['content_html']}
            </div>

            <div class="container-read article-cta">
                <div class="cta-card">
                    <h3>Матеріал був корисним?</h3>
                    <p>Скопіюйте пряме посилання та поділіться у Telegram, Viber або чаті вашої громади — прев’ю згенерується автоматично.</p>
                    <div class="cta-actions">
                        <button type="button" class="btn btn-primary" data-share-url="{esc(canonical)}">Скопіювати посилання</button>
                        <a href="../index.html" class="btn">Читати інші матеріали</a>
                    </div>
                </div>

                <section class="related-section" aria-label="Читайте також">
                    <h2 class="related-heading">Читайте також</h2>
                    <div class="related-grid">
{related_html}
                    </div>
                </section>
            </div>
        </article>
    </main>
{footer}
"""


def build_about(data: dict) -> str:
    site = data["site"]
    head = render_head(
        site=site,
        title=f"Про проєкт — {site['full_name']}",
        description=f"Місія, принципи та архітектура безпеки платформи {site['full_name']}.",
        canonical_url=f"{site['base_url']}/about.html",
        prefix="",
    )
    header = render_header(site=site, prefix="", active="about", show_search=False)
    footer = render_footer(site=site, prefix="")

    return f"""{head}
<body>
{header}
    <main class="page-section">
        <div class="container-read">
            <span class="hero-badge">Про ініціативу</span>
            <h1 class="page-title">«{esc(site['full_name'])}» — відкрита платформа для розуміння громади</h1>

            <div class="article-body">
                <p>Ми створили цей простір, щоб поєднати три речі, яких зазвичай бракує у стрічках соцмереж: практичні освітні матеріали, чесну аналітику рішень міського управління та спокійну стрічку перевірених новин громади й України.</p>
                <div class="callout-box">
                    <strong>Наш принцип:</strong> жодного інформаційного шуму, реклами чи спливаючих банерів. Лише чиста верстка для зручного читання, цифри, факти та посилання на першоджерела.
                </div>

                <h2>Як влаштована безпека і надійність</h2>
                <p>Платформа побудована як 100% статичний сайт без серверів, баз даних, плагінів чи сторінок входу для відвідувачів. Це робить її максимально стійкою до зламів та перевантажень.</p>

                <div class="security-grid">
                    <div class="security-card">
                        <strong>Немає сервера й бази даних</strong>
                        <span>Неможливо провести SQL-ін’єкцію, підібрати пароль адмінки чи зламати плагін — таких елементів тут просто немає.</span>
                    </div>
                    <div class="security-card">
                        <strong>Суворий захист у браузері (CSP)</strong>
                        <span>Заблоковано виконання сторонніх скриптів, фреймів і небезпечного коду. Жодних зовнішніх JS-бібліотек.</span>
                    </div>
                    <div class="security-card">
                        <strong>Глобальна мережа GitHub Pages</strong>
                        <span>Увесь сайт роздається через захищений HTTPS і глобальний CDN — це витримує великий наплив читачів.</span>
                    </div>
                    <div class="security-card">
                        <strong>Повна історія змін у GitHub</strong>
                        <span>Кожну статтю та правку можна перевірити або відкотити до попередньої версії за лічені секунди.</span>
                    </div>
                </div>

                <h2>Як оновлюються матеріали</h2>
                <p>Усі публікації зберігаються у відкритому репозиторії GitHub та оновлюються через контрольовані коміти редакції. Кожна стаття має окрему постійну адресу, яка коректно відображається при поширенні у Telegram, Viber і соцмережах.</p>
            </div>

            <div class="article-cta">
                <a href="index.html" class="btn btn-primary">← Повернутися до публікацій</a>
            </div>
        </div>
    </main>
{footer}
"""


def build_404(data: dict) -> str:
    site = data["site"]
    head = render_head(
        site=site,
        title=f"Сторінку не знайдено — {site['full_name']}",
        description="Запитувана сторінка відсутня або була переміщена.",
        canonical_url=f"{site['base_url']}/404.html",
        prefix="/",
    )
    header = render_header(site=site, prefix="/", active="", show_search=False)
    footer = render_footer(site=site, prefix="/")

    return f"""{head}
<body>
{header}
    <main class="page-section">
        <div class="container-read empty-state">
            <span class="hero-badge">Помилка 404</span>
            <h1 class="page-title">Цю сторінку не знайдено</h1>
            <p>Можливо, посилання застаріло або в адресі є помилка.</p>
            <a href="/index.html" class="btn btn-primary">На головну</a>
        </div>
    </main>
{footer}
"""


def build_sitemap(data: dict) -> str:
    base = data["site"]["base_url"].rstrip("/")
    urls = [f"{base}/", f"{base}/about.html"]
    urls.extend(f"{base}/articles/{a['id']}.html" for a in data["articles"])
    entries = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""


def main() -> None:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    cat_map = {c["id"]: c for c in data["categories"]}

    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale article HTML files that are no longer in articles.json
    active_files = {f"{a['id']}.html" for a in data["articles"]}
    for existing in ARTICLES_DIR.glob("*.html"):
        if existing.name not in active_files:
            existing.unlink()

    (ROOT / "index.html").write_text(build_index(data, cat_map), encoding="utf-8")
    (ROOT / "about.html").write_text(build_about(data), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(data), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(build_sitemap(data), encoding="utf-8")

    for article in data["articles"]:
        out = ARTICLES_DIR / f"{article['id']}.html"
        out.write_text(build_article(article, data, cat_map), encoding="utf-8")

    print(f"Built {len(data['articles'])} articles + index/about/404/sitemap.")


if __name__ == "__main__":
    main()
