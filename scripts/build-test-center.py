#!/usr/bin/env python3
"""Validate the shared question bank and generate the localized testing center."""
from collections import Counter
import hashlib
from html import escape
import json
import re
import runpy
import sys

sys.dont_write_bytecode = True
from ai_resources import BASE, ROOT, Parser, integrate, strip_integration
from url_routes import (build_route_registry, html_path, normalize_html_urls,
                        normalize_sitemap_urls)

CATALOG = json.loads((ROOT / 'content/testing/catalog.json').read_text())
BANK = json.loads((ROOT / 'content/testing/bank.json').read_text())
TESTS = CATALOG['tests']
LEVELS = CATALOG['levels']
LOCALES = CATALOG['locales']
ALLOCATION = CATALOG['allocation']
CATEGORIES = {'R': 'reading', 'G': 'grammar', 'V': 'vocabulary', 'C': 'communication'}
BANK_COUNTS = {'A1': 40, 'A2': 40, 'B1': 120, 'B2': 120}
ROUTE_REGISTRY = {}
ORG = {'@id': BASE + '/#organization'}
BANK_ASSETS = '/scripts/testing-data/'
START, END = '<!-- TEST CENTER START -->', '<!-- TEST CENTER END -->'
ICON = ('<svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M9 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3"/>'
        '<rect x="9" y="2" width="6" height="5" rx="1"/><path d="m8 14 3 3 5-6"/></svg>')
ICON_PATHS = {
    'cap': '<path d="m2 9 10-5 10 5-10 5-10-5Zm4 2v5c3 3 9 3 12 0v-5m4-2v7"/>',
    'chart': '<path d="M3 21v-7h4v7Zm7 0V9h4v12Zm7 0V3h4v18Z"/>',
    'bolt': '<path d="M13 2 3 14h8l-1 8 11-12h-8l1-8Z"/>',
    'check': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    'guest': '<circle cx="10" cy="7" r="4"/><path d="M3 21v-2a7 7 0 0 1 11-6m3 3 5 5m0-5-5 5"/>',
    'phone': '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}
TESTING_PHOTO = '/img/testing-center-606.webp'
TESTING_SRCSET = '/img/testing-center-480.webp 480w, /img/testing-center-606.webp 606w'


def icon(name):
    return ('<svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            + ICON_PATHS[name] + '</svg>')


def approved_bank():
    questions = BANK['questions']
    ids = set()
    for q in questions:
        match = re.fullmatch(r'([AB][12])-([RGVC])\d{2}', q['id'])
        option_ids = {option['id'] for option in q['options']}
        if (not match or q['id'] in ids or q['level'] != match[1] or q['category'] != CATEGORIES[match[2]]
                or len(q['options']) != 4 or len(option_ids) != 4
                or len({option['text'] for option in q['options']}) != 4
                or q['correctAnswerId'] != q['options'][0]['id'] or not q['question']
                or not all(option['id'] and option['text'] for option in q['options'])
                or any(not q['explanation'].get(lang) for lang in LOCALES)
                or q['reviewStatus'] != 'approved'):
            raise ValueError(f'Invalid testing question: {q["id"]}')
        ids.add(q['id'])
    counts = Counter(q['level'] for q in questions)
    if counts != BANK_COUNTS:
        raise ValueError(f'Unexpected testing bank totals: {dict(counts)}')
    categories = Counter((q['level'], q['category']) for q in questions)
    for key, allocation in ALLOCATION.items():
        test = TESTS[key]
        levels = LEVELS if test['type'] == 'placement' else [test['level']]
        if len(levels) * sum(allocation.values()) != test['count']:
            raise ValueError(f'Invalid allocation total for {key}')
        for level in levels:
            for category, count in allocation.items():
                if categories[level, category] < count:
                    raise ValueError(f'Insufficient {level} {category} questions for {key}')
    return questions


def ld(data):
    return '<script type="application/ld+json">' + json.dumps(
        {'@context': 'https://schema.org', **data}, ensure_ascii=False, indent=2
    ).replace('<', '\\u003c') + '</script>'


def route(lang, test_id=None):
    base = LOCALES[lang]['base']
    return base + TESTS[test_id][lang]['slug'] + '/' if test_id else base


def section(title, content, soft=False, description='', modifier=''):
    cls = 'section section--soft' if soft else 'section'
    if modifier:
        cls += ' ' + modifier
    subtitle = f'<p class="section__subtitle">{escape(description)}</p>' if description else ''
    return f'<section class="{cls}"><div class="container"><h2 class="section__title">{escape(title)}</h2>{subtitle}{content}</div></section>'


def cta(l):
    title, copy, button = map(escape, l['cta'])
    return (f'<section class="section section--cta testing-cta" data-testing-cta><div class="container">'
            f'<h2 class="section__title">{title}</h2><p class="section__subtitle">{copy}</p>'
            f'<a class="btn btn--primary" href="{l["programs"]}">{button}</a></div></section>')


def exam_card(l):
    title, copy, button = map(escape, l['examCard'])
    return (f'            <article class="exam-direction">\n'
            f'              <a class="exam-direction__link" href="{l["base"]}" aria-labelledby="direction-testing-title">\n'
            f'                <img class="exam-direction__image" src="{TESTING_PHOTO}" srcset="{TESTING_SRCSET}" '
            f'sizes="(max-width: 520px) calc(100vw - 38px), (max-width: 899px) 480px, 360px" '
            f'width="606" height="375" loading="lazy" decoding="async" alt="{escape(l["examImageAlt"])}">\n'
            f'                <div class="exam-direction__body">\n'
            f'                  <h3 id="direction-testing-title">{title}</h3>\n'
            f'                  <p>{copy}</p>\n'
            f'                  <span class="btn btn--primary exam-direction__cta">{button}</span>\n'
            '                </div>\n              </a>\n            </article>\n')


def exam_page(l):
    source = (ROOT / html_path(l['examsPath'])).read_text()
    # Replace the owned third card on rebuilds and keep both existing cards verbatim.
    source = re.sub(r'^ +<article class="exam-direction">\n[^\n]*aria-labelledby="direction-testing-title".*?</article>\n',
                    '', source, flags=re.M | re.S)
    start = source.index('<div class="exam-directions">')
    cards = list(re.finditer(r'</article>', source[start:]))
    offset = start + cards[1].end()
    return source[:offset] + '\n' + exam_card(l).rstrip('\n') + source[offset:]


def blog_quizzes(blog_articles, lang):
    for article in blog_articles:
        ident = article['id']
        data = article[lang]
        widget = article.get('widget', 'introduction')
        fragment = Parser((ROOT / f'content/blog/{ident}-{lang}.html').read_text()).root
        if not any(node.attrs.get('data-quiz') for node in fragment.all()):
            continue
        path = ROOT / f'scripts/{widget}-data.js'
        quiz = json.loads(path.read_text().removeprefix('export const quizData = ').strip().removesuffix(';'))
        yield data, quiz, '/' + path.relative_to(ROOT).as_posix()


def themed_cards(lang, blog_articles):
    l = LOCALES[lang]
    cards = []
    tests = []
    for data, quiz, module in blog_quizzes(blog_articles, lang):
        if lang == 'uk':
            count_label, minutes, error = 'запитань', 'хв', 'Тест не завантажився. Відкрийте статтю або спробуйте ще раз.'
        else:
            count_label, minutes, error = 'вопросов', 'мин', 'Тест не загрузился. Откройте статью или попробуйте ещё раз.'
        count = len(quiz['questions'])
        estimate = quiz.get('estimatedMinutes', max(1, round(count / 2)))
        duration = quiz.get('durationLabel', {}).get(lang, f'≈ {estimate} {minutes}')
        kind = 'Тематичний тест' if lang == 'uk' else 'Тематический тест'
        level = ' · ' + escape(quiz['level']) if quiz.get('level') else ''
        url = '/' + data['path']
        name = quiz['title'][lang] if quiz.get('cardDescription') else data.get('card_title', data['title'])
        description = quiz.get('cardDescription', {}).get(lang, data['card'])
        anchor = 'topic-' + quiz['id']
        tests.append({
            'id': quiz['id'], 'status': 'available', 'category': quiz.get('category', data['category']),
            'questionSource': BASE + module, 'title': name, 'description': description, 'url': BASE + route(lang) + '#' + anchor, 'article': BASE + url,
            'questionLanguage': lang, 'type': 'topic', 'questionCount': count, 'estimatedMinutes': estimate,
            'modes': ['learn'], 'isAccessibleForFree': True, 'registrationRequired': False,
            'methodology': l['topicMethod'], 'limitations': l['disclaimer'],
            **({'level': quiz['level']} if quiz.get('level') else {}),
        })
        cards.append(f'<article class="card testing-card" id="{anchor}"><div class="testing-card-icon">{ICON}</div><h3>{escape(name)}</h3>'
                     f'<p>{escape(description)}</p><p class="testing-card-meta">{icon("clock")}{count} {count_label} · {duration}{level} · {kind}</p>'
                     f'<div class="testing-card-actions"><details data-topic-module="{module}" data-error="{escape(error)}">'
                     f'<summary class="btn btn--primary" aria-label="{l["startTheme"]}: {escape(name)}">{l["startTheme"]}</summary>'
                     '<div class="learning-widget" data-topic-quiz></div></details>'
                     f'<a class="testing-text-link" href="{url}" aria-label="{l["readArticle"]}: {escape(name)}">{l["readArticle"]}</a></div></article>')
    return '<div class="cards testing-grid testing-topics-grid">' + ''.join(cards) + '</div>', tests


def faq(lang):
    l = LOCALES[lang]
    pairs = l['faq']
    items = ''.join(f'<details class="faq__item"><summary class="faq__question" aria-controls="testing-faq-{i}">{escape(q)}</summary>'
                    f'<p class="faq__answer" id="testing-faq-{i}">{escape(a)}</p></details>'
                    for i, (q, a) in enumerate(pairs, 1))
    schema = {'@type': 'FAQPage', 'inLanguage': lang,
              'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in pairs]}
    return section(l['faqTitle'], f'<div class="faq__list">{items}</div>', soft=True), schema


def main_cards(lang):
    l = LOCALES[lang]
    cards = []
    icons = {'b1': 'cap', 'b2': 'cap', 'placement': 'chart', 'quick': 'bolt'}
    for key, test in TESTS.items():
        data = test[lang]
        label = data['button']
        badge = l['training'] if key == 'quick' else test['level']
        cards.append(f'<article class="card testing-card"><div class="testing-card-icon">{icon(icons[key])}'
                     f'<span class="testing-card-level">{escape(badge)}</span></div><h3>{escape(data["cardTitle"])}</h3>'
                     f'<p>{escape(data["cardDescription"])}</p><div class="testing-card-actions">'
                     f'<p class="testing-card-meta">{icon("clock")}{escape(data["duration"])}</p>'
                     f'<a class="btn btn--primary" href="{route(lang,key)}" aria-label="{escape(label)}: {escape(data["cardTitle"])}">{escape(label)}</a></div></article>')
    return '<div class="cards testing-grid testing-main-grid">' + ''.join(cards) + '</div>'


def testing_hero(title, description, l, test_id):
    copy = f'<h1 class="hero__title">{escape(title)}</h1><p class="hero__subtitle">{escape(description)}</p>'
    if test_id:
        return f'<section class="hero testing-hero"><div class="container">{copy}</div></section>'
    benefits = ''.join(f'<li>{icon(symbol)}{escape(text)}</li>'
                       for symbol, text in zip(('check', 'guest', 'bolt', 'phone'), l['benefits'], strict=True))
    return ('<section class="hero testing-hero testing-hero-home">'
            '<div class="testing-hero-art" aria-hidden="true">'
            '<img class="testing-hero-photo" src="/img/testing-hero-1200.webp" '
            'srcset="/img/testing-hero-640.webp 640w, /img/testing-hero-1200.webp 1200w" '
            'sizes="(min-width: 901px) 680px, 100vw" width="1200" height="664" alt="" fetchpriority="high" decoding="async">'
            '</div>'
            '<div class="container testing-hero-inner"><div class="hero__content">'
            f'{copy}<ul class="testing-benefits">{benefits}</ul>'
            '</div></div></section>')


def breadcrumbs(lang, test_id):
    l = LOCALES[lang]
    return [('/' if lang == 'uk' else '/ru/', l['home']), (l['examsPath'], l['examsName']), (route(lang), l['sectionName'])] + (
        [(route(lang,test_id), TESTS[test_id][lang]['title'])] if test_id else []
    )


def breadcrumb_html(crumbs, lang):
    label = 'Навігаційний шлях' if lang == 'uk' else 'Навигационный путь'
    links = ''.join(f'<li><a href="{url}">{escape(name)}</a></li>' for url, name in crumbs[:-1])
    return f'<nav class="container exam-breadcrumbs" aria-label="{label}"><ol>{links}<li><span aria-current="page">{escape(crumbs[-1][1])}</span></li></ol></nav>'


def render_page(lang, source, test_id, blog_articles, runtime, bank_size):
    l = LOCALES[lang]
    pairs = {key: BASE + route(key, test_id) for key in LOCALES}
    url = pairs[lang]
    crumbs = breadcrumbs(lang, test_id)
    discovery = {}
    prep_links = ' · '.join(f'<a href="{href}">{escape(label)}</a>' for href, label in l['prepLinks'])
    schemas = [{'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': label, 'item': BASE + path}
        for i, (path, label) in enumerate(crumbs, 1)
    ]}]
    if test_id:
        test = TESTS[test_id]
        data = test[lang]
        title, seo = data['title'], data['seo']
        description = data['meta']
        hero_copy = data['description']
        methodology = l['methods'][test['type']].format(timer=test.get('timer'))
        body = section(l['sectionName'], f'<p>{escape(data["duration"])}</p><p>{escape(methodology)}</p>'
                       f'<p>{escape(l["disclaimer"])}</p>'
                       f'<p><a href="{l["base"]}">{l["chooseTest"]}</a> · '
                       f'<a href="{l["examsPath"]}">{l["examsName"]}</a> · {prep_links}</p>')
        quiz = {'@type': 'Quiz', '@id': url + '#quiz', 'name': title, 'description': description,
                'url': url, 'inLanguage': [lang, 'pl'], 'educationalLevel': test['level'],
                'learningResourceType': 'Quiz', 'isAccessibleForFree': True, 'provider': ORG,
                'timeRequired': f'PT{test["minutes"]}M'}
        schemas.append(quiz)
        body = ('<section class="section section--soft"><div class="container"><div data-testing-app></div>'
                '<noscript>' + ('Увімкніть JavaScript, щоб пройти тест.' if lang == 'uk' else 'Включите JavaScript, чтобы пройти тест.')
                + '</noscript></div></section>') + body
    else:
        title = l['title']
        seo = l['seo']
        description = l['heroMeta'].format(count=bank_size)
        hero_copy = l['intro']
        faq_html, faq_data = faq(lang)
        theme_cards, themes = themed_cards(lang, blog_articles)
        discovery = {'bankQuestionCount': bank_size, 'tests': themes}
        schemas.append(faq_data)
        body = (section(l['testHeading'], main_cards(lang), soft=True, modifier='testing-main-section')
                + section(l['thematicTitle'], theme_cards, description=l['thematicIntro'])
                + section(l['infoTitle'], f'<p>{escape(l["info"])}</p><p>{escape(l["bankSize"].format(count=bank_size))}</p>'
                          f'<p><a href="{l["examsPath"]}">{l["examsName"]}</a> · {prep_links}</p>')
                + faq_html)
    webpage = {'@type': 'WebPage' if test_id else 'CollectionPage', '@id': url + '#webpage',
               'url': url, 'name': title, 'description': description, 'inLanguage': lang}
    if test_id:
        webpage['mainEntity'] = {'@id': url + '#quiz'}
    else:
        webpage['hasPart'] = [
            {'@type': 'Quiz', '@id': theme['url'], 'name': theme['title'], 'url': theme['url'],
             'inLanguage': [lang, 'pl'], 'provider': ORG, 'isAccessibleForFree': True,
             'learningResourceType': 'Quiz', 'timeRequired': f'PT{theme["estimatedMinutes"]}M',
             **({'educationalLevel': theme['level']} if 'level' in theme else {})}
            for theme in themes
        ] + [{'@id': BASE + route(lang, key) + '#quiz'} for key in TESTS]
    schemas.append(webpage)

    hero = testing_hero(title, hero_copy, l, test_id)
    before, _, after = strip_integration(source).partition('<main>')
    _, _, tail = after.partition('</main>')
    head, _, chrome = before.partition('</head>')
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
    head = re.sub(r'<meta\b[^>]*(?:name="(?:description|robots|twitter:[^"]+)"|property="og:[^"]+")[^>]*>', '', head, flags=re.S)
    head = re.sub(r'<link\b[^>]*(?:rel="canonical"|hreflang=)[^>]*>', '', head, flags=re.S)
    head = re.sub(r'<title>.*?</title>', lambda _: f'<title>{escape(seo)}</title>', head, flags=re.S)
    head += f'<meta name="description" content="{escape(description)}">\n<link rel="canonical" href="{url}">\n'
    for key, target in {**pairs, 'x-default': pairs['uk']}.items():
        head += f'<link rel="alternate" hreflang="{key}" href="{target}">\n'
    for key, value in {'type': 'website', 'site_name': 'Expres Polish', 'title': seo, 'description': description, 'url': url,
                       'image': BASE + '/img/testing-hero-1200.webp', 'image:width': '1200', 'image:height': '664',
                       'locale': 'uk_UA' if lang == 'uk' else 'ru_RU', 'locale:alternate': 'ru_RU' if lang == 'uk' else 'uk_UA'}.items():
        head += f'<meta property="og:{key}" content="{escape(value)}">\n'
    head += '<link rel="stylesheet" href="/styles/testing.css">\n'
    head += '<link rel="stylesheet" href="/styles/learning-widgets.css">\n'
    module = 'testing-app.js' if test_id else 'testing-topics.js'
    head += f'<script type="module" src="/scripts/{module}"></script>\n'
    if test_id:
        config = {**runtime, 'id': test_id, 'type': test['type'], 'level': test['level'], 'count': test['count'],
                  'allocation': ALLOCATION.get(test_id), 'timer': test.get('timer'), 'title': title,
                  'startLabel': data['button'], 'duration': data['duration'], 'home': l['base'],
                  'disclaimer': l['disclaimer']}
        head += '<script id="testing-config" type="application/json">' + json.dumps(config, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n'
        discovery = {'test': {
            'questionLanguage': 'pl', 'level': test['level'], 'type': test['type'],
            'questionCount': test['count'], 'duration': data['duration'],
            'modes': ['learn', 'exam'] if test['type'] == 'practice' else
                     ['placement'] if test['type'] == 'placement' else ['learn'],
            'isAccessibleForFree': True, 'registrationRequired': False,
            'methodology': methodology, 'limitations': l['disclaimer'],
        }}
    if discovery:
        head += '<script id="testing-discovery" type="application/json">' + json.dumps(discovery, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n'
    head += '\n'.join(ld(schema) for schema in schemas)
    chrome = chrome.replace('class="has-social-menu exam-page"', 'class="has-social-menu exam-page testing-page"')
    def switch(match):
        links = match[0]
        for key in LOCALES:
            current = ' aria-current="page"' if key == lang else ''
            links = re.sub(r'<a\b[^>]*\blang="' + key + r'"[^>]*>',
                           f'<a href="{route(key,test_id)}" lang="{key}"{current}>', links)
        return links
    chrome = re.sub(r'<div class="language-switcher"[^>]*>.*?</div>', switch, chrome, flags=re.S)
    chrome = re.sub(r'(<a href="' + re.escape(l['examsPath']) + r'")\s+aria-current="page"', r'\1', chrome)
    page = head + '\n</head>' + chrome + '<main>' + breadcrumb_html(crumbs, lang) + hero + body + cta(l) + '</main>' + tail
    page = integrate(page, html_path(route(lang,test_id)))
    return normalize_html_urls(page, source=html_path(route(lang,test_id)),
                               base_url=url, routes=ROUTE_REGISTRY)


def outputs():
    global ROUTE_REGISTRY
    questions = approved_bank()
    articles = runpy.run_path(str(ROOT / 'scripts/build-blog.py'))['ARTICLES']
    sitemap_source = (ROOT / 'sitemap.xml').read_text()
    extra_urls = [BASE + route(lang, test_id) for lang in LOCALES for test_id in (None, *TESTS)]
    extra_urls.extend(BASE + '/' + article[lang]['path'] for article in articles for lang in LOCALES)
    extra_urls.extend(BASE + LOCALES[lang]['examsPath'] for lang in LOCALES)
    ROUTE_REGISTRY = build_route_registry(sitemap_source, extra_urls)
    bank_files = {}
    out = {}
    for level in LEVELS:
        group = [q for q in questions if q['level'] == level]
        bank_files[level] = BANK_ASSETS + level.lower() + '.json'
        out[bank_files[level].lstrip('/')] = json.dumps(group, ensure_ascii=False, indent=2) + '\n'
    version = hashlib.sha256(json.dumps([BANK['version'], questions, ALLOCATION], sort_keys=True).encode()).hexdigest()[:16]
    runtime = {'banks': bank_files, 'version': version, 'levels': LEVELS}
    for lang, l in LOCALES.items():
        source = exam_page(l)
        source = normalize_html_urls(source, source=html_path(l['examsPath']),
                                     base_url=BASE + l['examsPath'], routes=ROUTE_REGISTRY)
        out[html_path(l['examsPath'])] = source
        for test_id in (None, *TESTS):
            out[html_path(route(lang,test_id))] = render_page(lang, source, test_id, articles, runtime, len(questions))
    block = [START]
    for test_id in (None, *TESTS):
        paths = {lang: BASE + route(lang,test_id) for lang in LOCALES}
        for loc in paths.values():
            block.extend(['  <url>', f'    <loc>{loc}</loc>'])
            for key, path in {**paths, 'x-default': paths['uk']}.items():
                block.append(f'    <xhtml:link rel="alternate" hreflang="{key}" href="{path}" />')
            block.append('  </url>')
    block.append(END)
    sitemap = (ROOT / 'sitemap.xml').read_text()
    sitemap = re.sub(r'  ' + re.escape(START) + r'.*?' + re.escape(END) + r'\n', '', sitemap, flags=re.S)
    sitemap = sitemap.replace('  <!-- BLOG START -->', '  ' + '\n'.join(block) + '\n  <!-- BLOG START -->', 1)
    out['sitemap.xml'] = normalize_sitemap_urls(sitemap, routes=ROUTE_REGISTRY)
    return out


if __name__ == '__main__':
    check = '--check' in sys.argv
    for name, value in outputs().items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text() != value:
                raise SystemExit('Stale testing center output: ' + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value)
    print('Testing center: ' + ('fresh' if check else 'generated') + ' (10 localized pages)')
