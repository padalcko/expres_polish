#!/usr/bin/env python3
"""Sync the shared header and social menu from each language homepage.
Run after generating public pages; --check is CI-safe.
"""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = ET.parse(ROOT / 'sitemap.xml').getroot()
LANGUAGE_ROUTES = {}
for group in SITEMAP.findall('{*}url'):
    alternates = {node.attrib.get('hreflang'): node.attrib.get('href')
                  for node in group.findall('{*}link') if node.attrib.get('hreflang') in {'uk', 'ru'}}
    if set(alternates) == {'uk', 'ru'}:
        LANGUAGE_ROUTES[alternates['uk'].replace('https://expres-polish.pl', '')] = alternates['ru'].replace('https://expres-polish.pl', '')
        LANGUAGE_ROUTES[alternates['ru'].replace('https://expres-polish.pl', '')] = alternates['uk'].replace('https://expres-polish.pl', '')
MENU = re.compile(r'<aside class="social-tab"[^>]*>.*?</aside>', re.S)
HEADER = re.compile(r'<header class="header"[^>]*>.*?</header>', re.S)
NAV = re.compile(r'(<nav class="(?:header__nav|mobile-nav)"[^>]*>)(.*?)(</nav>)', re.S)
SWITCHER = re.compile(r'<div class="language-switcher"[^>]*>.*?</div>', re.S)
check = '--check' in sys.argv
sources = {}
for lang, file in [('uk', 'index.html'), ('ru', 'ru/index.html')]:
    home = (ROOT / file).read_text()
    sources[lang] = (HEADER.search(home).group(), MENU.search(home).group())


def active_href(header):
    for nav in NAV.finditer(header):
        before_switcher = nav[2].split('<div class="language-switcher"', 1)[0]
        active = re.findall(r'<a\b(?=[^>]*\baria-current="page")(?=[^>]*\bhref="([^"]+)")[^>]*>', before_switcher)
        if active:
            return active[-1]
    return None


def sync_header(current, source, current_route):
    if not HEADER.search(current):
        return current
    current_header = HEADER.search(current).group()
    active = active_href(current_header)
    switchers = SWITCHER.findall(current_header)
    switcher_index = 0

    def preserve_switcher(_):
        nonlocal switcher_index
        if switcher_index < len(switchers):
            result = switchers[switcher_index]
            switcher_index += 1
            destination = LANGUAGE_ROUTES.get(current_route)
            if destination:
                targets = ({'uk': current_route, 'ru': destination} if destination.startswith('/ru/')
                           else {'ru': current_route, 'uk': destination})
                for target_lang, target_url in targets.items():
                    result = re.sub(r'(<a\b(?=[^>]*\blang="' + target_lang + r'")[^>]*\bhref=")[^"]*(")',
                                    lambda m, url=target_url: m.group(1) + url + m.group(2), result)
            return result
        return _[0]

    updated = SWITCHER.sub(preserve_switcher, source)

    def update_nav(match):
        opening, content, closing = match.groups()
        main, marker, language = content.partition('<div class="language-switcher"')
        main = re.sub(r'\s+aria-current="page"', '', main)
        if active:
            main = re.sub(
                r'(<a\b(?=[^>]*\bhref="' + re.escape(active) + r'")[^>]*)(>)',
                r'\1 aria-current="page"\2', main, count=1)
        return opening + main + (marker + language if marker else '') + closing

    updated = NAV.sub(update_nav, updated)
    return HEADER.sub(lambda _: updated, current, count=1)
issues = []
count = 0
for path in sorted(ROOT.rglob('*.html')):
    if any(part.startswith('.') or part in {'node_modules', 'docs'} for part in path.relative_to(ROOT).parts):
        continue
    original = path.read_text()
    if not re.search(r'<html\b', original, re.I):
        continue
    count += 1
    lang = re.search(r'<html\b[^>]*lang=["\']([^"\']+)', original)
    if not lang or lang[1] not in sources:
        issues.append(str(path.relative_to(ROOT)) + ': unsupported or missing language')
        continue
    header, component = sources[lang[1]]
    menus = list(MENU.finditer(original))
    if len(menus) > 1:
        issues.append(str(path.relative_to(ROOT)) + ': duplicate social menus')
        continue
    route_path = path.relative_to(ROOT).parent.as_posix()
    current_route = '/' if route_path == '.' else '/' + route_path + '/'
    updated = sync_header(original, header, current_route)
    if menus:
        updated = MENU.sub(lambda _: component, updated, count=1)
    else:
        updated = updated.replace('</header>', '</header>\n\n    ' + component, 1)
    if 'has-social-menu' not in updated:
        def body(m):
            tag = m[0]
            if 'class="' in tag:
                return tag.replace('class="', 'class="has-social-menu ', 1)
            return tag[:-1] + ' class="has-social-menu">'
        updated = re.sub(r'<body\b[^>]*>', body, updated, count=1)
    if 'id="aiChat"' not in updated or updated.count('src="/scripts/script' + ('-ru' if lang[1] == 'ru' else '') + '.js"') != 1:
        issues.append(str(path.relative_to(ROOT)) + ': missing chat or duplicated/missing language script')
    if updated != original:
        if check:
            issues.append(str(path.relative_to(ROOT)) + ': shared header or social menu needs synchronization')
        else:
            path.write_text(updated)
            print('Updated', path.relative_to(ROOT))
if issues:
    print('\n'.join(issues))
    sys.exit(1)
print(f'{count} public pages: social menus synchronized')
