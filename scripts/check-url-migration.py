#!/usr/bin/env python3
"""One focused static check of canonical routes, redirects and local references."""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
from ai_resources import Parser, ROOT, BASE
from url_routes import html_path, legacy_path, redirects

sitemap = (ROOT / 'sitemap.xml').read_text()
urls = [n.text for n in ET.fromstring(sitemap).findall('{*}url/{*}loc')]
expected_urls = {BASE + '/' + p.parent.relative_to(ROOT).as_posix().removeprefix('./').strip('/') + '/'
                 for p in ROOT.rglob('index.html') if p.parent != ROOT} | {BASE + '/'}
assert len(urls) == len(set(urls)), 'Duplicate canonical URL in sitemap'
assert set(urls) == expected_urls, 'Sitemap differs from published canonical pages'
expected_rules = redirects(sitemap)
actual_rules = (ROOT / '_redirects').read_text()
assert actual_rules == expected_rules, 'Redirect table differs from canonical sitemap'
rules = dict(line.split()[:2] for line in actual_rules.splitlines() if line and not line.startswith('#'))
assert len(rules) == len(set(rules))
assert all(target not in rules for target in rules.values()), 'Redirect chain or cycle'
assert all(source.rstrip('/') != target.rstrip('/') for source, target in rules.items()), 'Netlify slash-normalized redirect loop'
assert not any(source.endswith('/index.html') for source in rules if source not in ('/index.html', '/ru/index.html')), 'Directory index redirect loop'
assert all(line.endswith(' 301!') for line in actual_rules.splitlines() if line and not line.startswith('#'))
assert not any(source in ('/*', '/ru/*') for source in rules), '404 fallback redirect'

pages = {}
for url in urls:
    path = urlsplit(url).path
    file = ROOT / html_path(path)
    assert file.is_file(), f'Canonical missing: {path}'
    old = legacy_path(path)
    if old not in ('/index.html', '/ru/index.html'):
        assert not (ROOT / old.lstrip('/')).exists(), f'Old HTML still published: {old}'
        assert rules[old] == path, f'Missing legacy 301: {old}'
    tree = Parser(file.read_text()).root
    tags = list(tree.all())
    assert [n.attrs.get('href') for n in tags if n.tag == 'link' and n.attrs.get('rel') == 'canonical'] == [url], file
    alternate = {n.attrs['hreflang']: n.attrs['href'] for n in tags if n.tag == 'link' and n.attrs.get('hreflang')}
    assert set(alternate) == {'uk', 'ru', 'x-default'} and alternate['x-default'] == alternate['uk'], file
    for n in tags:
        for key in ('href', 'src', 'action'):
            value = n.attrs.get(key, '')
            if not value or value.startswith(('#', 'data:')):
                continue
            parsed = urlsplit(value)
            if parsed.netloc and parsed.netloc != 'expres-polish.pl':
                continue
            if parsed.scheme and parsed.scheme not in ('http', 'https'):
                continue
            target_url = parsed.path
            if not target_url:
                continue
            assert not re.search(r'\.html$', target_url), f'Old HTML reference: {file}: {value}'
            target = ROOT / unquote(target_url.lstrip('/')) if target_url.startswith('/') else file.parent / unquote(target_url)
            if target.is_dir():
                target /= 'index.html'
            assert target.exists(), f'Broken local reference: {file}: {value}'
        if n.tag == 'meta' and n.attrs.get('property') == 'og:url':
            assert n.attrs['content'] == url, file
    pages[url] = alternate

for url, alternate in pages.items():
    for lang in ('uk', 'ru'):
        peer = alternate[lang]
        assert peer in pages and pages[peer][lang] == peer, f'Broken locale pair: {url}'

for name in ('sitemap.xml', 'llms.txt', 'llms-full.txt', 'ai-catalog.json', '_headers'):
    assert not re.search(r'https://expres-polish\.pl/[^\s"<>)]*\.html', (ROOT / name).read_text()), name
for file in ROOT.rglob('*.md'):
    if 'docs' not in file.parts:
        assert not re.search(r'https://expres-polish\.pl/[^\s"<>)]*\.html', file.read_text()), file
assert {p['url'] for p in json.loads((ROOT / 'ai-catalog.json').read_text())['pages']} == set(urls)
print(f'PASS: {len(expected_urls - {BASE + "/", BASE + "/ru/"})} moved pages, {len(rules)} direct 301 rules, canonical/locale pairs, AI/SEO URLs, local references and no catch-all.')
