"""Generate DevOps Handbook from the WordPress archive and new articles."""
import argparse
import json
import os
import re
import shutil
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from html import escape, unescape
from html.parser import HTMLParser
from editorial import TITLES, edit_article
from pathlib import Path
from urllib.parse import urlencode, urlsplit, unquote

ROOT = 'https://devopshandbook.ir'
DISCOUNT_URL = 'https://takhfifbazaar.ir/?' + urlencode({
    'utm_source': 'devopshandbook',
    'utm_medium': 'referral',
    'utm_campaign': 'footer',
    'utm_content': 'instant_deals',
})
EYE_MARKUP = ''
TAG_MANAGER = """<script>
window.dataLayer = window.dataLayer || [];
window.dataLayer.push({'gtm.start': Date.now(), event: 'gtm.js'});
</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-N4VHVVXR"></script>"""
PAGE_SIZE = 10
OUT = Path('dist')
CONTENT = Path('content')
POSTS = json.loads((CONTENT / 'posts-1.json').read_text())
CATEGORIES = {c['id']: c for c in json.loads((CONTENT / 'categories.json').read_text()) if c['count']}
TAGS = {t['id']: t for t in json.loads((CONTENT / 'tags.json').read_text()) if t['count']}
PRODUCTS = json.loads((CONTENT / 'products.json').read_text())
NEW_CONTENT = CONTENT / 'new'
NEW_POSTS = json.loads((NEW_CONTENT / 'index.json').read_text())
category_ids = {c['slug']: c['id'] for c in CATEGORIES.values()}
tag_ids = {t['slug']: t['id'] for t in TAGS.values()}
product_counts = {}


def assign_product(post, metadata):
    slug = metadata['category']
    name = PRODUCTS['products'][slug]
    category = category_ids.setdefault(slug, slug)
    entry = CATEGORIES.setdefault(category, {'id': category, 'slug': slug, 'count': 0})
    entry['name'] = name
    product_counts[category] = product_counts.get(category, 0) + 1
    post['categories'] = [category]

    if version := metadata.get('version'):
        version_slug = slug + '-' + version.replace('.', '-')
        version_tag = tag_ids.setdefault(version_slug, version_slug)
        TAGS.setdefault(version_tag, {'id': version_tag, 'slug': version_slug, 'name': f'{name} {version}'})
        if version_tag not in post['tags']:
            post['tags'].append(version_tag)
        post['version'] = version
        post['version_tag'] = version_tag


for post in POSTS:
    post['legacy_categories'] = post['categories']
    assign_product(post, PRODUCTS['archived'][str(post['id'])])

for item in NEW_POSTS:
    slug = item['slug']
    published = item['published']
    post = {
        'id': slug,
        'link': f'{ROOT}/{slug}/',
        'title': {'rendered': item['title']},
        'content': {'rendered': (NEW_CONTENT / f'{slug}.html').read_text()},
        'excerpt': {'rendered': ''},
        'date': published,
        'date_gmt': published,
        'modified_gmt': published,
        'tags': [],
        'cover': f'/assets/media/editorial/{slug}.webp',
        'cover_alt': item['alt'],
    }
    assign_product(post, item)
    POSTS.append(post)
POSTS.sort(key=lambda post: (post['date_gmt'], 'cover' in post), reverse=True)
MEDIA = json.loads((CONTENT / 'media.json').read_text())
MEDIA_PATHS = {unquote(urlsplit(k).path): v for k, v in MEDIA.items()}
DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def plain(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value)).split())


def path(post):
    return urlsplit(post['link']).path


def write(route, markup):
    file = OUT / unquote(route).lstrip('/')
    if route.endswith('/'):
        file /= 'index.html'
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(markup, encoding='utf-8')


def shell(title, description, route, body, image='', schema=None, markdown='', noindex=False):
    title = escape(title)
    canonical = ROOT + route
    image_meta = f'<meta property="og:image" content="{escape(ROOT + image if image.startswith("/") else image)}">' if image else ''
    structured = ''
    markdown_link = f'<link rel="alternate" type="text/markdown" href="{escape(markdown)}">' if markdown else ''
    robots = '<meta name="robots" content="noindex, follow">' if noindex else ''
    canonical_link = '' if noindex else f'<link rel="canonical" href="{escape(canonical)}">'
    if schema:
        data = json.dumps(schema, ensure_ascii=False).replace('<', '\\u003c')
        structured = f'<script type="application/ld+json">{data}</script>'
    return f'''<!doctype html>
<html lang="fa" dir="rtl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{escape(description, quote=True)}">
{canonical_link}{robots}{markdown_link}<meta property="og:title" content="{title}">
<meta property="og:url" content="{escape(canonical)}"><meta name="twitter:card" content="{'summary_large_image' if image else 'summary'}">
<meta property="og:type" content="{'article' if markdown else 'website'}">{image_meta}
<link rel="alternate" type="application/rss+xml" title="دفترچه دوآپس" href="/feed/index.xml">
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/site.css">
{TAG_MANAGER}
{structured}<script defer src="/assets/site.js"></script>{EYE_MARKUP}</head>
<body><a class="skip" href="#main">رفتن به محتوا</a>
<header class="top"><div class="wrap top-inner">
<a class="brand" href="/"><img src="/assets/mark.svg" alt="" width="38" height="38"><span>دفترچه دوآپس</span></a>
<nav aria-label="ناوبری اصلی"><a href="/#articles">مقاله‌ها</a><a href="/#topics">موضوعات</a><a href="/about-us/">درباره</a></nav>
<a class="header-search" href="/#search" aria-label="جست‌وجوی مقاله‌ها"><span class="magnifier"></span><span>جست‌وجو</span></a>
</div></header>
<main id="main">{body}</main>
<footer><div class="wrap footer-inner"><a class="brand" href="/"><img src="/assets/mark.svg" alt="" width="30" height="30">دفترچه دوآپس</a><nav class="footer-links" aria-label="پیوندهای فوتر"><a href="{escape(DISCOUNT_URL)}">تخفیف‌های لحظه‌ای</a><a class="rss" href="/feed/index.xml" dir="ltr">RSS</a></nav></div></footer>
</body></html>'''


def title(post):
    return TITLES.get(post["id"], plain(post["title"]["rendered"]))


def markdown_path(post):
    return path(post).rstrip('/') + '.md'


def author(post):
    return next((a['name'] for a in post.get('_embedded', {}).get('author', []) if 'name' in a), '')


def picture(post):
    if 'cover' in post:
        return post['cover']
    for medium in post.get('_embedded', {}).get('wp:featuredmedia', []):
        url = medium.get('source_url')
        if url:
            return MEDIA_PATHS.get(unquote(urlsplit(url).path), url)
    return ''


def article_body(post):
    if 'cover' in post:
        return post['content']['rendered']
    body = edit_article(post['content']['rendered'], post['id'])
    body = re.sub(r'<script\b[^>]*aparat\.com/embed/([\w-]+)[^>]*>\s*</script>',
                  r'<p><a href="https://www.aparat.com/v/\1">مشاهدهٔ ویدیو در آپارات</a></p>', body)
    body = re.sub(r'<script\b[^>]*>.*?</script>', '', body, flags=re.I | re.S)
    body = re.sub(r'https?://(?:www\.)?devopshandbook\.ir/wp-content/uploads/[^"\s\x27<>,]+',
                  lambda m: MEDIA_PATHS.get(unquote(urlsplit(unescape(m[0])).path), m[0]), body)
    body = re.sub(r'(?:https?://(?:www\.)?devopshandbook\.ir)?/papers/category/([\w-]+)/?|https?://(?:www\.)?devopshandbook\.ir/category/([\w-]+)/?',
                  lambda m: '/category/' + (m[1] or m[2]) + '/', body)
    body = body.replace('https://devopshandbook.ir/tag/ha-proxy/', '/tag/ha-proxy/')
    body = body.replace('https://devopshandbook.ir/papers/ha-proxy-lets-encrypt.html',
                        '/ha-proxy-lets-encrypt/')
    body = re.sub(r'(?<=<)div style="width: \d+px;" class="wp-video"', 'div class="wp-video"', body)
    body = re.sub(r' style="(?:font-weight: 400;(?: text-align: right;)?|padding-right: 40px;)"', '', body)
    body = re.sub(r'<p(?:\s[^>]*)?>(?:\s|&nbsp;|\u00a0|<br\s*/?>)*</p>', '', body)
    body = re.sub(r'<h([1-6])(?:\s[^>]*)?>(?:\s|&nbsp;|\u00a0|</?(?:span|strong)[^>]*>)*</h\1>', '', body)
    if post['id'] == 2605:
        body = re.sub(r'<(/?)h1(?=[ >])', r'<\1h2', body).replace('دانلوذ فایل', 'دانلود فایل')
    if post['id'] == 71:
        body = re.sub(r'<(/?)h4(?=[ >])', r'<\1h2', body).replace('kubernets cluser name', 'Kubernetes cluster name')
    if post['id'] == 2607:
        body = re.sub(r'<h4>(.*?)</h4>', lambda m: '<p>' + m[1] + '</p>' if len(plain(m[1])) > 80 else m[0], body, flags=re.S)
    return body


def topics(post):
    return [CATEGORIES[i] for i in post['categories'] if i in CATEGORIES]


def category_link(c):
    return '/category/' + c['slug'] + '/'


def category_pills(cats):
    return ''.join(f'<a class="pill" href="{category_link(c)}">{escape(c["name"])}</a>' for c in cats)


def date(post):
    value = post['date'][:10]
    return f'<time dir="ltr" datetime="{value}">{value.replace("-", "/").translate(DIGITS)}</time>'


def summary(post):
    paragraphs = re.findall(r'<p(?:\s[^>]*)?>(.*?)</p>', article_body(post), re.S)
    first = next((plain(p) for p in paragraphs if len(plain(p)) > 60), '')
    return first or plain(post['excerpt']['rendered'])


def card(post, lead=False):
    excerpt = summary(post)
    image = picture(post)
    visual = f'<img src="{escape(image)}" alt="" loading="lazy">' if image else '<span class="card-placeholder" dir="ltr">&gt;_</span>'
    css_class = "card card-lead" if lead else "card"
    return f'''<article class="{css_class}" data-post="{post['id']}">
<a class="card-image" href="{path(post)}" aria-label="{escape(title(post))}">{visual}</a>
<div class="card-body"><div class="meta">{category_pills(topics(post)[:1])}{date(post)}</div>
<h2><a href="{path(post)}">{escape(title(post))}</a></h2>
<p>{escape(excerpt)}</p></div></article>'''


HERO = """<section class="hero"><div class="wrap hero-inner">
<div class="intro"><h1>دفترچه دوآپس</h1>
<p class="lede">آموزش‌ها و تجربه‌هایی دربارهٔ زیرساخت، استقرار نرم‌افزار و اتوماسیون.</p></div>
<p class="hero-name" lang="en" dir="ltr">DevOps<br>Handbook</p>
</div></section>"""

def archive_route(page):
    return '/' if page == 1 else f'/page/{page}/'


def page_navigation(page, total):
    links = []
    for number in range(1, total + 1):
        label = str(number).translate(DIGITS)
        if number == page:
            links.append(f'<span class="pill" aria-current="page">{label}</span>')
        else:
            rel = 'prev' if number == page - 1 else 'next' if number == page + 1 else ''
            relation = f' rel="{rel}"' if rel else ''
            links.append(f'<a class="pill" href="{archive_route(number)}"{relation} aria-label="صفحهٔ {label}">{label}</a>')
    return '<nav class="pagination" aria-label="صفحه‌بندی مقاله‌ها">' + ''.join(links) + '</nav>'


def archive(posts, heading, route, home_page=None):
    home = home_page == 1
    pagination = ''
    search_cards = ''
    visible = posts
    if home_page is not None and len(posts) > PAGE_SIZE:
        start = (home_page - 1) * PAGE_SIZE
        visible = posts[start:start + PAGE_SIZE]
        pagination = page_navigation(home_page, (len(posts) + PAGE_SIZE - 1) // PAGE_SIZE)
        search_cards = '<template id="archive-search-cards">' + ''.join(map(card, posts)) + '</template>'
    cats = sorted(
        (c for c in CATEGORIES.values() if c['id'] in product_counts or category_link(c) == route),
        key=lambda c: (-product_counts.get(c['id'], 0), c['name']),
    )
    count = str(len(posts)).translate(DIGITS)
    featured = category_pills(cats[:4]).replace(f'href="{route}"', f'href="{route}" aria-current="page"')
    extra = category_pills(cats[4:]).replace(f'href="{route}"', f'href="{route}" aria-current="page"')
    cards = ''.join(card(post, lead=home and index == 0) for index, post in enumerate(visible))
    body = (HERO if home else '') + f'''<section class="wrap archive" id="articles">
<div class="archive-head"><div><h{'2' if home else '1'}>{heading}</h{'2' if home else '1'}><p>{count} مقاله</p></div>
<div class="search" role="search" hidden><span class="magnifier"></span><input id="search" type="search" placeholder="جست‌وجو در مقاله‌ها…" aria-label="جست‌وجو در مقاله‌ها"></div></div>
<nav class="topics" id="topics" aria-label="دسته‌بندی مقاله‌ها"><a class="pill" href="/#articles">همه</a>{featured}<details class="more-topics"><summary aria-label="موضوعات بیشتر" title="موضوعات بیشتر">…</summary><div class="topics">{extra}</div></details></nav>
<p id="results" role="status" hidden></p><div class="grid">{cards}</div>{pagination}{search_cards}</section>'''
    label = plain(heading)
    if route.startswith('/category/'):
        label = 'دستهٔ ' + label
    elif route.startswith('/tag/'):
        label = 'برچسب ' + label
    page_title = 'دفترچه دوآپس' if home else label + ' | دفترچه دوآپس'
    description = ('آموزش و تجربه‌های عملی دوآپس' if home
                   else f'{count} مقاله در {label} از دفترچه دوآپس')
    return shell(page_title, description, route, body)


def article(post):
    image = picture(post)
    content = article_body(post)
    markdown = markdown_path(post)
    duplicated = f'src="{image}"' in content
    has_video = '<video ' in content
    hero = (f'<img class="article-cover" src="{escape(image)}" alt="{escape(post.get('cover_alt', ''))}" decoding="async">'
            if image and not duplicated and not has_video else '')
    if has_video and image:
        content = content.replace('<video ', f'<video poster="{escape(image)}" ', 1)
    name = author(post)
    credit = f'<span>{escape(name)}</span>' if name else ''
    version_link = ''
    if post.get('version'):
        tag = TAGS[post['version_tag']]
        version_link = f'<a class="pill" href="/tag/{tag["slug"]}/" rel="tag" dir="ltr">{escape(tag["name"])}</a>'
    body = f'''<article class="wrap reading"><nav class="breadcrumb" aria-label="مسیر صفحه"><a href="/">خانه</a><span aria-hidden="true">/</span><a href="/#articles">مقاله‌ها</a></nav>
<header class="article-head"><div class="meta">{category_pills(topics(post))}{version_link}</div><h1>{escape(title(post))}</h1>
<div class="meta byline">{credit}{date(post)}<a class="markdown-link" href="{markdown}" type="text/markdown">نسخهٔ Markdown</a></div></header>{hero}
<div class="prose">{content}</div>
<p class="back"><a class="pill" href="/#articles">همهٔ مقاله‌ها</a></p></article>'''
    description = summary(post)[:180]
    schema = {'@context': 'https://schema.org', '@type': 'BlogPosting',
              'headline': title(post), 'description': description, 'inLanguage': 'fa',
              'datePublished': publication_date(post, 'date_gmt'),
              'dateModified': publication_date(post, 'modified_gmt'),
              'mainEntityOfPage': {'@type': 'WebPage', '@id': post['link']}, 'url': post['link'],
              'encoding': {'@type': 'MediaObject', 'encodingFormat': 'text/markdown',
                           'contentUrl': ROOT + markdown},
              'publisher': {'@type': 'Organization', 'name': 'دفترچه دوآپس', 'url': ROOT}}
    schema['articleSection'] = topics(post)[0]['name']
    if post.get('version'):
        schema['keywords'] = [TAGS[post['version_tag']]['name']]
    if name:
        schema['author'] = {'@type': 'Person', 'name': name}
    if image:
        schema['image'] = ROOT + image if image.startswith('/') else image
    breadcrumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'دفترچه دوآپس', 'item': ROOT + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': title(post), 'item': post['link']},
    ]}
    return shell(title(post) + ' | دفترچه دوآپس', description, path(post), body,
                 image, schema=[schema, breadcrumb], markdown=markdown)


def publication_date(post, field):
    return post[field] + 'Z'



def feeds():
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    dates = {path(post): publication_date(post, 'modified_gmt') for post in POSTS}
    archives = [archive_route(page) for page in range(1, (len(POSTS) + PAGE_SIZE - 1) // PAGE_SIZE + 1)]
    for route in [*archives, '/about-us/', '/videos/', '/subscribe/', *map(path, POSTS), *map(category_link, CATEGORIES.values()), *('/tag/' + t['slug'] + '/' for t in TAGS.values())]:
        entry = ET.SubElement(sitemap, 'url')
        ET.SubElement(entry, 'loc').text = ROOT + route
        if route in dates:
            ET.SubElement(entry, 'lastmod').text = dates[route]
    write('/sitemap.xml', ET.tostring(sitemap, encoding='unicode', xml_declaration=True))
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    for key, value in {'title': 'دفترچه دوآپس', 'description': 'مجله‌ای برای دوآپس‌ها', 'link': ROOT, 'language': 'fa'}.items():
        ET.SubElement(channel, key).text = value
    from email.utils import format_datetime
    from datetime import datetime, timezone
    for post in POSTS:
        item = ET.SubElement(channel, 'item')
        date_gmt = datetime.fromisoformat(post['date_gmt']).replace(tzinfo=timezone.utc)
        for key, value in {'title': title(post), 'link': post['link'], 'guid': post['link'],
                           'description': summary(post), 'pubDate': format_datetime(date_gmt)}.items():
            ET.SubElement(item, key).text = value
        ET.SubElement(item, 'category').text = topics(post)[0]['name']
    xml = ET.tostring(rss, encoding='unicode', xml_declaration=True)
    write('/feed/index.xml', xml)


def eye_markup():
    local_config = Path('.env.eye.json')
    saved = json.loads(local_config.read_text()) if local_config.is_file() else {}
    config = {name: os.getenv(variable, saved.get(variable, '')).strip() for name, variable in (
        ('endpoint', 'EYE_ENDPOINT'), ('tenant', 'EYE_TENANT'), ('apiKey', 'EYE_INGEST_KEY'),
    )}
    if not any(config.values()):
        return ''
    if not all(config.values()):
        raise SystemExit('Eye requires EYE_ENDPOINT, EYE_TENANT, and EYE_INGEST_KEY together.')
    endpoint = config['endpoint'].rstrip('/')
    parsed = urlsplit(endpoint)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.query or parsed.fragment:
        raise SystemExit('EYE_ENDPOINT must be an HTTPS URL without credentials, query, or fragment.')
    return ('<script defer src="https://cdn.jsdelivr.net/gh/arashrasoulzadeh/eye@cdn/eye.min.js"></script>'
            f'<script defer src="/assets/eye.js" data-endpoint="{escape(endpoint)}"'
            f' data-tenant="{escape(config["tenant"])}" data-ingest-key="{escape(config["apiKey"])}"></script>')


def main():
    shutil.copytree('static', OUT / 'assets')
    for page in range(1, max(1, (len(POSTS) + PAGE_SIZE - 1) // PAGE_SIZE) + 1):
        route = archive_route(page)
        heading = 'آخرین مقاله‌ها' if page == 1 else f'مقاله‌ها، صفحهٔ {str(page).translate(DIGITS)}'
        write(route, archive(POSTS, heading, route, home_page=page))
    for post in POSTS:
        write(path(post), article(post))
    for category in CATEGORIES.values():
        members = [p for p in POSTS if category['id'] in p['categories']]
        if not members:
            members = [p for p in POSTS if category['id'] in p.get('legacy_categories', [])]
        write(category_link(category), archive(members, escape(category['name']), category_link(category)))
    for tag in TAGS.values():
        members = [p for p in POSTS if tag['id'] in p['tags']]
        route = '/tag/' + tag['slug'] + '/'
        write(route, archive(members, escape(tag['name']), route))
    video_posts = [p for p in POSTS if re.search(r'<video\b|aparat\.com/embed/', p['content']['rendered'])]
    write('/videos/', archive(video_posts, 'ویدیوها', '/videos/'))
    about = '<section class="wrap reading"><h1>دربارهٔ دفترچه دوآپس</h1><p>دفترچه دوآپس مجموعه‌ای فارسی از آموزش‌ها و تجربه‌های عملی دربارهٔ ابزارهای دوآپس، مدیریت زیرساخت و استقرار نرم‌افزار است.</p><p>سردبیر <a class="editor-link" href="https://meetarash.ir/">آرش رسول زاده</a></p><p><a class="pill" href="/#articles">مرور مقاله‌ها</a> <a class="pill" href="/feed/index.xml">اشتراک RSS</a></p></section>'
    write('/about-us/', shell('دربارهٔ دفترچه دوآپس', 'دربارهٔ مجلهٔ فارسی دفترچه دوآپس', '/about-us/', about))
    subscribe = '<section class="wrap reading"><h1>دنبال‌کردن دفترچه دوآپس</h1><p>برای دریافت نوشته‌ها، خوراک دفترچه دوآپس را به برنامهٔ RSS‌خوان خود اضافه کنید.</p><a class="pill" href="/feed/index.xml">خوراک RSS</a></section>'
    write('/subscribe/', shell('دنبال‌کردن دفترچه دوآپس', 'خوراک RSS دفترچه دوآپس', '/subscribe/', subscribe))
    write('/404.html', shell('صفحه پیدا نشد | دفترچه دوآپس', 'صفحه پیدا نشد', '/404.html',
          '<section class="wrap archive"><h1>صفحه پیدا نشد</h1><a class="primary" href="/">صفحهٔ اصلی</a></section>', noindex=True))
    write('/assets/search.json', json.dumps({p['id']: ' '.join([title(p), plain(p['excerpt']['rendered']),
          plain(re.sub(r'<script\b.*?</script>', '', p['content']['rendered'], flags=re.S)),
          *(c['name'] for c in topics(p)),
          TAGS[p['version_tag']]['name'] if p.get('version') else '']) for p in POSTS}, ensure_ascii=False))
    feeds()
    agent_files()
    redirects()
    write('/feed/', f'<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>خوراک دفترچه دوآپس</title><link rel="alternate" type="application/rss+xml" href="/feed/index.xml"><meta http-equiv="refresh" content="0;url=/feed/index.xml">{TAG_MANAGER}<a href="/feed/index.xml">خوراک RSS</a>')
    write('/robots.txt', f'User-agent: *\nAllow: /\nSitemap: {ROOT}/sitemap.xml\n')


class TextArticle(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.pre = False
        self.links = []
        self.lists = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('ol', 'ul'):
            self.lists.append([tag, 0])
            self.parts.append('\n\n')
        elif tag in ('p', 'blockquote', 'figcaption'):
            self.parts.append('\n\n')
        elif tag in ('h1', 'h2', 'h3', 'h4'):
            self.parts.append('\n\n' + '#' * max(2, int(tag[1])) + ' ')
        elif tag == 'br':
            self.parts.append('\n')
        elif tag == 'li':
            marker = '-'
            if self.lists and self.lists[-1][0] == 'ol':
                self.lists[-1][1] += 1
                marker = f'{self.lists[-1][1]}.'
            self.parts.append(f'\n{"  " * max(0, len(self.lists) - 1)}{marker} ')
        elif tag == 'pre':
            self.pre = True
            language = attrs.get('data-enlighter-language', '')
            language = language if re.fullmatch(r'[a-zA-Z0-9_+-]+', language) else ''
            self.parts.append(f'\n\n```{language}\n')
        elif tag == 'a':
            self.links.append(attrs.get('href', ''))
            self.parts.append('[')
        elif tag in ('img', 'source') and attrs.get('src'):
            url = attrs['src']
            marker = '!' if tag == 'img' and '/media/editorial/' in url else ''
            self.parts.append(f'\n{marker}[{attrs.get("alt") or "پیوست"}]({ROOT + url if url.startswith("/") else url})\n')

    def handle_endtag(self, tag):
        if tag == 'pre':
            self.pre = False
            self.parts.append('\n```\n\n')
        elif tag in ('ol', 'ul') and self.lists:
            self.lists.pop()
            self.parts.append('\n')
        elif tag == 'a' and self.links:
            target = self.links.pop()
            self.parts.append(f']({ROOT + target if target.startswith("/") else target})')
        elif tag in ('p', 'h1', 'h2', 'h3', 'h4', 'blockquote', 'figcaption'):
            self.parts.append('\n')

    def handle_data(self, data):
        self.parts.append(data if self.pre else re.sub(r'\s+', ' ', data))


def agent_files():
    links = ['# دفترچه دوآپس', '', '> مقاله‌های فارسی دربارهٔ دوآپس و زیرساخت.', '', '## مقاله‌ها', '']
    catalog = []
    for post in POSTS:
        text_route = markdown_path(post)
        parser = TextArticle()
        parser.feed(article_body(post))
        info = {'title': title(post), 'url': post['link'], 'markdown': ROOT + text_route,
                'published': publication_date(post, 'date_gmt'), 'author': author(post),
                'description': summary(post)[:240], 'categories': [c['name'] for c in topics(post)]}
        category = topics(post)[0]
        taxonomy = f'دسته‌بندی: [{category["name"]}]({ROOT + category_link(category)})\n\n'
        if post.get('version'):
            tag = TAGS[post['version_tag']]
            info['version'] = post['version']
            info['tags'] = [tag['name']]
            taxonomy += f'برچسب نسخه: [{tag["name"]}]({ROOT}/tag/{tag["slug"]}/)\n\n'
        catalog.append(info)
        cover = ''
        if 'cover' in post and f'src="{post["cover"]}"' not in post['content']['rendered']:
            cover = f'![{post["cover_alt"]}]({ROOT + post["cover"]})\n\n'
        markdown = (f'# {info["title"]}\n\nنشانی اصلی: {info["url"]}\n\n'
                    f'نویسنده: {info["author"]}\n\nتاریخ: {info["published"]}\n\n'
                    + taxonomy + cover + ''.join(parser.parts).strip() + '\n')
        write(text_route, markdown)
        write('/articles' + text_route, markdown)
        links.append(f'- [{info["title"]}]({info["markdown"]}): {info["description"]}')
    links.extend(['', '## Optional', '', f'- [فهرست JSON]({ROOT}/articles.json)',
                  f'- [نقشهٔ سایت]({ROOT}/sitemap.xml)', f'- [خوراک RSS]({ROOT}/feed/index.xml)'])
    write('/llms.txt', '\n'.join(links) + '\n')
    write('/articles.json', json.dumps(catalog, indent=2, ensure_ascii=False))


def redirects():
    aliases = {'/home-1/': '/', '/all-posts/': '/', '/page/1/': '/',
               '/wp-sitemap.xml': '/sitemap.xml', '/sitemap_index.xml': '/sitemap.xml',
               '/feed/': '/feed/index.xml'}
    for post in POSTS:
        if 'cover' not in post:
            aliases['/papers' + path(post).rstrip('/') + '.html'] = path(post)
    for category in CATEGORIES.values():
        if isinstance(category['id'], int):
            route = category_link(category)
            aliases['/papers' + route] = route
    apache = ['DirectoryIndex index.html', 'ErrorDocument 404 /404.html',
              '<IfModule mod_mime.c>', 'AddType text/markdown .md', '</IfModule>',
              '<IfModule mod_rewrite.c>',
              'RewriteEngine On']
    nginx = ['location ~ ^/(?:articles/)?[^/]+\\.md$ { default_type text/markdown; try_files $uri =404; }']
    for old, new in aliases.items():
        pattern = re.escape(old.strip('/'))
        apache.append(f'RewriteRule ^{pattern}/?$ {new} [R=301,L]')
        nginx.append(f'location ~ ^/{pattern}/?$ {{ return 301 {new}; }}')
    for post in POSTS:
        if 'cover' in post:
            continue
        nginx.append(f'if ($request_uri = "/?p={post["id"]}") {{ return 301 {path(post)}; }}')
        apache.extend([f'RewriteCond %{{QUERY_STRING}} ^p={post["id"]}$',
                       f'RewriteRule ^$ {path(post)} [R=301,L,QSD]'])
    apache.append('</IfModule>')
    write('/.htaccess', '\n'.join(apache) + '\n')
    Path('nginx-redirects.conf').write_text('\n'.join(nginx) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', default='dist', choices=('dist', 'output'))
    parser.add_argument('--zip', action='store_true', help='also create the upload archive')
    args = parser.parse_args()
    target = Path(args.directory)
    EYE_MARKUP = eye_markup()
    with TemporaryDirectory(prefix='.build-', dir='.') as stage:
        OUT = Path(stage) / 'site'
        main()
        OUT.chmod(0o755)
        for entry in OUT.rglob('*'):
            entry.chmod(0o755 if entry.is_dir() else 0o644)
        if args.zip:
            archive = Path(shutil.make_archive(str(Path(stage) / 'upload'), 'zip', root_dir=OUT))
            archive.chmod(0o644)
        backup = Path(stage) / 'previous'
        if target.exists():
            target.rename(backup)
        try:
            OUT.rename(target)
        except OSError:
            if backup.exists():
                backup.rename(target)
            raise
        if args.zip:
            archive.replace('devopshandbook-static.zip')
