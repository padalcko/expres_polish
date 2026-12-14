"""Public URL convention and Netlify redirects for the static site."""
import re
import json
import xml.etree.ElementTree as ET
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote

BASE = 'https://expres-polish.pl'
INTERNAL_HOSTS = {'expres-polish.pl', 'www.expres-polish.pl'}
STATIC_SUFFIXES = {
    '.avif', '.css', '.csv', '.gif', '.ico', '.jpeg', '.jpg', '.js', '.json',
    '.m4a', '.map', '.mp3', '.mp4', '.pdf', '.png', '.svg', '.txt', '.webm',
    '.webmanifest', '.webp', '.woff', '.woff2', '.xml', '.zip', '.7z', '.eot',
    '.heic', '.mov', '.otf', '.ttf', '.wav', '.m3u8',
}
STATIC_PREFIXES = ('/ai/', '/assets/', '/audio/', '/content/', '/downloads/', '/files/',
                   '/fonts/', '/images/', '/img/', '/media/', '/scripts/', '/styles/')
URL_KEYS = {'@id', 'url', 'sameAs', 'contentUrl', 'embedUrl', 'mainEntityOfPage',
            'target', 'item', 'thumbnailUrl', 'questionSource', 'article', 'markdown',
            'source', 'canonical'}
ALWAYS_URL_KEYS = {'@id', 'url', 'sameAs', 'contentUrl', 'embedUrl', 'mainEntityOfPage',
                   'questionSource', 'article', 'markdown', 'source', 'canonical'}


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


def build_route_registry(sitemap, extra_urls=()):
    """Map canonical sitemap routes and their established legacy forms to targets."""
    if hasattr(sitemap, 'read_text'):
        sitemap = sitemap.read_text()
    root = ET.fromstring(sitemap)
    urls = [node.text for node in root.findall('{*}url/{*}loc') if node.text]
    urls.extend(extra_urls)
    routes = {}

    def add(alias, target):
        alias = unquote(urlsplit(alias).path or '/')
        target = unquote(urlsplit(target).path or '/')
        existing = routes.get(alias)
        if existing and existing != target:
            raise ValueError(f'Route registry conflict: {alias} maps to both {existing} and {target}')
        routes[alias] = target

    for url in urls:
        parts = urlsplit(url if '://' in url else BASE + '/' + url.lstrip('/'))
        if parts.hostname not in INTERNAL_HOSTS:
            continue
        path = unquote(parts.path or '/')
        add(path, path)
        if path.endswith('/'):
            md = path + 'index.md'
            add(path.rstrip('/') or '/', path)
            add(path + 'index.html', path)
            add(md, md)
        elif path.endswith('.html'):
            md = path[:-5] + '.md'
            add(md, md)
            add(path[:-5], path)
        else:
            md = path + '/index.md'
            add(md, md)

        old = legacy_path(path)
        if old != path:
            add(old, path)
            add(old[:-5] + '.md', md)
            old_stem = old[:-5] if old.endswith('.html') else old
            if old_stem != path.rstrip('/'):
                add(old_stem, path)
    return routes


def normalize_internal_url(value, *, source, base_url, routes):
    """Normalize a known internal page URL; leave external and static resources alone."""
    raw = value.strip()
    value = unescape(raw)
    parts = urlsplit(value)
    if parts.scheme and parts.scheme.lower() not in ('http', 'https'):
        return raw
    if not parts.path and not parts.netloc:
        return raw
    resolved = urlsplit(urljoin(base_url, value))
    if resolved.hostname not in INTERNAL_HOSTS:
        return raw
    path = unquote(resolved.path or '/')
    if path.lower().startswith(STATIC_PREFIXES) or Path(path).suffix.lower() in STATIC_SUFFIXES:
        return raw
    target = routes.get(path)
    if target is None:
        raise ValueError(f'{source}: unknown internal URL {value!r} (resolved to {resolved.geturl()})')
    suffix = (resolved.query, resolved.fragment)
    normalized = urlunsplit(('', '', target, *suffix))
    if parts.scheme or parts.netloc:
        return urlunsplit(('https', BASE.split('//', 1)[1], target, *suffix))
    return normalized


def normalize_url_data(data, *, source, base_url, routes, changes=None, key=None):
    """Normalize URL-valued fields in JSON structures without changing resource URLs."""
    if isinstance(data, dict):
        normalized = {}
        for name, value in data.items():
            if name == 'alternates' and isinstance(value, dict):
                normalized[name] = {locale: normalize_url_data(url, source=source, base_url=base_url,
                                    routes=routes, changes=changes, key='url') for locale, url in value.items()}
            else:
                normalized[name] = normalize_url_data(value, source=source, base_url=base_url,
                                                      routes=routes, changes=changes, key=name)
        return normalized
    if isinstance(data, list):
        return [normalize_url_data(value, source=source, base_url=base_url,
                                   routes=routes, changes=changes, key=key)
                for value in data]
    looks_like_url = isinstance(data, str) and (
        data.startswith(('/', 'http://', 'https://', '//', './', '../'))
        or bool(re.search(r'\.(?:html?|md)(?:[?#]|$)', data, re.I))
        or ('/' in data and not re.search(r'\s', data))
    )
    is_url = isinstance(data, str) and key in URL_KEYS and bool(data.strip()) and (
        key in ALWAYS_URL_KEYS or looks_like_url)
    if is_url and data not in ('_blank', '_self', '_parent', '_top'):
        normalized = normalize_internal_url(data, source=source, base_url=base_url, routes=routes)
        if changes is not None and normalized != data:
            changes.append((source, data, normalized))
        return normalized
    return data


def normalize_html_urls(source_text, *, source, base_url, routes, changes=None):
    """Normalize navigational URLs and JSON URL fields in generated or source HTML."""
    script_re = re.compile(r'(<script\b[^>]*\btype=["\']application/(?:ld\+json|json)["\'][^>]*>)(.*?)(</script\s*>)', re.I | re.S)

    def normalize_script(match):
        try:
            original_payload = json.loads(match.group(2))
        except (ValueError, TypeError):
            return match[0]
        payload = normalize_url_data(original_payload, source=source, base_url=base_url,
                                     routes=routes, changes=changes)
        if payload == original_payload:
            return match[0]
        body = json.dumps(payload, ensure_ascii=False, indent=2).replace('<', '\\u003c')
        return match.group(1) + body + match.group(3)

    source_text = script_re.sub(normalize_script, source_text)
    tag_re = re.compile(r'<[^>]+>', re.S)
    attr_re = re.compile(r'(?P<prefix>\b(?P<name>href|content)\s*=\s*)(?P<quote>["\'])(?P<value>.*?)(?P=quote)', re.I | re.S)

    def normalize_tag(match):
        tag = match[0]
        lower = tag.lower()
        is_meta_url = lower.startswith('<meta') and bool(re.search(
            r'\b(?:property|name)=["\'](?:og:url|twitter:url|article:author)["\']', tag, re.I))
        def replace_attr(attr):
            name = attr.group('name').lower()
            if name == 'content' and not is_meta_url:
                return attr[0]
            value = unescape(attr.group('value'))
            normalized = normalize_internal_url(value, source=source, base_url=base_url, routes=routes)
            if normalized == value:
                return attr[0]
            if changes is not None and normalized != value:
                changes.append((source, value, normalized))
            return attr.group('prefix') + attr.group('quote') + escape(normalized, quote=True) + attr.group('quote')
        return attr_re.sub(replace_attr, tag)

    return tag_re.sub(normalize_tag, source_text)


def normalize_markdown_urls(markdown, *, source, base_url, routes, changes=None):
    link_re = re.compile(r'(?P<open>\]\()(?P<url>[^\s)]+)(?P<tail>\s+[^)]*)?\)')
    def replace(match):
        value = match.group('url')
        normalized = normalize_internal_url(value, source=source, base_url=base_url, routes=routes)
        if changes is not None and normalized != value:
            changes.append((source, value, normalized))
        return match.group('open') + normalized + (match.group('tail') or '') + ')'
    return link_re.sub(replace, markdown)


def normalize_sitemap_urls(sitemap, *, routes, source='sitemap.xml', changes=None):
    def normalize(value):
        decoded = unescape(value)
        result = normalize_internal_url(decoded, source=source, base_url=BASE + '/', routes=routes)
        if changes is not None and result != decoded:
            changes.append((source, decoded, result))
        return escape(result)
    sitemap = re.sub(r'(<loc>)(.*?)(</loc>)', lambda m: m.group(1) + normalize(m.group(2)) + m.group(3), sitemap, flags=re.S)
    return re.sub(r'(\bhref=["\'])(.*?)(["\'])', lambda m: m.group(1) + normalize(m.group(2)) + m.group(3), sitemap, flags=re.S)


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
