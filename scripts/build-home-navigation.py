#!/usr/bin/env python3
"""Build the two compact homepage navigation sections from canonical site data."""

from html import escape
import json
from pathlib import Path
import re
import runpy
import sys

sys.dont_write_bytecode = True
from ai_resources import BASE, BEGIN, ROOT, Parser, absolute
from url_routes import html_path

TESTING = runpy.run_path(str(ROOT / 'scripts/build-test-center.py'))
COPY = {
    'uk': {
        'team': 'Наші викладачі', 'team_intro': 'Познайомтеся з командою Expres Polish.',
        'profile': 'Детальніше', 'all_teachers': 'Усі викладачі школи',
        'previous': 'Попередній викладач', 'next': 'Наступний викладач',
        'experience': 'Досвід викладання:', 'experience_prefix': 'Досвід', 'experience_suffix': 'досвіду',
        'tests': 'Перевірте свою польську', 'test_intro': '{count} завдань · Безкоштовно · Без реєстрації',
        'start': 'Розпочати', 'all_tests': 'Усі онлайн-тести', 'placement': 'Визначення рівня',
        'questions': '{count} запитань', 'minutes': 'хв',
    },
    'ru': {
        'team': 'Наши преподаватели', 'team_intro': 'Познакомьтесь с командой Expres Polish.',
        'profile': 'Подробнее', 'all_teachers': 'Все преподаватели школы',
        'previous': 'Предыдущий преподаватель', 'next': 'Следующий преподаватель',
        'experience': 'Опыт преподавания:', 'experience_prefix': 'Опыт', 'experience_suffix': 'опыта',
        'tests': 'Проверьте свой польский', 'test_intro': '{count} заданий · Бесплатно · Без регистрации',
        'start': 'Начать', 'all_tests': 'Все онлайн-тесты', 'placement': 'Определение уровня',
        'questions': '{count} вопросов', 'minutes': 'мин',
    },
}


def teacher_cards(team_url, copy):
    team = Parser((ROOT / html_path(team_url)).read_text()).root
    schemas = (json.loads(script.text_raw()) for script in team.all('script')
               if script.attrs.get('type') == 'application/ld+json')
    school = next(schema['about'] for schema in schemas if schema['@type'] == 'AboutPage')
    people = {person['image']: person for person in school['employee']}
    cards = []
    person_ids = []
    for teacher in (node for node in team.all('article') if node.has('teacher-card')):
        name = next(teacher.all('h3')).text()
        photo = next(teacher.all('img')).attrs['src']
        person = people[absolute(photo, BASE)]
        if name != person['name']:
            raise ValueError(f'Teacher name does not match Person data: {name}')
        person_ids.append(person['@id'])
        duration = next(node.text().removeprefix(copy['experience']).strip()
                        for node in teacher.all('p') if node.has('teacher-card__detail')
                        and node.text().startswith(copy['experience']))
        fact = (f'{duration} {copy["experience_suffix"]}' if duration[0].isdigit()
                else f'{copy["experience_prefix"]} {duration}')
        portrait = f'/img/home-teachers/{Path(photo).stem}.webp'
        if not (ROOT / portrait.lstrip('/')).is_file():
            raise ValueError(f'Missing homepage portrait: {portrait}')
        image = f'<img src="{portrait}" alt="" width="224" height="224" loading="lazy" decoding="async">'
        url = f'{team_url}#{teacher.attrs.get("id", "teachers")}'
        cards.append(card(name, fact, image, url, copy['profile'], person['@id'].split('#')[-1], teacher=True))
    return cards, person_ids, school['@id']


def quiz_cards(lang, copy):
    cards, items = [], []
    icons = {'b1': 'cap', 'b2': 'cap', 'placement': 'chart', 'quick': 'bolt'}
    for key, test in TESTING['TESTS'].items():
        name = copy['placement'] if key == 'placement' else test[lang]['cardTitle']
        meta = copy['questions'].format(count=test['count'])
        if test['type'] == 'practice':
            meta += f' · {test["timer"]} {copy["minutes"]}'
        elif key == 'placement':
            meta = f'{test["level"]} · {meta}'
        url = TESTING['route'](lang, key)
        cards.append(card(name, meta, TESTING['icon'](icons[key]), url, copy['start'], key))
        items.append({'@type': 'ListItem', 'position': len(items) + 1, 'name': name, 'url': BASE + url})
    return cards, items


def card(title, meta, visual, url, label, key, teacher=False):
    surface, heading, visual_class = ('card card__front', 'card__title', 'card__icon') if teacher else (
        'step', 'step__title', 'step__number')
    description = '' if teacher else ' class="step__text"'
    return (
        f'            <article class="{surface} home-nav-card">\n'
        f'              <span class="{visual_class}" aria-hidden="true">{visual}</span>\n'
        f'              <h3 class="{heading}" id="home-{key}">{escape(title)}</h3>\n'
        f'              <p{description}>{escape(meta)}</p>\n'
        f'              <a class="home-nav-link" href="{escape(url)}" data-home-item="{key}" '
        f'aria-labelledby="home-{key}-action home-{key}"><span id="home-{key}-action">{escape(label)}</span>'
        '<span aria-hidden="true"> →</span></a>\n'
        '            </article>'
    )


def carousel_buttons(copy):
    buttons = []
    for direction, path in [('previous', 'm14 6-6 6 6 6'), ('next', 'm10 6 6 6-6 6')]:
        buttons.append(
            f'            <button class="btn btn--ghost" type="button" aria-label="{copy[direction]}" aria-controls="home-teacher-list" '
            f'data-home-scroll="{direction}"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'<path d="{path}"/></svg></button>'
        )
    return '          <div class="home-nav-controls" hidden>\n' + '\n'.join(buttons) + '\n          </div>\n'


def section(key, title, intro, cards, url, button, controls=''):
    teachers = key == 'teachers'
    list_attrs = 'class="cards home-nav-list" id="home-teacher-list"' if teachers else 'class="steps home-nav-list"'
    roster_start = '          <div class="home-nav-carousel">\n' if teachers else ''
    roster_end = f'{controls}          </div>\n' if teachers else ''
    soft = ' section--soft' if teachers else ''
    return (
        f'      <section class="section{soft} home-nav" data-home-navigation="{key}" aria-labelledby="home-{key}-title">\n'
        '        <div class="container">\n'
        f'          <h2 class="section__title" id="home-{key}-title">{escape(title)}</h2>\n'
        f'          <p class="section__subtitle">{escape(intro)}</p>\n'
        f'{roster_start}'
        f'          <div {list_attrs}>\n'
        + '\n'.join(cards) + '\n'
        '          </div>\n'
        f'{roster_end}'
        '          <div class="home-nav-cta">\n'
        f'            <a class="btn btn--primary" href="{url}" data-home-hub>{escape(button)}</a>\n'
        '          </div>\n'
        '        </div>\n'
        '      </section>\n'
    )


def insert(source, name, content, before):
    start, end = f'<!-- HOME NAVIGATION {name} -->', f'<!-- /HOME NAVIGATION {name} -->'
    source = re.sub(r'^ *' + re.escape(start) + r'.*?' + re.escape(end) + '\n', '', source, flags=re.M | re.S)
    position = before(source)
    return source[:position] + f'      {start}\n{content}      {end}\n' + source[position:]


def render(source, lang):
    copy = COPY[lang]
    home_url = '/' if lang == 'uk' else '/ru/'
    team_url = home_url + 'nasha-komanda/'
    test_url = TESTING['route'](lang)
    teachers, person_ids, organization = teacher_cards(team_url, copy)
    tests, items = quiz_cards(lang, copy)
    bank_size = len(TESTING['BANK']['questions'])
    source = insert(source, 'TEACHERS', section('teachers', copy['team'], copy['team_intro'], teachers,
                    team_url, copy['all_teachers'], carousel_buttons(copy)),
                    lambda page: page.rindex('      <!--', 0, page.index('\n      HOW\n')))
    source = insert(source, 'TESTS', section('tests', copy['tests'], copy['test_intro'].format(count=bank_size),
                    tests, test_url, copy['all_tests']),
                    lambda page: page.rindex('      <!--', 0, page.index('\n      MODAL\n')))
    home = BASE + home_url
    list_id = home + '#home-tests-title'
    schema = TESTING['ld']({'@graph': [
        {'@type': 'WebPage', '@id': home + '#webpage', 'url': home, 'inLanguage': lang,
         'about': {'@id': organization}, 'mentions': [{'@id': key} for key in [*person_ids, list_id]]},
        {'@type': 'ItemList', '@id': list_id, 'name': copy['tests'], 'itemListElement': items},
    ]})
    assets = ('    <link rel="stylesheet" href="/styles/home-navigation.css">\n'
              '    <script defer src="/scripts/home-navigation.js"></script>\n'
              f'    {schema}\n')
    source = re.sub(r'("@type": "EducationalOrganization",\n)(?!\s*"@id")',
                    lambda match: match[1] + f'        "@id": "{organization}",\n', source, count=1)
    return insert(source, 'ASSETS', assets, lambda page: page.rindex('\n', 0, page.index(BEGIN)) + 1)


if __name__ == '__main__':
    check = '--check' in sys.argv
    for lang, name in [('uk', 'index.html'), ('ru', 'ru/index.html')]:
        path = ROOT / name
        current = path.read_text()
        expected = render(current, lang)
        if check:
            if current != expected:
                raise SystemExit(f'Stale homepage navigation: {name}')
        elif current != expected:
            path.write_text(expected)
    print('Homepage navigation: ' + ('fresh' if check else 'generated') + ' (UA/RU)')
