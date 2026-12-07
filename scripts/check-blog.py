#!/usr/bin/env python3
"""Validate blog HTML, locale pairs, internal targets, sitemap and preserved chrome."""
import importlib.util,json,re,subprocess,sys
sys.dont_write_bytecode=True
from ai_resources import Parser
from url_routes import html_path
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('blog',ROOT/'scripts/build-blog.py');blog=importlib.util.module_from_spec(spec);spec.loader.exec_module(blog)
class Page(HTMLParser):
 def __init__(self,s):
  super().__init__(convert_charrefs=True);self.tags=[];self.feed(s)
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
errors=[]
article_pages={html_path('/'+a[lang]['path']):a for a in blog.ARTICLES for lang in blog.LOCALES}
def check(ok,msg):
 if not ok:errors.append(msg)
for name,expected in blog.outputs().items():
 p=ROOT/name;s=p.read_text();check(s==expected,name+': stale')
 if not name.endswith('.html'):continue
 parsed=Page(s); tags=parsed.tags; lang='ru' if name.startswith('ru/') else 'uk'
 article=article_pages.get(name)
 check(sum(t=='h1' for t,a in tags)==1,name+': h1')
 check(sum(t=='main' for t,a in tags)==1,name+': main')
 for key in ['description','robots']:
  check(sum(t=='meta' and a.get('name')==key for t,a in tags)==1,name+': '+key)
 url='/'+name.removesuffix('index.html')
 check(any(t=='link' and a.get('rel')=='canonical' and a.get('href')==blog.BASE+url for t,a in tags),name+': canonical')
 ids=[a['id'] for t,a in tags if 'id' in a];check(len(ids)==len(set(ids)),name+': duplicate ids')
 for t,a in tags:
  if t=='link' and a.get('hreflang') in ['uk','ru']:
   target=ROOT/html_path(urlsplit(a['href']).path);check(target.exists(),name+': alternate absent')
   if target.exists():check(f'hreflang="{lang}" href="{blog.BASE}{url}"' in target.read_text(),name+': hreflang reciprocity')
  for attr in ['href','src']:
   if attr not in a:continue
   u=urlsplit(a[attr])
   if u.scheme or u.netloc:continue
   target=ROOT/unquote(u.path).lstrip('/') if u.path.startswith('/') else p.parent/unquote(u.path) if u.path else p
   if target.is_dir():target=target/'index.html'
   check(target.exists(),name+': broken '+a[attr])
   if target.exists() and u.fragment and target.suffix=='.html':
    check(any(at.get('id')==u.fragment for _,at in Page(target.read_text()).tags),name+': missing anchor '+a[attr])
 main=s.split('<main',1)[1].split('</main>',1)[0]
 credits=blog.article_credit(lang,article) if article else {}
 dates=blog.article_dates(lang,article) if article else {}
 byline_name=article[lang].get('byline') if article else None
 expected_photos=([blog.SCHOOL_BYLINE_IMAGE] if byline_name else
                  [credit['image'].removeprefix(blog.BASE) for credit in credits.values() if credit['@type']=='Person'])
 main_tree=Parser('<main'+main+'</main>').root
 bylines=[node for node in main_tree.all() if node.has('blog-byline')]
 main_photos=[node.attrs.get('src') for node in main_tree.all('img')]
 byline_photos=[node.attrs.get('src') for byline in bylines for node in byline.all('img')]
 check(main_photos==byline_photos==expected_photos and '<svg' not in main,name+': unexpected main image')
 check(len(bylines)==bool(article),name+': article byline')
 if article:
  author=credits['author']
  links=[node for byline in bylines for node in byline.all('a') if node.attrs.get('rel')=='author']
  author_name=byline_name or author['name']
  author_href=blog.LOCALES[lang]['root'] if byline_name else author['url'].removeprefix(blog.BASE)
  check(author['@type']==('EducationalOrganization' if byline_name else 'Person')
        and len(links)==1 and links[0].text()==author_name
        and links[0].attrs.get('href')==author_href,name+': visible author')
  check([a['content'] for t,a in tags if t=='meta' and a.get('name')=='author']==[author_name],name+': author meta')
  check([a['content'] for t,a in tags if t=='meta' and a.get('property')=='article:author']==[author['url']],name+': article:author')
 for key,prop in [('datePublished','published_time'),('dateModified','modified_time')]:
  expected=[dates[key]] if key in dates else []
  check([a['content'] for t,a in tags if t=='meta' and a.get('property')=='article:'+prop]==expected,name+': article:'+prop)
 if 'datePublished' in dates:
  check(any(node.attrs.get('datetime')==dates['datePublished'] for byline in bylines for node in byline.all('time')),name+': visible publication date')
 for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>',s,re.S):
  d=json.loads(raw)
  schema_types=['Blog','BlogPosting','BreadcrumbList']
  if article and article.get('faq'):
   schema_types.append('FAQPage')
  check(d['@type'] in schema_types,name+': schema type')
  permitted_image=any(s in name for s in ('krainy-ta-mista-polskoiu','strany-i-goroda-na-polskom','falshyvi-druzi-perekladacha','lozhnye-druzya-perevodchika'))
  forbidden=['aggregateRating']+([] if permitted_image else ['image'])
  invented=[k for k in forbidden if k in d]
  check(not invented,name+': invented schema fields: '+', '.join(invented))
  if d['@type']=='BlogPosting':
   check(article is not None and d.get('publisher')==blog.PUBLISHER,name+': article publisher')
   check({key:d[key] for key in ('author','editor') if key in d}==credits,name+': unapproved author or editor')
   check({key:d[key] for key in ('datePublished','dateModified') if key in d}==dates,name+': article schema dates')
  else:
   check(not any(key in d for key in ('author','editor','datePublished','dateModified')),name+': unexpected article metadata')
 if 'filmy' in name:
  text=re.sub('<[^>]+>',' ',main)
  check(not re.search(r'[\u2010-\u2015\u2212]',text),name+': dash in article')
  for title in ['Świnka Peppa','Rodzinka.pl','Listy do M.','Na Wspólnej','M jak miłość','1670','Ranczo','Znachor']:
   check(title in text,name+': missing film '+title)
  for key in ['twitter:card','twitter:title','twitter:description']:
   check(any(t=='meta' and a.get('name')==key for t,a in tags),name+': '+key)
  check('noindex' not in s,name+': noindex')
 source=(ROOT/blog.LOCALES[lang]['source']).read_text()
 for pattern in [r'<footer\b.*?</footer>',r'<aside class="social-tab".*?</aside>']:
  check(re.search(pattern,s,re.S)[0]==re.search(pattern,source,re.S)[0],name+': chrome changed')
 for a in re.findall(r'<div class="language-switcher".*?</div>',s,re.S):
  check(f'href="{url}" lang="{lang}" aria-current="page"' in a,name+': language switch')
 if article:
  min_words=700 if 'filmy' in name else 900 if article.get('interactive') else 800
  check(len(re.sub('<[^>]+>',' ',main).split())>min_words,name+': article incomplete')
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
urls=[n.text for n in ET.parse(ROOT/'sitemap.xml').findall('s:url/s:loc',ns)]
check(len(urls)==len(set(urls)),'sitemap duplicate URLs')
for n in blog.outputs():
 if n.endswith('.html'):check(blog.BASE+'/'+n.removesuffix('index.html') in urls,n+': absent in sitemap')
if errors:raise SystemExit('\n'.join(errors))
print(f'PASS: {len(blog.LOCALES)*(1+len(blog.ARTICLES))} pages; content, metadata, schema, links, locale pairs and sitemap.')
