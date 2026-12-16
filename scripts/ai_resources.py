"""AI resource generation from canonical Expres Polish HTML; standard library only."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, quote
from html import escape
import re, json, hashlib
import xml.etree.ElementTree as ET
from url_routes import (build_route_registry, normalize_html_urls, normalize_internal_url,
                        normalize_markdown_urls, normalize_sitemap_urls, normalize_url_data)
ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://expres-polish.pl'
ROUTE_REGISTRY = {}
TESTING_LAUNCH = json.loads((ROOT / 'content/blog/testing-launch.json').read_text())
ARTICLE_LABELS = {
    'uk': {'author': 'Автор', 'editor': 'Редактор', 'publisher': 'Видавець',
           'datePublished': 'Опубліковано', 'dateModified': 'Оновлено'},
    'ru': {'author': 'Автор', 'editor': 'Редактор', 'publisher': 'Издатель',
           'datePublished': 'Опубликовано', 'dateModified': 'Обновлено'},
}
ARTICLE_FIELDS = ('author', 'editor', 'publisher', 'datePublished', 'dateModified')
TRUST_CATEGORIES = {
    'uk': {
        'lidl': 'Роздрібна торгівля', 'biedronka': 'Роздрібна торгівля',
        'kaufland': 'Роздрібна торгівля', 'carrefour': 'Роздрібна торгівля',
        'zabka': 'Роздрібна торгівля', 'amazon': 'Електронна комерція',
        'bolt': 'Міська мобільність', 'uber': 'Міська мобільність',
        'uber-eats': 'Доставка їжі', 'glovo': 'Доставка їжі',
        'nova-poshta': 'Поштова та кур’єрська логістика',
        'nestle': 'Харчові продукти та напої',
        'lg-energy-solution': 'Акумуляторні системи та енергетика',
        'epam': 'ІТ-послуги та розробка програмного забезпечення',
        'softserve': 'ІТ-послуги та розробка програмного забезпечення',
        'raccoon-seo-studio': 'SEO та digital-маркетинг',
        'laser-tech-service': 'Сервіс косметологічного обладнання',
        'lts-market': 'Продаж косметологічного обладнання',
        'velora-studio': 'Косметологічні послуги',
        'gloss-garage': 'Автомобільний сервіс',
    },
    'ru': {
        'lidl': 'Розничная торговля', 'biedronka': 'Розничная торговля',
        'kaufland': 'Розничная торговля', 'carrefour': 'Розничная торговля',
        'zabka': 'Розничная торговля', 'amazon': 'Электронная коммерция',
        'bolt': 'Городская мобильность', 'uber': 'Городская мобильность',
        'uber-eats': 'Доставка еды', 'glovo': 'Доставка еды',
        'nova-poshta': 'Почтовая и курьерская логистика',
        'nestle': 'Продукты питания и напитки',
        'lg-energy-solution': 'Аккумуляторные системы и энергетика',
        'epam': 'ИТ-услуги и разработка программного обеспечения',
        'softserve': 'ИТ-услуги и разработка программного обеспечения',
        'raccoon-seo-studio': 'SEO и digital-маркетинг',
        'laser-tech-service': 'Сервис косметологического оборудования',
        'lts-market': 'Продажа косметологического оборудования',
        'velora-studio': 'Косметологические услуги',
        'gloss-garage': 'Автомобильный сервис',
    },
}
LEARNING_LABELS = {
    'uk': {'educationalLevel': 'Рівень', 'articleSection': 'Категорія', 'interactiveQuiz': 'Інтерактивний тест', 'testingCenter': 'Центр тестування', 'questionCount': 'Запитань'},
    'ru': {'educationalLevel': 'Уровень', 'articleSection': 'Категория', 'interactiveQuiz': 'Интерактивный тест', 'testingCenter': 'Центр тестирования', 'questionCount': 'Вопросов'},
}
QUIZ_EXPORTS = {
    'geography': 'geography-data.js', 'false-friends': 'false-friends-data.js',
}
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
BEGIN, END = '<!-- AI resources: generated -->', '<!-- /AI resources -->'
class Node:
    def __init__(self, tag='', attrs=(), parent=None, data=''):
        self.tag, self.attrs, self.parent, self.data = tag, dict(attrs), parent, data
        self.children = []
    def all(self, tag=None):
        for child in self.children:
            if tag is None or child.tag == tag:
                yield child
            yield from child.all(tag)
    def text(self):
        return re.sub(r'\s+', ' ', self.data + ''.join(c.text_raw() for c in self.children)).strip()
    def text_raw(self):
        return self.data + ''.join(c.text_raw() for c in self.children)
    def has(self, cls):
        return cls in self.attrs.get('class', '').split()

class Parser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node(); self.current = self.root
        self.feed(source)
    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.current)
        self.current.children.append(node)
        if tag not in VOID:
            self.current = node
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)
    def handle_endtag(self, tag):
        node = self.current
        while node.parent:
            if node.tag == tag:
                self.current = node.parent; return
            node = node.parent
    def handle_data(self, data):
        self.current.children.append(Node(parent=self.current, data=data))

def absolute(value, canonical):
    value = normalize_internal_url(value, source='generated Markdown', base_url=canonical,
                                   routes=ROUTE_REGISTRY)
    return quote(urljoin(canonical, value), safe=':/?#&=%+@,;~!$\'*-._')

def strip_integration(source):
    return re.sub(re.escape(BEGIN)+r'.*?'+re.escape(END)+r'\n?', '', source, flags=re.S)

def md_path(path):
    return path.with_suffix('.md') if path.name != 'index.html' else path.with_name('index.md')

def integrate(source, path):
    source = strip_integration(source)
    md = '/' + md_path(Path(path)).as_posix()
    block = (BEGIN + '\n' + f'<link rel="alternate" type="text/markdown" href="{md}">\n'
             '<link rel="describedby" href="/llms.txt">\n'
             '<link rel="describedby" type="application/json" href="/ai-catalog.json">\n' + END + '\n')
    return source.replace('</head>', block+'</head>', 1)

def discover():
    global ROUTE_REGISTRY
    sitemap_source = (ROOT/'sitemap.xml').read_text()
    ROUTE_REGISTRY = build_route_registry(sitemap_source)
    sitemap_source = normalize_sitemap_urls(sitemap_source, routes=ROUTE_REGISTRY)
    urls = [n.text for n in ET.fromstring(sitemap_source).findall('{*}url/{*}loc')]
    assert len(urls) == len(set(urls)), 'Duplicate sitemap URL'
    pages = []
    for url in sorted(urls):
        assert url.startswith(BASE+'/'), url
        rel = urlsplit(url).path.lstrip('/')
        path = Path(rel+'index.html' if not rel or rel.endswith('/') else rel)
        assert path.suffix == '.html' and '..' not in path.parts, path
        source = normalize_html_urls((ROOT/path).read_text(), source=path.as_posix(),
                                     base_url=url, routes=ROUTE_REGISTRY)
        tags = list(Parser(source).root.all())
        meta = {n.attrs.get('name',n.attrs.get('property')):n.attrs.get('content','') for n in tags if n.tag=='meta'}
        assert 'noindex' not in meta.get('robots',''), path
        assert [n.attrs.get('href') for n in tags if n.tag=='link' and n.attrs.get('rel')=='canonical']==[url], path
        h1 = [n for n in tags if n.tag=='h1']; assert len(h1)==1, path
        main = [n for n in tags if n.tag=='main']; assert len(main)==1, path
        lang = next(n.attrs['lang'] for n in tags if n.tag=='html'); assert lang in ('uk','ru'), path
        alternates = {n.attrs['hreflang']:n.attrs['href'] for n in tags if n.tag=='link' and n.attrs.get('hreflang')}
        schemas = [json.loads(n.text_raw()) for n in tags if n.tag=='script' and n.attrs.get('type')=='application/ld+json']
        article = next((schema for schema in schemas if schema.get('@type') in ('BlogPosting', 'Article')), {})
        category_id = meta.get('ep:category-id')
        testing = next((json.loads(n.text_raw()) for n in tags
                        if n.tag=='script' and n.attrs.get('id')=='testing-discovery'), None)
        if article.get('@type') == 'BlogPosting' and not category_id:
            raise ValueError(f'{path}: blog article missing ep:category-id metadata')
        pages.append(dict(path=path,canonical=url,source=source,main=main[0],tags=tags,title=h1[0].text(),lang=lang,meta=meta,alternates=alternates,schemas=schemas,article=article,categoryId=category_id,testing=testing,md=BASE+'/'+md_path(path).as_posix()))
    lookup={p['canonical']:p for p in pages}
    for p in pages:
        assert set(p['alternates'])=={'uk','ru','x-default'}, p['path']
        for lang in ('uk','ru'):
            peer=lookup[p['alternates'][lang]]
            assert peer['lang']==lang and peer['alternates'][p['lang']]==p['canonical'], p['path']
        assert p['alternates']['x-default']==p['alternates']['uk'], p['path']
    return pages

SKIP = {'script','style','nav','footer','noscript','form','input','select','textarea','button','svg','iframe'}
SKIP_CLASSES = {'modal','learning-widget','blog-back','blog-category','blog-breadcrumbs','social-tab','ai-chat'}
def excluded(n):
    return n.tag in SKIP or bool(set(n.attrs.get('class','').split()) & SKIP_CLASSES) or (n.has('blog-badge') and n.parent and n.parent.has('blog-card-top')) or n.attrs.get('aria-hidden')=='true' or 'hidden' in n.attrs

def render(n,p):
    if excluded(n) or n.tag=='h1':return ''
    if not n.tag:return re.sub(r'\s+',' ',n.data)
    if n.tag=='img':return ''
    if n.tag=='table':
        rows=[]
        for row in n.all('tr'):
            cells=[clean(''.join(render(c,p) for c in cell.children)).replace('\n','<br>').replace('|',r'\|') for cell in row.children if cell.tag in ('td','th')]
            if cells:rows.append(cells)
        if not rows:return ''
        return '\n\n'+'\n'.join(['| '+' | '.join(rows[0])+' |','| '+' | '.join(['---']*len(rows[0]))+' |']+['| '+' | '.join(row)+' |' for row in rows[1:]])+'\n\n'
    body=''.join(render(c,p) for c in n.children)
    if n.tag=='a':
        href=n.attrs.get('href',''); label=clean(body)
        if not href or href=='#' or not label:return body
        return '['+label+']('+absolute(href,p['canonical'])+')'
    if n.tag in ('h2','h3','h4','h5','h6'):return '\n\n'+'#'*int(n.tag[1])+' '+clean(body)+'\n\n'
    if n.tag in ('strong','b'):return '**'+body.strip()+'**' if body.strip() else ''
    if n.tag in ('em','i'):return '*'+body.strip()+'*' if body.strip() else ''
    if n.tag=='li':return '\n- '+body.strip()+'\n'
    if n.tag=='ol':return '\n\n'+'\n'.join(str(i)+'. '+clean(''.join(render(c,p) for c in child.children)) for i,child in enumerate((c for c in n.children if c.tag=='li'),int(n.attrs.get('start',1))))+'\n\n'
    if n.tag=='br':return '\n'
    if n.tag in ('p','div','section','header','main','article','figure','figcaption','address','details','summary','dl','dt','dd','ul'):
        return '\n\n'+body.strip()+'\n\n' if body.strip() else ''
    return body

def clean(s):
    return re.sub(r'\n{3,}','\n\n',re.sub(r'[ \t]*\n[ \t]*','\n',s)).strip()

def markdown(p):
    label='Джерело HTML' if p['lang']=='uk' else 'Источник HTML'
    out=f'# {p["title"]}\n\n{label}: {p["canonical"]}\n\nLanguage: {p["lang"]}\n\n'
    out+='Language versions: '+', '.join(f'[{lang}]({url})' for lang,url in p['alternates'].items() if lang!='x-default')+'\n\n'
    out+='> '+p['meta'].get('description','')+'\n\n'
    article = p['article']
    if (author := article.get('author')) and author['@type'] == 'Person':
        out += f'{ARTICLE_LABELS[p["lang"]]["author"]} (@id): `{author["@id"]}`\n\n'
    if publisher := article.get('publisher'):
        if article.get('author') or article.get('editor'):
            out += f'{ARTICLE_LABELS[p["lang"]]["publisher"]}: {publisher["name"]}\n\n'
    if category_id := p.get('categoryId'):
        category_label = 'Категорія' if p['lang'] == 'uk' else 'Категория'
        out += f'{category_label}: {article.get("articleSection", "")}\nCategory ID: `{category_id}`\n\n'
    if (modified := article.get('dateModified')) and modified == article.get('datePublished'):
        out += f'{ARTICLE_LABELS[p["lang"]]["dateModified"]}: {modified}\n\n'
    out += clean(render(p['main'],p))+'\n'
    quiz_ids = {node.attrs.get('data-quiz') for node in p['main'].all()}
    for quiz_id, data_file in QUIZ_EXPORTS.items():
        if quiz_id not in quiz_ids:
            continue
        raw=(ROOT/'scripts'/data_file).read_text().removeprefix('export const quizData = ').strip().removesuffix(';')
        quiz=json.loads(raw); lang=p['lang']
        out+='\n## '+quiz['title'][lang]+'\n\n'
        for i,q in enumerate(quiz['questions'],1):
            out+=f"### {i}. {q['prompt'][lang]}\n\n"
            out+='\n'.join(f"- {o['id']}. {o['label'][lang]}" for o in q['options'])+'\n\n'
            label='Правильна відповідь' if lang=='uk' else 'Правильный ответ'
            out+=label+': '+', '.join(q['correct'])+'. '+q['explanation'][lang]+'\n\n'
    return normalize_markdown_urls(out, source=p['path'].as_posix(),
                                   base_url=p['canonical'], routes=ROUTE_REGISTRY)

def learning_metadata(p):
    if any(n.attrs.get('data-quiz') == 'numbers-dates-time' for n in p['main'].all()):
        quiz = json.loads((ROOT / 'scripts/numbers-dates-time-data.js').read_text().removeprefix('export const quizData = ').strip().removesuffix(';'))
        return {'educationalLevel': quiz['level'], 'articleSection': p['article']['articleSection'],
                'interactiveQuiz': True, 'questionCount': len(quiz['questions']),
                'testingCenter': BASE + ('/testuvannia/' if p['lang'] == 'uk' else '/ru/testirovanie/')}
    if any(n.attrs.get('data-quiz') == 'polish-verbs' for n in p['main'].all()):
        quiz = json.loads((ROOT / 'scripts/polish-verbs-data.js').read_text().removeprefix('export const quizData = ').strip().removesuffix(';'))
        return {'educationalLevel': quiz['level'], 'articleSection': p['article']['articleSection'],
                'interactiveQuiz': True, 'questionCount': len(quiz['questions']),
                'testingCenter': BASE + ('/testuvannia/' if p['lang'] == 'uk' else '/ru/testirovanie/')}
    if any(n.attrs.get('data-quiz') in ('job-interview', 'apartment-rental') for n in p['main'].all()):
        article = p['article']
        return {'educationalLevel': article['educationalLevel'], 'articleSection': article['articleSection'],
                'interactiveQuiz': True,
                **({'testingCenter': BASE + ('/testuvannia/' if p['lang'] == 'uk' else '/ru/testirovanie/')}
                   if any(n.attrs.get('data-quiz') == 'apartment-rental' for n in p['main'].all()) else {})}
    return {}


def learning_summary(p, metadata):
    labels = LEARNING_LABELS[p['lang']]
    return [labels[key] if value is True else f'{labels[key]}: {value}' for key, value in metadata.items()]


def home_navigation(p):
    sections = []
    for node in p['main'].all('section'):
        if 'data-home-navigation' not in node.attrs:
            continue
        hub = next(link for link in node.all('a') if 'data-home-hub' in link.attrs)
        sections.append({
            'title': next(node.all('h2')).text(),
            'url': absolute(hub.attrs['href'], p['canonical']),
            'items': [{'title': next(card.all('h3')).text(),
                       'url': absolute(next(card.all('a')).attrs['href'], p['canonical'])}
                      for card in node.all('article')],
        })
    return sections


def home_section(p, section_id):
    return next((node for node in p['main'].all('section')
                 if node.attrs.get('id') == section_id), None)


def course_programs(p):
    section = home_section(p, 'programs')
    if section is None:
        raise ValueError(f'{p["path"]}: missing #programs section')
    heading = next((node for node in section.all('h2')), None)
    if heading is None:
        raise ValueError(f'{p["path"]}: missing #programs heading')
    programs = []
    for card in (node for node in section.all('div') if node.has('pricing__card')):
        name_node = next((node for node in card.all('h3')), None)
        description_node = next((node for node in card.all('p')
                                 if node.has('pricing__tagline')), None)
        if name_node is None:
            raise ValueError(f'{p["path"]}: program card missing its name')
        name = name_node.text()
        program = {'name': name}
        if description_node is not None and description_node.text():
            program['description'] = description_node.text()

        lower_name = name.lower()
        if 'груп' in lower_name:
            program['format'] = 'group'
        elif 'індивід' in lower_name or 'индивиду' in lower_name:
            program['format'] = 'individual'
        elif 'парн' in lower_name:
            program['format'] = 'pair'

        list_node = next((node for node in card.all('ul')
                          if node.has('pricing__list')), None)
        details = [node.text() for node in list_node.all('li')] if list_node else []
        price_node = next((node for node in card.all('div')
                           if node.has('pricing__prices')), None)
        price_lines = [node.text() for node in price_node.all('p')] if price_node else []
        options = []
        for line in price_lines:
            amount_match = re.search(r'(\d+(?:[.,]\d+)?)\s*(зл|zł)', line, re.I)
            if amount_match is None:
                continue
            mode = re.search(r'(онлайн|офлайн)', line, re.I)
            if mode is None:
                continue
            numeric_price = float(amount_match.group(1).replace(',', '.'))
            option = {
                'mode': 'online' if mode.group(1).lower() == 'онлайн' else 'offline',
                'price': int(numeric_price) if numeric_price.is_integer() else numeric_price,
                'currency': 'PLN',
                'sourceText': line,
            }
            location = re.search(r'\(([^)]+)\)', line)
            if location:
                option['location'] = location.group(1)
            unit = re.search(r'/\s*(.+)$', line)
            if unit:
                payment_period = re.search(r'(місяць|месяц)', unit.group(1), re.I)
                if payment_period:
                    option['paymentPeriod'] = payment_period.group(1)
                else:
                    option['priceBasis'] = unit.group(1).strip()
            options.append(option)
        if options:
            program['deliveryOptions'] = options

        duration_source = details + price_lines
        duration = next((match for text in duration_source
                         if (match := re.search(r'\b(\d+)\s*(?:хвилин(?:и)?|хв|минут(?:ы)?|мин)\b', text, re.I))), None)
        if duration:
            program['lessonDurationMinutes'] = int(duration.group(1))

        group_size = next((text for text in details if re.search(
            r'(?:\d+\s*[–-]\s*\d+\s*(?:людей|человек)|\d+\s+(?:людини|человек|человека|людей)|1\s+на\s+1)',
            text, re.I)), None)
        if group_size:
            program['groupSize'] = group_size
        additional = [text for text in details
                      if text != group_size and not re.search(
                          r'\b\d+\s*(?:хвилин(?:и)?|хв|минут(?:ы)?|мин)\b', text, re.I)]
        note = next((node.text() for node in card.all('p')
                     if node.has('pricing__note') and node.text()), None)
        if note:
            additional.append(note)
        if additional:
            program['additionalConditions'] = additional
        programs.append(program)
    return {
        'coursePrograms': {
            'title': heading.text(),
            'url': p['canonical'] + '#programs',
            'programs': programs,
        }
    }


def learning_process(p):
    section = home_section(p, 'how')
    if section is None:
        raise ValueError(f'{p["path"]}: missing #how section')
    heading = next((node for node in section.all('h2')), None)
    if heading is None:
        raise ValueError(f'{p["path"]}: missing #how heading')
    steps = []
    for index, article in enumerate(section.all('li'), 1):
        title = next((node for node in article.all('h3')
                      if node.has('step__title')), None)
        description = next((node for node in article.all('p')
                            if node.has('step__text')), None)
        if title is None or description is None:
            continue
        step = {
            'position': index,
            'title': title.text(),
            'description': description.text(),
        }
        link = next((node for node in article.all('a') if node.attrs.get('href')), None)
        if link is not None:
            step['url'] = absolute(link.attrs['href'], p['canonical'])
        steps.append(step)
    if len(steps) != 5:
        raise ValueError(f'{p["path"]}: expected 5 learning stages, found {len(steps)}')
    return {
        'learningProcess': {
            'title': heading.text(),
            'url': p['canonical'] + '#how',
            'steps': steps,
        }
    }


def trust_brands(p):
    section = next((node for node in p['main'].all('section')
                    if node.attrs.get('id') == 'trust'), None)
    if section is None:
        raise ValueError(f'{p["path"]}: missing home trust section')
    heading = next((node for node in section.all('h2')), None)
    if heading is None:
        raise ValueError(f'{p["path"]}: missing home trust heading')
    result = {
        'title': heading.text(),
        'url': p['canonical'] + '#trust',
        'companies': [],
    }
    description = next((node for node in section.all('p')
                        if node.has('trust-brand__intro')), None)
    if description is not None and description.text():
        result['description'] = description.text()
    for item in section.all('li'):
        if not item.has('trust-brand'):
            continue
        name = next((node for node in item.all('span')
                     if node.has('trust-brand__name')), None)
        slug = item.attrs.get('data-brand')
        if name is None or slug not in TRUST_CATEGORIES[p['lang']]:
            raise ValueError(f'{p["path"]}: invalid trust brand data ({slug!r})')
        company = {
            'name': name.text(),
            'category': TRUST_CATEGORIES[p['lang']][slug],
        }
        link = next((node for node in item.all('a') if node.attrs.get('href')), None)
        if link is not None:
            company['url'] = link.attrs['href']
        result['companies'].append(company)
    if len(result['companies']) != 20:
        raise ValueError(f'{p["path"]}: expected 20 trust brands, found {len(result["companies"])}')
    return {'trustBrands': result}


def home_content(p):
    return {
        **course_programs(p),
        **learning_process(p),
        **trust_brands(p),
    }


def home_section_links(p):
    if p['canonical'] not in (BASE + '/', BASE + '/ru/'):
        return []
    links = []
    for section_id in ('programs', 'trust', 'how'):
        section = next((node for node in p['main'].all('section')
                        if node.attrs.get('id') == section_id), None)
        heading = next((node for node in section.all('h2')), None) if section else None
        if heading is not None:
            links.append({'title': heading.text(),
                          'url': p['canonical'] + '#' + section_id})
    return links


def outputs():
    pages=discover(); out={}; catalog=[]
    navigation = {p['canonical']: home_navigation(p) for p in pages}
    launch_locales = {BASE + '/' + TESTING_LAUNCH[lang]['path']: TESTING_LAUNCH[lang]
                      for lang in ('uk', 'ru')}
    for p in pages:
        learning = learning_metadata(p)
        md=markdown(p)
        if learning:
            title, rest = md.split('\n\n',1)
            md = title + '\n\n' + ' · '.join(learning_summary(p,learning)) + '\n\n' + rest
        out[md_path(p['path']).as_posix()]=md
        out[p['path'].as_posix()]=integrate(p['source'],p['path'])
        launch = launch_locales.get(p['canonical'])
        article_details = {}
        description = p['meta'].get('description', '')
        if launch:
            description = launch['catalog_description']
            article = p['article']
            faq = next(schema for schema in p['schemas'] if schema['@type'] == 'FAQPage')
            prose = next(node for node in p['main'].all('div') if node.has('blog-prose'))
            resources = {absolute(link.attrs['href'], p['canonical']): link.text()
                         for link in prose.all('a') if link.attrs['href'].startswith('/')
                         and 'data-testing-article' not in link.attrs}
            article_details = {
                'id': TESTING_LAUNCH['id'], 'type': article['@type'],
                **{key: article[key] for key in ('articleSection', 'about', 'mentions')},
                'relatedResources': [{'url': url, 'title': title} for url, title in resources.items()],
                'faq': faq['mainEntity'],
            }
        catalog.append({'url':p['canonical'],'markdown':p['md'],'language':p['lang'],'title':p['title'],'description':description,'alternates':p['alternates'],'content_sha256':hashlib.sha256(md.encode()).hexdigest(),
                        **({'categoryId':p['categoryId'],'articleSection':p['article'].get('articleSection')} if p.get('categoryId') else {}),
                        **{key: p['article'][key] for key in ARTICLE_FIELDS if key in p['article']}, **learning,
                        **article_details,
                        **(p['testing'] or {}),
                        **({'homeNavigation': navigation[p['canonical']]} if navigation[p['canonical']] else {}),
                        **(home_content(p) if p['canonical'] in (BASE + '/', BASE + '/ru/') else {}),
                        **(course_programs(p) if p['canonical'] in (BASE + '/programy-ta-tsiny/', BASE + '/ru/programmy-i-ceny/') else {})})
    llms='# Expres Polish\n\n> Polish language school in Wrocław and online. Website languages: Ukrainian and Russian.\n\nCanonical HTML pages are the source of truth. Markdown preserves their language and public text; navigation, forms and interactive controls are omitted. Course enrolment is not exam registration.\n\n'
    for lang,label in [('uk','Українською'),('ru','На русском')]:
        llms+='## '+label+'\n\n'
        for p in pages:
            if p['lang'] != lang:
                continue
            article_info = []
            for key in ARTICLE_FIELDS:
                if key not in p['article']:
                    continue
                value = p['article'][key]
                if isinstance(value, dict):
                    name = value['name']
                    value = f'[{name}]({value["url"]}) (`{value["@id"]}`)' if value['@type'] == 'Person' else name
                article_info.append(f'{ARTICLE_LABELS[lang][key]}: {value}')
            article_info.extend(learning_summary(p, learning_metadata(p)))
            if p.get('categoryId'):
                if not any(item.startswith(('Категорія:', 'Категория:')) for item in article_info):
                    category_label = 'Категорія' if lang == 'uk' else 'Категория'
                    article_info.append(f'{category_label}: {p["article"].get("articleSection", "")}')
                category_id_label = 'ID категорії' if lang == 'uk' else 'ID категории'
                article_info.append(f'{category_id_label}: {p["categoryId"]}')
            article_info.extend(f'[{section["title"]}]({section["url"]})'
                                for section in navigation[p['canonical']])
            article_info.extend(f'[{section["title"]}]({section["url"]})'
                                for section in home_section_links(p))
            suffix = ' (' + ', '.join(article_info) + ')' if article_info else ''
            if launch := launch_locales.get(p['canonical']):
                title, description = launch['llms_description'].split(': ', 1)
                llms += f'- [{title}]({p["canonical"]}): {description}{suffix}\n'
            else:
                llms+=f'- [{p["title"]}]({p["md"]}): {p["meta"].get("description", "")}{suffix}\n'
        llms+='\n'
    llms+='## Resources\n\n- [Full text](https://expres-polish.pl/llms-full.txt)\n- [JSON catalog](https://expres-polish.pl/ai-catalog.json)\n- [HTML sitemap](https://expres-polish.pl/sitemap.xml)\n'
    out['llms.txt']=normalize_markdown_urls(llms, source='llms.txt', base_url=BASE+'/', routes=ROUTE_REGISTRY)
    out['llms-full.txt']='# Expres Polish — full text\n\nGenerated from canonical HTML. Each section identifies its source and language.\n\n'+'\n---\n\n'.join(out[md_path(p['path']).as_posix()] for p in pages)
    catalog_data=normalize_url_data({'site':BASE,'name':'Expres Polish','languages':['uk','ru'],'source':BASE+'/sitemap.xml','pages':catalog},
                                    source='ai-catalog.json', base_url=BASE+'/', routes=ROUTE_REGISTRY)
    out['ai-catalog.json']=json.dumps(catalog_data,ensure_ascii=False,indent=2)+'\n'
    # Preserve existing resource URLs, replacing manually maintained summaries with source-derived text.
    aliases={'exams':['ispyty/index.html','ru/ekzameny/index.html'],'b1-exam':['derzhavnyi-ispyt-b1/index.html','ru/gosudarstvennyj-ekzamen-b1/index.html'],'telc-exam':['telc-polskyi/index.html','ru/telc-polskij/index.html']}
    for name,paths in aliases.items():out['ai/'+name+'.md']='\n---\n\n'.join(out[md_path(Path(path)).as_posix()] for path in paths)
    start,end='# BEGIN GENERATED AI HEADERS','# END GENERATED AI HEADERS'
    old=(ROOT/'_headers').read_text() if (ROOT/'_headers').exists() else ''
    old=re.sub(re.escape(start)+'.*?'+re.escape(end)+r'\n?','',old,flags=re.S).rstrip()
    headers=start+'\n'
    canon={md_path(p['path']).as_posix():p['canonical'] for p in pages}
    for name in sorted(n for n in out if n.endswith('.md') or n in ('llms.txt','llms-full.txt','ai-catalog.json')):
        mime='application/json' if name.endswith('.json') else 'text/markdown' if name.endswith('.md') else 'text/plain'
        headers+=f'/{name}\n  Content-Type: {mime}; charset=utf-8\n  X-Content-Type-Options: nosniff\n'
        if name in canon:headers+=f'  Link: <{canon[name]}>; rel="canonical", <{BASE}/llms.txt>; rel="describedby"\n'
        headers+='\n'
    out['_headers']=(old+'\n\n' if old else '')+headers+end+'\n'
    return out
