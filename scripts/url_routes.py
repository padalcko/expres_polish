"""Public URL convention and Netlify redirects for the static site."""
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

BASE = 'https://expres-polish.pl'


def clean_path(old):
    """Map a former public HTML file to its slash-terminated URL path."""
    path = '/' + old.lstrip('/')
    if path in ('/index.html', '/ru/index.html'):
        return '/' if path == '/index.html' else '/ru/'
    path = path.removesuffix('.html')
    path = re.sub(r'^(/ru)?/blog-', lambda m: (m.group(1) or '') + '/blog/', path)
    return path.rstrip('/') + '/'


def html_path(url):
    return url.lstrip('/') + 'index.html'


def legacy_path(url):
    if url in ('/', '/ru/'):
        return url + 'index.html'
    if url in ('/blog/', '/ru/blog/'):
        return url.rstrip('/') + '.html'
    return re.sub(r'^(/ru)?/blog/', lambda m: (m.group(1) or '') + '/blog-', url).rstrip('/') + '.html'


def redirects(sitemap):
    urls = [urlsplit(n.text).path for n in ET.fromstring(sitemap).findall('{*}url/{*}loc')]
    rules = {}
    for url in urls:
        if url in ('/', '/ru/'):
            rules[legacy_path(url)] = url
            continue
        old = legacy_path(url)
        rules[old] = url
        rules[old.removesuffix('.html') + '.md'] = url + 'index.md'
        old_stem = old.removesuffix('.html')
        if old_stem != url.rstrip('/'):
            rules[old_stem] = url
        # Netlify matches /path and /path/ as the same source. Pretty URLs
        # canonicalize the slash; a forced rule between them loops forever.
        # Directory index.html redirects also match the canonical directory.
    return '# Permanent, direct redirects to canonical directory URLs. Netlify preserves query strings.\n' + ''.join(
        f'{source} {target} 301!\n' for source, target in sorted(rules.items()) if source != target
    )
