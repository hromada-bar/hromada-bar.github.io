#!/usr/bin/env python3
"""
Minimal static site generator for Голос Барчан (zero external dependencies).
Generates clean, cream, Telegraph-style static pages with strict CSP:
  - index.html      (all articles, chronological)
  - osvita.html     (Освіта)
  - analityka.html  (Аналітика рішень)
  - novyny.html     (Новини)
  - about.html      (Про проєкт)
  - 404.html
  - articles/<slug>.html
  - sitemap.xml
"""

from __future__ import annotations

import argparse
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
    og_image: str = "",
) -> str:
    twitter_card = "summary_large_image" if og_image else "summary"
    og_img_tags = ""
    if og_image:
        og_img_tags = (
            f'\n    <meta property="og:image" content="{esc(og_image)}">'
            f'\n    <meta name="twitter:image" content="{esc(og_image)}">'
        )
    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Content-Security-Policy" content="{CSP_META}">
    <meta name="referrer" content="strict-origin-when-cross-origin">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}">
    <link rel="canonical" href="{esc(canonical_url)}">

    <meta property="og:type" content="{esc(og_type)}">
    <meta property="og:site_name" content="{esc(site['full_name'])}">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(description)}">
    <meta property="og:url" content="{esc(canonical_url)}">
    <meta property="og:locale" content="uk_UA">{og_img_tags}
    <meta name="twitter:card" content="{twitter_card}">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(description)}">

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Lora:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="{prefix}assets/styles.css">
</head>"""


def render_nav_links(categories: list[dict], prefix: str, active: str) -> str:
    links = []
    for cat in categories:
        cls = ' class="is-active"' if active == cat["id"] else ""
        links.append(f'<a href="{prefix}{esc(cat["page"])}"{cls}>{esc(cat["label"])}</a>')
    about_cls = ' class="is-active"' if active == "about" else ""
    links.append(f'<a href="{prefix}about.html"{about_cls}>Про проєкт</a>')
    return "\n                ".join(links)


def render_header(*, site: dict, categories: list[dict], prefix: str, active: str, reading: bool = False) -> str:
    bar = '    <div id="reading-progress" aria-hidden="true"></div>\n' if reading else ""
    nav = render_nav_links(categories, prefix, active)
    return f"""{bar}    <header class="site-header">
        <div class="container header-inner">
            <a href="{prefix}index.html" class="site-brand">{esc(site['full_name'])}</a>
            <nav class="site-nav" aria-label="Навігація">
                {nav}
            </nav>
        </div>
    </header>"""


def render_footer(*, site: dict, categories: list[dict], prefix: str, reading: bool = False) -> str:
    nav = render_nav_links(categories, prefix, "")
    script = f'\n    <script src="{prefix}assets/app.js"></script>' if reading else ""
    return f"""    <footer class="site-footer">
        <div class="container footer-inner">
            <a href="{prefix}index.html" class="site-brand">{esc(site['full_name'])}</a>
            <nav class="site-nav" aria-label="Навігація у підвалі">
                {nav}
            </nav>
        </div>
    </footer>{script}
</body>
</html>"""


def render_feed(articles: list[dict], cat_map: dict, *, show_category: bool = True) -> str:
    if not articles:
        return '        <p class="empty-note">У цьому розділі ще немає публікацій.</p>'

    items = []
    for art in articles:
        cat_label = cat_map.get(art["category"], {}).get("label", "")
        cat_part = (
            f'<span class="feed-category">{esc(cat_label)}</span><span class="meta-sep">·</span>'
            if show_category and cat_label
            else ""
        )
        items.append(
            f"""            <li class="feed-item">
                <a href="articles/{esc(art['id'])}.html" class="feed-link">
                    <div class="feed-meta">
                        {cat_part}<time datetime="{esc(art.get('iso_date', ''))}">{esc(art['date'])}</time>
                        <span class="meta-sep">·</span>
                        <span>{esc(art['read_time'])}</span>
                    </div>
                    <h2 class="feed-title">{esc(art['title'])}</h2>
                    <p class="feed-excerpt">{esc(art['subtitle'])}</p>
                    <div class="feed-byline">{esc(art['author'])}</div>
                </a>
            </li>"""
        )
    return '        <ul class="feed">\n' + "\n".join(items) + "\n        </ul>"


def build_listing_page(
    *,
    data: dict,
    cat_map: dict,
    articles: list[dict],
    title: str,
    heading: str,
    description: str,
    canonical_path: str,
    active: str,
    show_category: bool,
) -> str:
    site = data["site"]
    categories = data["categories"]
    canonical = f"{site['base_url']}/{canonical_path}".rstrip("/")
    if canonical_path == "":
        canonical = f"{site['base_url']}/"

    head = render_head(
        site=site,
        title=title,
        description=description,
        canonical_url=canonical,
        prefix="",
    )
    header = render_header(site=site, categories=categories, prefix="", active=active)
    footer = render_footer(site=site, categories=categories, prefix="")
    feed = render_feed(articles, cat_map, show_category=show_category)

    return f"""{head}
<body>
{header}
    <main class="container">
        <header class="canvas-head">
            <h1 class="canvas-title">{esc(heading)}</h1>
            <p class="canvas-desc">{esc(description)}</p>
        </header>

{feed}
    </main>
{footer}
"""


def build_article(article: dict, data: dict, cat_map: dict) -> str:
    site = data["site"]
    categories = data["categories"]
    cat = cat_map.get(article["category"], {"id": "", "label": "", "page": "index.html"})
    canonical = f"{site['base_url']}/articles/{article['id']}.html"

    img_src = article.get("cover_image", "").strip()
    img_cap = article.get("cover_caption", "").strip()
    photo_html = ""
    if img_src:
        cap_tag = f"<figcaption>{esc(img_cap)}</figcaption>" if img_cap else ""
        photo_html = f"""            <figure class="article-photo">
                <img src="{esc(img_src)}" alt="{esc(img_cap or article['title'])}">
                {cap_tag}
            </figure>\n"""

    head = render_head(
        site=site,
        title=f"{article['title']} — {site['full_name']}",
        description=article["subtitle"],
        canonical_url=canonical,
        prefix="../",
        og_type="article",
    )
    header = render_header(
        site=site,
        categories=categories,
        prefix="../",
        active=article["category"],
        reading=True,
    )
    footer = render_footer(site=site, categories=categories, prefix="../", reading=True)

    return f"""{head}
<body>
{header}
    <main class="container">
        <article>
            <header class="article-header">
                <a href="../{esc(cat['page'])}" class="article-kicker">{esc(cat['label'])}</a>
                <h1 class="article-title">{esc(article['title'])}</h1>
                <p class="article-subtitle">{esc(article['subtitle'])}</p>
                <div class="article-byline">
                    <span class="article-author">{esc(article['author'])}</span>
                    <span class="meta-sep">·</span>
                    <time datetime="{esc(article.get('iso_date', ''))}">{esc(article['date'])}</time>
                    <span class="meta-sep">·</span>
                    <span>{esc(article['read_time'])}</span>
                </div>
            </header>

{photo_html}            <div id="article-content" class="article-body">
                {article['content_html']}
            </div>

            <div class="article-back">
                <a href="../{esc(cat['page'])}">← Усі матеріали розділу «{esc(cat['label'])}»</a>
            </div>
        </article>
    </main>
{footer}
"""


def build_about(data: dict) -> str:
    site = data["site"]
    categories = data["categories"]
    head = render_head(
        site=site,
        title=f"Про проєкт — {site['full_name']}",
        description=f"Про платформу {site['full_name']}: освіта, аналітика рішень та новини.",
        canonical_url=f"{site['base_url']}/about.html",
        prefix="",
    )
    header = render_header(site=site, categories=categories, prefix="", active="about")
    footer = render_footer(site=site, categories=categories, prefix="")

    return f"""{head}
<body>
{header}
    <main class="container">
        <article>
            <header class="article-header">
                <h1 class="article-title">Про проєкт</h1>
                <p class="article-subtitle">{esc(site['full_name'])} — простір для спокійного читання, знань та розуміння рішень у громаді.</p>
            </header>

            <div class="article-body">
                <p>Ми об’єднали на одному сайті три речі, які зазвичай губляться у стрічках соцмереж: практичну <strong>освіту</strong>, зрозумілу <strong>аналітику рішень</strong> міського управління та перевірені <strong>новини</strong>.</p>
                <p>Усе подано у чистому текстовому форматі без реклами, спливаючих вікон, складного меню та інформаційного шуму — просто читайте статтю за статтею.</p>
                <div class="callout-box">
                    <strong>Безпека та надійність:</strong> сайт працює як повністю статичні сторінки на GitHub Pages із захистом HTTPS. Тут немає баз даних, форм входу, серверного коду чи сторонніх скриптів, тож його вкрай складно зламати або вивести з ладу.
                </div>
                <p>Усі матеріали зберігаються у відкритому репозиторії GitHub і оновлюються через контрольовані зміни редакції.</p>
            </div>
        </article>
    </main>
{footer}
"""


def build_404(data: dict) -> str:
    site = data["site"]
    categories = data["categories"]
    head = render_head(
        site=site,
        title=f"Сторінку не знайдено — {site['full_name']}",
        description="Запитувана сторінка відсутня або переміщена.",
        canonical_url=f"{site['base_url']}/404.html",
        prefix="/",
    )
    header = render_header(site=site, categories=categories, prefix="/", active="")
    footer = render_footer(site=site, categories=categories, prefix="/")

    return f"""{head}
<body>
{header}
    <main class="container">
        <header class="canvas-head">
            <h1 class="canvas-title">Сторінку не знайдено</h1>
            <p class="canvas-desc">Можливо, посилання застаріло або в адресі сталася помилка.</p>
            <a href="/index.html" class="notfound-link">Повернутися на головну</a>
        </header>
    </main>
{footer}
"""


def build_sitemap(data: dict, articles: list[dict]) -> str:
    base = data["site"]["base_url"].rstrip("/")
    urls = [f"{base}/"]
    urls.extend(f"{base}/{c['page']}" for c in data["categories"])
    urls.append(f"{base}/about.html")
    urls.extend(f"{base}/articles/{a['id']}.html" for a in articles)
    entries = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""


def build_single_article_index(article: dict, data: dict, cat_map: dict) -> str:
    site = data["site"]
    base = site["base_url"].rstrip("/")
    canonical = f"{base}/"
    cat_label = cat_map.get(article["category"], {}).get("label", "")

    img_src = article.get("cover_image", "").strip()
    img_cap = article.get("cover_caption", "").strip()
    og_image = ""
    photo_html = ""
    if img_src:
        if img_src.startswith("http://") or img_src.startswith("https://"):
            og_image = img_src
        else:
            og_image = f"{base}/{img_src.lstrip('/')}"
        cap_tag = f"<figcaption>{esc(img_cap)}</figcaption>" if img_cap else ""
        photo_html = f"""            <figure class="article-photo">
                <img src="{esc(img_src)}" alt="{esc(img_cap or article['title'])}">
                {cap_tag}
            </figure>\n"""

    kicker_html = f'<span class="article-kicker">{esc(cat_label)}</span>' if cat_label else ""
    head = render_head(
        site=site,
        title=f"{article['title']} — {site['full_name']}",
        description=article["subtitle"],
        canonical_url=canonical,
        prefix="",
        og_type="article",
        og_image=og_image,
    )

    return f"""{head}
<body>
    <div id="reading-progress" aria-hidden="true"></div>
    <header class="site-header">
        <div class="container header-inner">
            <a href="/" class="site-brand">{esc(site['full_name'])}</a>
        </div>
    </header>
    <main class="container">
        <article>
            <header class="article-header">
                {kicker_html}
                <h1 class="article-title">{esc(article['title'])}</h1>
                <p class="article-subtitle">{esc(article['subtitle'])}</p>
                <div class="article-byline">
                    <span class="article-author">{esc(article['author'])}</span>
                    <span class="meta-sep">·</span>
                    <time datetime="{esc(article.get('iso_date', ''))}">{esc(article['date'])}</time>
                    <span class="meta-sep">·</span>
                    <span>{esc(article['read_time'])}</span>
                </div>
            </header>

{photo_html}            <div id="article-content" class="article-body">
                {article['content_html']}
            </div>
        </article>
    </main>
    <footer class="site-footer">
        <div class="container footer-inner">
            <span class="site-brand">© 2026 {esc(site['full_name'])}</span>
        </div>
    </footer>
    <script src="assets/app.js"></script>
</body>
</html>
"""


def build_single_404(data: dict) -> str:
    site = data["site"]
    head = render_head(
        site=site,
        title=f"Сторінку не знайдено — {site['full_name']}",
        description="Запитувана сторінка відсутня або переміщена.",
        canonical_url=f"{site['base_url'].rstrip('/')}/404.html",
        prefix="/",
    )

    return f"""{head}
<body>
    <header class="site-header">
        <div class="container header-inner">
            <a href="/" class="site-brand">{esc(site['full_name'])}</a>
        </div>
    </header>
    <main class="container">
        <header class="canvas-head">
            <h1 class="canvas-title">Сторінку не знайдено</h1>
            <p class="canvas-desc">Можливо, посилання застаріло або в адресі сталася помилка.</p>
            <a href="/" class="notfound-link">Читати матеріал</a>
        </header>
    </main>
    <footer class="site-footer">
        <div class="container footer-inner">
            <span class="site-brand">© 2026 {esc(site['full_name'])}</span>
        </div>
    </footer>
</body>
</html>
"""


def build_single_sitemap(data: dict) -> str:
    base = data["site"]["base_url"].rstrip("/")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{esc(base)}/</loc></url>
</urlset>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Голос Барчан static site")
    parser.add_argument(
        "--single",
        metavar="ARTICLE_ID",
        help="Build single-article launch mode with the specified article at index.html",
    )
    args = parser.parse_args()

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    categories = data["categories"]
    cat_map = {c["id"]: c for c in categories}

    if args.single:
        matches = [a for a in data["articles"] if a["id"] == args.single]
        if not matches:
            raise SystemExit(f"Article id not found: {args.single}")
        article = matches[0]
        (ROOT / "index.html").write_text(
            build_single_article_index(article, data, cat_map),
            encoding="utf-8",
        )
        (ROOT / "404.html").write_text(build_single_404(data), encoding="utf-8")
        (ROOT / "sitemap.xml").write_text(build_single_sitemap(data), encoding="utf-8")
        print(f"Built single-article mode for '{article['id']}' (index.html, 404.html, sitemap.xml).")
        return

    # Sort all articles chronologically (newest first)
    articles = sorted(
        data["articles"],
        key=lambda a: a.get("iso_date", ""),
        reverse=True,
    )

    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    active_files = {f"{a['id']}.html" for a in articles}
    for existing in ARTICLES_DIR.glob("*.html"):
        if existing.name not in active_files:
            existing.unlink()

    # Home page: all articles in chronological order
    (ROOT / "index.html").write_text(
        build_listing_page(
            data=data,
            cat_map=cat_map,
            articles=articles,
            title=f"{data['site']['full_name']} — {data['site']['tagline']}",
            heading=data["site"]["full_name"],
            description=data["site"]["description"],
            canonical_path="",
            active="",
            show_category=True,
        ),
        encoding="utf-8",
    )

    # Category pages: pure chronological canvas per category
    for cat in categories:
        cat_articles = [a for a in articles if a["category"] == cat["id"]]
        (ROOT / cat["page"]).write_text(
            build_listing_page(
                data=data,
                cat_map=cat_map,
                articles=cat_articles,
                title=f"{cat['label']} — {data['site']['full_name']}",
                heading=cat["label"],
                description=cat["description"],
                canonical_path=cat["page"],
                active=cat["id"],
                show_category=False,
            ),
            encoding="utf-8",
        )

    (ROOT / "about.html").write_text(build_about(data), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(data), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(build_sitemap(data, articles), encoding="utf-8")

    for article in articles:
        (ARTICLES_DIR / f"{article['id']}.html").write_text(
            build_article(article, data, cat_map),
            encoding="utf-8",
        )

    print(
        f"Built {len(articles)} articles, {len(categories)} category pages, index, about, 404, sitemap."
    )


if __name__ == "__main__":
    main()
