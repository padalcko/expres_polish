#!/usr/bin/env python3
"""Build static bilingual blog from HTML fragments and existing locale chrome.
Run python3 scripts/build-blog.py; --check verifies generated output freshness.
"""
from pathlib import Path
from html import escape
from functools import lru_cache
import json,re,sys
sys.dont_write_bytecode=True
from ai_resources import ARTICLE_LABELS, TESTING_LAUNCH, Parser, integrate, strip_integration
from url_routes import (build_route_registry, clean_path, html_path, normalize_html_urls,
                        normalize_sitemap_urls, redirects)
ROOT=Path(__file__).resolve().parents[1]
BASE='https://expres-polish.pl'
ROUTE_REGISTRY = {}
PUBLISHER = {'@type': 'EducationalOrganization', '@id': BASE+'/#organization', 'name': 'Expres Polish', 'url': BASE+'/'}
SCHOOL_BYLINE_IMAGE = '/img/nasha-komanda/expres-polish-byline.png'
VERBS = json.loads((ROOT / "content/blog/polish-verbs.json").read_text())
NUMBERS = json.loads((ROOT / "content/blog/numbers-dates-time.json").read_text())
CATEGORY_REGISTRY = json.loads((ROOT / "content/blog/categories.json").read_text())['categories']
CATEGORIES_BY_ID = {category['id']: category for category in CATEGORY_REGISTRY}
ARTICLES=[
 {'id': 'christmas-family', 'editorial_order': 3, 'category_id': 'culture-traditions', 'badges': {'uk': '', 'ru': ''}, 'author': 'person-nikola', 'published': '2026-12-18', 'modified': '2026-12-18', 'level': 'A1–B1', 'faq': True, 'about': ['Polish language', 'Polish Christmas traditions', 'Polish culture'], 'uk': {'path': 'blog/rizdvo-v-polshchi-rodynni-tradytsii/', 'title': 'Різдво в Польщі: більше ніж свято. Родина, традиції та польська культура', 'seo': 'Різдво в Польщі: родинні цінності та традиції | Expres Polish', 'description': 'Як поляки святкують Різдво? Дізнайтеся про Святвечір, облатку, 12 страв, родинні цінності та вивчіть 35 польських слів і фраз. Стаття з аудіо.', 'card': 'Чому Різдво має особливе значення для поляків? Познайомтеся з родинними традиціями, культурою Святвечора та корисною польською лексикою.'}, 'ru': {'path': 'ru/blog/rozhdestvo-v-polshe-semejnye-tradicii/', 'title': 'Рождество в Польше: больше чем праздник. Семья, традиции и польская культура', 'seo': 'Рождество в Польше: семейные ценности и традиции | Expres Polish', 'description': 'Как поляки празднуют Рождество? Сочельник, облатка, 12 блюд, семейные ценности и 35 полезных польских слов и фраз. Статья с аудио.', 'card': 'Почему Рождество имеет особое значение для поляков? Познакомьтесь с семейными традициями, культурой Сочельника и полезной польской лексикой.'}},
 {'id': 'pharmacy-polish', 'editorial_order': 1, 'category_id': 'everyday-polish', 'author': 'person-ola', 'published': '2026-12-18', 'modified': '2026-12-18', 'level': 'A1–A2', 'faq': True, 'interactive': True, 'widget': 'pharmacy-polish', 'about': ['Polish language', 'Pharmacy vocabulary', 'Polish language education'], 'uk': {'path': 'blog/polska-mova-v-aptetsi/', 'title': 'Польська мова в аптеці: корисні слова, фрази та діалоги', 'seo': 'Польська мова в аптеці: 60 слів, діалоги та тест | Expres Polish', 'description': 'Вивчіть польську мову для відвідування аптеки. 60 корисних слів і фраз, 6 практичних діалогів, електронний рецепт та інтерактивний тест.', 'card': 'Навчіться спілкуватися з фармацевтом польською, пояснювати симптоми, запитувати про ліки та користуватися електронним рецептом.'}, 'ru': {'path': 'ru/blog/polskij-yazyk-v-apteke/', 'title': 'Польский язык в аптеке: полезные слова, фразы и диалоги', 'seo': 'Польский язык в аптеке: 60 слов, диалоги и тест | Expres Polish', 'description': 'Изучите польский язык для посещения аптеки. 60 полезных слов и фраз, 6 практических диалогов, электронный рецепт и интерактивный тест.', 'card': 'Научитесь общаться с фармацевтом по-польски, объяснять симптомы, спрашивать о лекарствах и пользоваться электронным рецептом.'}},
 {'id':'car-service-polish', 'editorial_order': 2,'category_id':'everyday-polish','author':'person-svitlana-zahvozdkina','published':'2026-12-19','modified':'2026-12-19','level':'A2–B1','faq':True,'interactive':True,'widget':'car-service-polish','about':['Polish language','Automotive vocabulary','Polish language education'],'uk':{'path':'blog/polska-mova-v-avtoservisi/','title':'Польська мова на СТО та в автосервісі: як пояснити несправність автомобіля','seo':'Польська мова на СТО та в автосервісі: 60 слів і тест | Expres Polish','description':'Як спілкуватися з автомеханіком у Польщі? 60 польських слів і фраз, 6 практичних діалогів, автомобільна лексика та інтерактивний тест із 25 запитань.','card':'Навчіться описувати несправності автомобіля, записуватися на СТО, погоджувати вартість ремонту та спілкуватися з польським автомеханіком.'},'ru':{'path':'ru/blog/polskij-yazyk-v-avtoservise/','title':'Польский язык на СТО и в автосервисе: как объяснить неисправность автомобиля','seo':'Польский язык на СТО и в автосервисе: 60 слов и тест | Expres Polish','description':'Как общаться с автомехаником в Польше? 60 польских слов и фраз, 6 практических диалогов, автомобильная лексика и интерактивный тест из 25 вопросов.','card':'Научитесь описывать неисправности автомобиля, записываться на СТО, согласовывать стоимость ремонта и общаться с польским автомехаником.'}},
 {'id':'postal-services-polish', 'editorial_order': 4,'category_id':'everyday-polish','author':'person-daria','published':'2026-12-19','modified':'2026-12-19','level':'A1–B1','faq':True,'interactive':True,'widget':'postal-services-polish','about':['Polish language','Postal vocabulary','Polish language education'],'uk':{'path':'blog/polska-mova-na-poshti/','title':'Пошта в Польщі: як відправити та отримати посилку польською мовою','seo':'Польська мова на пошті: посилки, 60 слів і тест | Expres Polish','description':'Як відправити та отримати посилку в Польщі? 60 польських слів і фраз, пошта, кур’єри, поштомати, 6 діалогів та інтерактивний тест із 25 запитань.','card':'Навчіться відправляти й отримувати посилки, користуватися поштоматами, спілкуватися з кур’єрами та працівниками польської пошти.'},'ru':{'path':'ru/blog/polskij-yazyk-na-pochte/','title':'Почта в Польше: как отправить и получить посылку на польском языке','seo':'Польский язык на почте: посылки, 60 слов и тест | Expres Polish','description':'Как отправить и получить посылку в Польше? 60 польских слов и фраз, почта, курьеры, почтоматы, 6 диалогов и интерактивный тест из 25 вопросов.','card':'Научитесь отправлять и получать посылки, пользоваться почтоматами, общаться с курьерами и сотрудниками польской почты.'}},
 {'id': 'banking-polish', 'category_id': 'everyday-polish', 'author': 'person-daria', 'published': '2026-12-18', 'modified': '2026-12-18', 'level': 'A2–B1', 'faq': True, 'interactive': True, 'widget': 'banking-polish', 'about': ['Polish language', 'Banking vocabulary', 'Polish language education'], 'uk': {'path': 'blog/polska-mova-v-banku/', 'title': 'Польська мова в банку: як відкрити рахунок, оформити картку та спілкуватися з працівником', 'seo': 'Польська мова в банку: рахунок, картка, фрази й тест | Expres Polish', 'description': 'Як спілкуватися в польському банку? 60 слів і фраз, відкриття рахунку, банківська картка, перекази, 6 діалогів та інтерактивний тест.', 'card': 'Вивчіть польську лексику для відкриття банківського рахунку, оформлення картки, переказів та вирішення банківських питань.'}, 'ru': {'path': 'ru/blog/polskij-yazyk-v-banke/', 'title': 'Польский язык в банке: как открыть счёт, оформить карту и общаться с сотрудником', 'seo': 'Польский язык в банке: счёт, карта, фразы и тест | Expres Polish', 'description': 'Как общаться в польском банке? 60 слов и фраз, открытие счёта, банковская карта, переводы, 6 диалогов и интерактивный тест.', 'card': 'Изучите польскую лексику для открытия банковского счёта, оформления карты, переводов и решения банковских вопросов.'}},
 {'id': 'polish-shopping', 'category_id': 'everyday-polish', 'author': 'person-nikola', 'published': '2026-12-16', 'modified': '2026-12-16', 'level': 'A0–A2', 'faq': True, 'interactive': True, 'widget': 'polish-shopping', 'about': ['Polish language', 'Shopping', 'Polish language education'], 'series': 'Польська мова для життя в Польщі', 'uk': {'path': 'blog/polska-mova-v-mahazyni/', 'title': 'Польська мова в магазині та супермаркеті: 60 корисних слів, діалоги та тест', 'seo': 'Польська мова в магазині: 60 слів, діалоги та тест | Expres Polish', 'description': 'Вивчіть польську мову для покупок у Польщі. 60 корисних слів і фраз, 6 практичних діалогів, пояснення цін, акцій та інтерактивний тест.', 'card_title': 'Польська мова в магазині та супермаркеті', 'card': 'Навчіться робити покупки польською, розуміти цінники, акції та спілкуватися з продавцями. 60 слів, практичні діалоги й тест.'}, 'ru': {'path': 'ru/blog/polskij-yazyk-v-magazine/', 'title': 'Польский язык в магазине и супермаркете: 60 полезных слов, диалоги и тест', 'seo': 'Польский язык в магазине: 60 слов, диалоги и тест | Expres Polish', 'description': 'Выучите польский язык для покупок в Польше. 60 полезных слов и фраз, 6 практических диалогов, объяснение цен, акций и интерактивный тест.', 'card_title': 'Польский язык в магазине и супермаркете', 'card': 'Научитесь делать покупки на польском, понимать ценники, акции и общаться с продавцами. 60 слов, практические диалоги и тест.'}},
 {'id': 'phone-conversations', 'category_id': 'everyday-polish', 'author': 'person-svitlana-zahvozdkina', 'published': '2026-12-15', 'modified': '2026-12-15', 'level': 'A1–B1', 'faq': True, 'interactive': True, 'widget': 'phone-conversations', 'about': ['Polish language', 'Telephone conversations', 'Polish language education'], 'series': 'Польська мова для життя в Польщі', 'uk': {'path': 'blog/spilkuvannia-telefonom-polskoiu/', 'title': 'Як спілкуватися телефоном польською мовою: 60 корисних фраз, діалоги та тест', 'seo': 'Як розмовляти телефоном польською: 60 фраз і тест | Expres Polish', 'description': 'Навчіться спілкуватися телефоном польською мовою. 60 корисних фраз, 6 практичних діалогів, типові помилки та безкоштовний інтерактивний тест.', 'card_title': 'Як спілкуватися телефоном польською мовою', 'card': 'Навчіться телефонувати польською, домовлятися про зустрічі, записуватися до лікаря та спілкуватися з роботодавцями. 60 фраз, діалоги й тест.'}, 'ru': {'path': 'ru/blog/obshchenie-po-telefonu-na-polskom/', 'title': 'Как разговаривать по телефону на польском языке: 60 полезных фраз, диалоги и тест', 'seo': 'Как говорить по телефону на польском: 60 фраз и тест | Expres Polish', 'description': 'Научитесь разговаривать по телефону на польском языке. 60 полезных фраз, 6 практических диалогов, типичные ошибки и бесплатный интерактивный тест.', 'card_title': 'Телефонные разговоры на польском языке', 'card': 'Научитесь звонить на польском, договариваться о встречах, записываться к врачу и общаться с работодателями. 60 фраз, диалоги и тест.'}},
 NUMBERS['article'],
 VERBS["article"],
 {'id': 'apartment-rental', 'category_id': 'everyday-polish', 'author': 'person-nikola', 'published': '2026-12-08', 'modified': '2026-12-08', 'level': 'A1–A2', 'faq': True, 'interactive': True, 'widget': 'apartment-rental', 'uk': {'path': 'blog/orenda-kvartyry-v-polshchi/', 'title': 'Як орендувати квартиру в Польщі: польська лексика, запитання та діалоги', 'seo': 'Як орендувати квартиру в Польщі: польська мова та тест', 'description': 'Як орендувати квартиру в Польщі та спілкуватися з власником польською? 50 слів, 20 запитань, діалоги, приклади повідомлень і тест A1–A2.', 'card_title': 'Як орендувати квартиру в Польщі', 'card': 'Навчіться читати оголошення, спілкуватися з власником квартири, домовлятися про перегляд житла та розуміти основні умови оренди польською мовою.'}, 'ru': {'path': 'ru/blog/arenda-kvartiry-v-polshe/', 'title': 'Как снять квартиру в Польше: польская лексика, вопросы и диалоги', 'seo': 'Как снять квартиру в Польше: польский язык и тест', 'description': 'Как снять квартиру в Польше и общаться с владельцем по-польски? 50 слов, 20 вопросов, диалоги, примеры сообщений и интерактивный тест A1–A2.', 'card_title': 'Как снять квартиру в Польше', 'card': 'Научитесь читать объявления, общаться с владельцем квартиры, договариваться о просмотре жилья и понимать основные условия аренды на польском языке.'}},
 TESTING_LAUNCH,
 {'id': 'job-interview', 'category_id': 'everyday-polish', 'author': 'person-daria', 'published': '2026-12-07', 'level': 'A2–B1', 'faq': True, 'interactive': True, 'widget': 'job-interview',
  'uk': {'path': 'blog/rozmova-na-spivbesidi-polskoiu/', 'title': 'Як пройти співбесіду польською мовою: 25 запитань роботодавця та готові відповіді', 'seo': 'Співбесіда польською: 25 запитань і відповідей', 'description': 'Як пройти співбесіду польською мовою? 25 запитань роботодавця, готові відповіді, професійна лексика, діалог та інтерактивний тест A2–B1.', 'card_title': 'Як пройти співбесіду польською мовою', 'card': 'Підготуйтеся до співбесіди в Польщі: 25 запитань роботодавця, приклади відповідей, корисні фрази та інтерактивний тест.'},
  'ru': {'path': 'ru/blog/sobesedovanie-na-polskom-yazyke/', 'title': 'Как пройти собеседование на польском языке: 25 вопросов работодателя и готовые ответы', 'seo': 'Собеседование на польском: 25 вопросов и ответов', 'description': 'Как пройти собеседование на польском языке? 25 вопросов работодателя, примеры ответов, профессиональная лексика, диалог и интерактивный тест A2–B1.', 'card_title': 'Как пройти собеседование на польском языке', 'card': 'Подготовьтесь к собеседованию в Польше: 25 вопросов работодателя, примеры ответов, полезные фразы и интерактивный тест.'}},
 {'id': 'telc-retelling', 'category_id': 'exams-certificates', 'author': 'person-daria', 'published': '2026-11-30', 'badge': 'Практикум B1–B2',
  'uk': {'path': 'blog-pidgotovka-do-telc-perekaz-tekstiv.html', 'title': 'Як навчитися переказувати тексти польською мовою та підготуватися до усної частини TELC B1–B2', 'seo': 'Підготовка до TELC B1–B2: переказ текстів польською', 'description': 'Як навчитися переказувати тексти польською мовою та підготуватися до TELC B1–B2. Методика навчання, приклади відповідей, корисні фрази та практичні вправи.', 'card': 'Навчіться переказувати польські тексти, формулювати власну думку та впевнено відповідати на запитання. Практична методика підготовки до TELC.'},
  'ru': {'path': 'ru/blog-podgotovka-k-telc-pereskaz-tekstov.html', 'title': 'Как научиться пересказывать тексты на польском языке и подготовиться к устной части TELC B1–B2', 'seo': 'Подготовка к TELC B1–B2: пересказ текстов на польском', 'description': 'Как научиться пересказывать тексты на польском языке и подготовиться к TELC B1–B2. Методика обучения, примеры ответов, полезные фразы и практические упражнения.', 'card': 'Научитесь пересказывать польские тексты, формулировать собственное мнение и уверенно отвечать на вопросы. Практическая методика подготовки к TELC.'}},
 {'id': 'christmas-new-year', 'category_id': 'culture-traditions', 'author': 'person-nikola', 'published': '2026-11-30', 'badges': {'uk': 'Свята', 'ru': 'Праздники'},
  'uk': {'path': 'blog-rizdvo-novyi-rik-u-polshchi.html', 'title': 'Різдво та Новий рік у Польщі: привітання, традиції та корисні фрази', 'card_title': 'Різдво та Новий рік у Польщі: традиції та привітання', 'seo': 'Різдво та Новий рік у Польщі: привітання польською', 'description': 'Як святкують Різдво та Новий рік у Польщі? Польські традиції, різдвяні страви, привітання та корисні фрази з українським перекладом.', 'card': 'Дізнайтеся, як поляки святкують Різдво та Новий рік, як привітати друзів і колег польською та що говорити за святковим столом.'},
  'ru': {'path': 'ru/blog-rozhdestvo-novyy-god-v-polshe.html', 'title': 'Рождество и Новый год в Польше: поздравления, традиции и полезные фразы', 'card_title': 'Рождество и Новый год в Польше: традиции и поздравления', 'seo': 'Рождество и Новый год в Польше: поздравления на польском', 'description': 'Как празднуют Рождество и Новый год в Польше? Польские традиции, праздничные блюда, поздравления и полезные фразы с русским переводом.', 'card': 'Узнайте, как поляки празднуют Рождество и Новый год, как поздравить друзей и коллег на польском и что говорить за праздничным столом.'}},
 {'id': 'gen-z-slang', 'category_id': 'spoken-polish', 'author': 'person-nikola', 'published': '2026-11-26', 'badges': {'uk': 'Розмовна мова', 'ru': 'Разговорная речь'}, 'uk': {'path': 'blog-polskyi-molodizhnyi-sleng.html', 'title': 'Польський молодіжний сленг: як спілкується покоління Z у Польщі', 'card_title': 'Польський молодіжний сленг: 20 слів покоління Z', 'seo': 'Польський молодіжний сленг: 20 слів покоління Z | Expres Polish', 'description': 'Що означають essa, rel, sigma, bambik та інші слова польського молодіжного сленгу? 20 виразів із поясненнями, прикладами та перекладом.', 'card': 'Що означають essa, rel, sigma та bambik? Знайомимося з польським молодіжним сленгом і живою мовою покоління Z.'}, 'ru': {'path': 'ru/blog-polskij-molodezhnyj-sleng.html', 'title': 'Польский молодёжный сленг: как общается поколение Z в Польше', 'card_title': 'Польский молодёжный сленг: 20 слов поколения Z', 'seo': 'Польский молодёжный сленг: 20 слов поколения Z | Expres Polish', 'description': 'Что означают essa, rel, sigma, bambik и другие слова польского молодёжного сленга? 20 выражений с объяснениями, примерами и переводом.', 'card': 'Что означают essa, rel, sigma и bambik? Знакомимся с польским молодёжным сленгом и живым языком поколения Z.'}},
 {'id': 'false-friends', 'category_id': 'vocabulary-grammar', 'author': 'person-ola', 'published': '2026-11-25', 'badge': 'Тест 🦝', 'interactive': True, 'widget': 'false-friends', 'uk': {'path': 'blog-falshyvi-druzi-perekladacha.html', 'title': 'Фальшиві друзі перекладача: 30 польських слів, які легко зрозуміти неправильно', 'card_title': 'Фальшиві друзі перекладача: 30 польських слів', 'seo': 'Фальшиві друзі перекладача: 30 польських слів і тест', 'description': '30 польських слів, які легко зрозуміти неправильно. Переклади, приклади речень, практичні діалоги та інтерактивний тест від Expres Polish.', 'card': 'Чому owoce означає фрукти, pensja — зарплату, а dywan — килим? Вивчайте польські слова, які легко зрозуміти неправильно, та перевірте свої знання за допомогою інтерактивного тесту.'}, 'ru': {'path': 'ru/blog-lozhnye-druzya-perevodchika.html', 'title': 'Ложные друзья переводчика: 30 польских слов, которые легко понять неправильно', 'card_title': 'Ложные друзья переводчика: 30 польских слов', 'seo': 'Ложные друзья переводчика: 30 польских слов и тест', 'description': '30 польских слов, которые легко понять неправильно. Переводы, примеры предложений, практические диалоги и интерактивный тест от Expres Polish.', 'card': 'Почему owoce означает фрукты, pensja — зарплату, а dywan — ковёр? Изучайте польские слова, которые легко понять неправильно, и проверьте свои знания с помощью интерактивного теста.'}},
 {'id': 'geography', 'category_id': 'vocabulary-grammar', 'author': 'person-svitlana-zahvozdkina', 'published': '2026-11-25', 'badge': 'Тест 🌍', 'interactive': True, 'widget': 'geography', 'uk': {'path': 'blog-krainy-ta-mista-polskoiu.html', 'title': 'Чому Італія польською Włochy, а Німеччина Niemcy? Вивчаємо географічні назви польською мовою', 'card_title': 'Країни та міста польською мовою: назви, відмінювання і тест', 'seo': 'Країни та міста польською: назви, відмінювання і тест', 'description': 'Вивчайте назви країн і міст польською, правильне відмінювання та прийменники. Таблиці, приклади й тест із 10 запитань від Expres Polish.', 'card': 'Чому Італія польською Włochy, а Німеччина Niemcy? Вивчайте географічні назви, правильне відмінювання та прийменники. Закріпіть знання за допомогою інтерактивного тесту з 10 запитань.'}, 'ru': {'path': 'ru/blog-strany-i-goroda-na-polskom.html', 'title': 'Почему Италия по-польски Włochy, а Германия Niemcy? Изучаем географические названия на польском языке', 'card_title': 'Страны и города на польском языке: названия, склонение и тест', 'seo': 'Страны и города на польском языке: склонение и тест', 'description': 'Названия стран и городов на польском языке, правила склонения, предлоги и примеры. Интерактивный тест из 10 вопросов от Expres Polish.', 'card': 'Почему Италия по-польски Włochy, а Германия Niemcy? Изучайте географические названия, правильное склонение и предлоги. Закрепите знания с помощью интерактивного теста из 10 вопросов.'}},
 {'id': 'restaurant', 'category_id': 'everyday-polish', 'author': 'person-ola', 'badge': 'Тест', 'interactive': True, 'widget': 'restaurant', 'published': '2026-11-21', 'uk': {'path': 'blog-yak-zamovyty-yizhu-polskoyu.html', 'title': 'Як замовити їжу в ресторані польською: меню, діалоги та корисні фрази', 'seo': 'Як замовити їжу польською: ресторан, меню та діалоги', 'description': 'Вчимося замовляти їжу в Польщі: польські фрази для ресторану, меню, спілкування з офіціантом, оплата рахунку та тест із 10 запитань.', 'card': 'Вчимося замовляти їжу в Польщі: польські фрази для ресторану, меню, спілкування з офіціантом, оплата рахунку та тест із 10 запитань.'}, 'ru': {'path': 'ru/blog-kak-zakazat-edu-na-polskom.html', 'title': 'Как заказать еду в ресторане на польском: меню, диалоги и полезные фразы', 'seo': 'Как заказать еду на польском: ресторан, меню и диалоги', 'description': 'Учимся заказывать еду в Польше: польские фразы для ресторана, меню, общение с официантом, оплата счёта и тест из 10 вопросов.', 'card': 'Учимся заказывать еду в Польше: польские фразы для ресторана, меню, общение с официантом, оплата счёта и тест из 10 вопросов.'}},
 {'id': 'office', 'category_id': 'everyday-polish', 'author': 'person-ola', 'badge': 'Тест', 'interactive': True, 'widget': 'office', 'published': '2026-11-19', 'uk': {'path': 'blog-yak-spilkuvatysia-v-uzhondi-polskoyu.html', 'title': 'Як спілкуватися в ужонді польською: PESEL, meldunek, документи та корисні фрази', 'seo': 'Як спілкуватися в ужонді польською: PESEL, meldunek і фрази', 'description': 'Вчимо польську для візиту до ужонду: PESEL, meldunek, документи, заяви, корисні діалоги та тест із 10 запитань від Expres Polish.', 'card': 'Вчимо польську для візиту до ужонду: PESEL, meldunek, документи, заяви, корисні діалоги та тест із 10 запитань від Expres Polish.'}, 'ru': {'path': 'ru/blog-kak-obshchatsya-v-uzhonde-na-polskom.html', 'title': 'Как общаться в польском ужонде: PESEL, meldunek, документы и полезные фразы', 'seo': 'Как общаться в ужонде на польском: PESEL, meldunek и фразы', 'description': 'Учим польский для посещения ужонда: PESEL, meldunek, документы, заявления, полезные диалоги и тест из 10 вопросов от Expres Polish.', 'card': 'Учим польский для посещения ужонда: PESEL, meldunek, документы, заявления, полезные диалоги и тест из 10 вопросов от Expres Polish.'}},
 {'id': 'home-learning', 'category_id': 'learning-tips', 'author': 'person-svitlana-zahvozdkina', 'published': '2026-11-11', 'badges': {'uk': 'Навчання', 'ru': 'Обучение'}, 'uk': {'path': 'blog-yak-vyvchyty-polsku-movu-vdoma.html', 'title': 'Як самостійно вивчати польську мову вдома та не втратити мотивацію', 'seo': 'Як вивчити польську вдома самостійно | Expres Polish', 'description': 'Як самостійно вивчити польську мову вдома? Простий план занять, корисні звички, типові помилки та поради викладачів Expres Polish.', 'card': 'Як самостійно вивчити польську мову вдома? Простий план занять, корисні звички, типові помилки та поради викладачів Expres Polish.', 'aliases': ['/blog/yak-vyvchyty-polsku-movu-vdoma/', '/blog/yak-vyvchyty-polsku-movu-vdoma']}, 'ru': {'path': 'ru/blog-kak-vyuchit-polskij-yazyk-doma.html', 'title': 'Как самостоятельно выучить польский язык дома и не потерять мотивацию', 'seo': 'Как выучить польский дома самостоятельно | Expres Polish', 'description': 'Как самостоятельно выучить польский язык дома? Простой план занятий, полезные привычки, распространённые ошибки и советы школы Expres Polish.', 'card': 'Как самостоятельно выучить польский язык дома? Простой план занятий, полезные привычки, распространённые ошибки и советы школы Expres Polish.', 'aliases': ['/ru/blog/kak-vyuchit-polskij-yazyk-doma/', '/ru/blog/kak-vyuchit-polskij-yazyk-doma']}},
 {'id': 'slang', 'category_id': 'spoken-polish', 'author': 'person-nikola', 'published': '2026-11-11', 'badges': {'uk': 'Розмовна мова', 'ru': 'Разговорная речь'}, 'uk': {'path': 'blog-polskyi-sleng-i-rozmovni-vyrazy.html', 'title': 'Польський сленг: слова та вирази, які ви почуєте в повсякденному житті', 'seo': 'Польський сленг і розмовні вирази з прикладами | Expres Polish', 'description': 'Популярний польський сленг: spoko, ogarniać, ziomek, sztos, masakra та інші вирази. Значення, переклад і приклади живої польської мови.', 'card': 'Популярний польський сленг: spoko, ogarniać, ziomek, sztos, masakra та інші вирази. Значення, переклад і приклади живої польської мови.', 'aliases': ['/blog/polskyi-sleng-i-rozmovni-vyrazy/', '/blog/polskyi-sleng-i-rozmovni-vyrazy']}, 'ru': {'path': 'ru/blog-polskij-sleng-i-razgovornye-vyrazheniya.html', 'title': 'Польский сленг: слова и выражения, которые вы услышите в повседневной жизни', 'seo': 'Польский сленг и разговорные выражения | Expres Polish', 'description': 'Популярный польский сленг: spoko, ogarniać, ziomek, sztos, masakra и другие выражения. Значение, перевод и примеры живого польского языка.', 'card': 'Популярный польский сленг: spoko, ogarniać, ziomek, sztos, masakra и другие выражения. Значение, перевод и примеры живого польского языка.', 'aliases': ['/ru/blog/polskij-sleng-i-razgovornye-vyrazheniya/', '/ru/blog/polskij-sleng-i-razgovornye-vyrazheniya']}},

 {'id': 'doctor', 'category_id': 'everyday-polish', 'author': 'person-ola', 'published': '2026-11-06', 'badge': 'Тест 🧑\u200d⚕️', 'interactive': True, 'widget': 'doctor', 'created': '2026-11-06', 'uk': {'title': 'Як записатися до лікаря в Польщі: корисні польські фрази та діалоги', 'path': 'blog-yak-zapysatysia-do-likaria-v-polshchi.html', 'seo': 'Як записатися до лікаря в Польщі: фрази та діалоги', 'description': 'Вчимося записуватися до лікаря польською. Корисні слова, діалоги в реєстратурі, NFZ, опис симптомів і тест із 10 запитань.', 'card': 'Вчимося записуватися до лікаря польською. Корисні слова, діалоги в реєстратурі, NFZ, опис симптомів і тест із 10 запитань.'}, 'ru': {'title': 'Как записаться к врачу в Польше: полезные польские фразы и диалоги', 'path': 'ru/blog-kak-zapisatsya-k-vrachu-v-polshe.html', 'seo': 'Как записаться к врачу в Польше: фразы и диалоги', 'description': 'Учимся записываться к врачу на польском языке. Полезные слова, диалоги, запись через NFZ, описание симптомов и тест из 10 вопросов.', 'card': 'Учимся записываться к врачу на польском языке. Полезные слова, диалоги, запись через NFZ, описание симптомов и тест из 10 вопросов.'}},
 {'id': 'holidays', 'category_id': 'culture-traditions', 'author': 'person-svitlana-zahvozdkina', 'badges': {'uk': 'Побут', 'ru': 'Быт'}, 'published': '2026-11-05', 'uk': {'title': 'Польські свята очима українців: традиції, звичаї та особливості життя в Польщі', 'path': 'blog-polski-sviata-ta-tradytsii.html', 'seo': 'Польські свята та традиції | Що варто знати українцям у Польщі', 'description': 'Дізнайтеся про польські свята, Різдво, Великдень, День незалежності, majówkę та інші традиції. Корисні польські слова й поради від Expres Polish.', 'card': 'Польські свята, традиції та корисні фрази для повсякденного життя в Польщі.'}, 'ru': {'title': 'Польские праздники глазами украинцев: традиции, обычаи и особенности жизни в Польше', 'path': 'ru/blog-polskie-prazdniki-i-tradicii.html', 'seo': 'Польские праздники и традиции | Что нужно знать в Польше', 'description': 'Узнайте о польских праздниках, Рождестве, Пасхе, Дне независимости, majówka и других традициях. Полезные польские фразы и советы от Expres Polish.', 'card': 'Польские праздники, традиции и полезные фразы для повседневной жизни в Польше.'}},
 {'id': 'introduction', 'category_id': 'spoken-polish', 'author': 'person-svitlana-zahvozdkina', 'published': '2026-11-03', 'badge': 'Тест', 'interactive': True, 'created': '2026-11-03', 'uk': {'title': 'Як розповісти про себе польською мовою: фрази, приклади та тест', 'path': 'blog-yak-rozpovisty-pro-sebe-polskoyu.html', 'seo': 'Як розповісти про себе польською мовою: фрази, приклади та тест | Expres Polish', 'description': 'Фрази та приклади самопрезентації польською, типові помилки, тест із 10 запитань і конструктор власної розповіді.', 'card': 'Фрази та приклади самопрезентації польською, типові помилки, тест із 10 запитань і конструктор власної розповіді.'}, 'ru': {'title': 'Как рассказать о себе на польском языке: фразы, примеры и тест', 'path': 'ru/blog-kak-rasskazat-o-sebe-na-polskom.html', 'seo': 'Как рассказать о себе на польском языке: фразы, примеры и тест | Expres Polish', 'description': 'Фразы и примеры самопрезентации на польском, типичные ошибки, тест из 10 вопросов и конструктор собственного рассказа.', 'card': 'Фразы и примеры самопрезентации на польском, типичные ошибки, тест из 10 вопросов и конструктор собственного рассказа.'}},
 {'id': 'films', 'category_id': 'learning-tips', 'author': 'person-nikola', 'published': '2026-10-28', 'badge': '🔥🔥🔥', 'ru': {'path': 'ru/blog-polskie-filmy-i-serialy-dlya-izucheniya-yazyka.html', 'title': 'Какие польские фильмы и сериалы смотреть, чтобы быстрее выучить польский язык', 'seo': 'Польские фильмы и сериалы для изучения языка | Expres Polish', 'description': 'Какие фильмы и сериалы помогут выучить польский язык? Подборка для уровней A1, A2 и B1, советы по просмотру и изучению польского с Expres Polish.', 'card': 'Фильмы и сериалы для уровней A1, A2 и B1, советы по просмотру с субтитрами.'}, 'uk': {'path': 'blog-polski-filmy-ta-serialy-dlya-vyvchennya-movy.html', 'title': 'Які польські фільми та серіали дивитися, щоб швидше вивчити польську мову', 'seo': 'Польські фільми та серіали для вивчення мови | Expres Polish', 'description': 'Які польські фільми та серіали допоможуть вивчити мову? Добірка для рівнів A1, A2 і B1, поради щодо перегляду та навчання від Expres Polish.', 'card': 'Фільми та серіали для рівнів A1, A2 і B1, поради щодо перегляду із субтитрами.'}},
 {'id':'b1', 'category_id': 'exams-certificates', 'author': 'person-daria', 'published': '2026-10-26','uk':{'path':'blog-pidhotovka-do-b1.html','title':'Як підготуватися до державного іспиту з польської мови B1: повний посібник','seo':'Підготовка до державного B1: план і поради | Expres Polish','description':'Як готуватися до державного B1 з польської: структура, оцінювання, робота з п’ятьма навичками та адаптивний план на 10 тижнів.','card':'П’ять навичок і план підготовки на 10 тижнів.'},
 'ru':{'path':'ru/blog-podgotovka-k-b1.html','title':'Как подготовиться к государственному экзамену по польскому языку B1: полное руководство','seo':'Подготовка к государственному B1: план и советы | Expres Polish','description':'Подготовка к государственному B1 по польскому: структура экзамена, оценивание, пять навыков и практический план занятий на 10 недель.','card':'Пять навыков и план подготовки на 10 недель.'}},
 {'id':'compare', 'category_id': 'exams-certificates', 'author': 'person-daria', 'published': '2026-10-26','uk':{'path':'blog-b1-chy-telc-2026.html','title':'Державний іспит B1 чи TELC у 2026 році: у чому різниця та який сертифікат обрати','seo':'Державний B1 чи TELC у 2026: порівняння | Expres Polish','description':'Порівняння державного B1 і польського TELC: формат, визнання для громадянства, резидентства та навчання, оплата й строки результатів.','card':'Формат іспитів і визнання сертифікатів у 2026 році.'},
 'ru':{'path':'ru/blog-b1-ili-telc-2026.html','title':'Государственный экзамен B1 или TELC в 2026 году: в чём разница и какой сертификат выбрать','seo':'Государственный B1 или TELC в 2026: сравнение | Expres Polish','description':'Государственный B1 и польский TELC: формат, признание для гражданства, резидентства и учёбы, стоимость и ожидание результатов.','card':'Формат экзаменов и признание сертификатов в 2026 году.'}}]
def order_blog_articles(articles):
 editorial = sorted((item for item in articles if item.get('editorial_order') is not None),
                    key=lambda item: item['editorial_order'])
 if not editorial:
  return list(articles)
 cutoff = max(item.get('published', '') for item in editorial)
 newer = [item for item in articles if item.get('editorial_order') is None and item.get('published', '') > cutoff]
 newer.sort(key=lambda item: item.get('published', ''), reverse=True)
 older = [item for item in articles if item.get('editorial_order') is None and item not in newer]
 return newer + editorial + older


ARTICLES = order_blog_articles(ARTICLES)
LOCALES={
 'uk':{'source':'ispyty.html','index':'blog.html','title':'Блог школи польської мови','description':'Корисні матеріали про вивчення польської мови, підготовку до іспитів B1 і TELC, сертифікацію та практичне використання польської мови.','home':'Головна','root':'/','crumb':'Навігаційний шлях','read':'Читати статтю','back':'Повернутися до блогу','skip':'Перейти до змісту'},
 'ru':{'source':'ru/ekzameny.html','index':'ru/blog.html','title':'Блог школы польского языка','description':'Полезные материалы об изучении польского языка, подготовке к экзаменам B1 и TELC, сертификации и практическом использовании польского языка.','home':'Главная','root':'/ru/','crumb':'Навигационный путь','read':'Читать статью','back':'Вернуться в блог','skip':'Перейти к содержанию'}}
for article in ARTICLES:
 category=CATEGORIES_BY_ID.get(article.get('category_id'))
 if category is None:
  raise ValueError(f'Article {article.get("id", "<unknown>")}: unknown or missing category_id {article.get("category_id")!r}')
 for language in ('uk', 'ru'):
  article[language]['path'] = clean_path(article[language]['path']).lstrip('/')
  if language not in category.get('names', {}):
   raise ValueError(f'Article {article.get("id", "<unknown>")}: category {category["id"]!r} has no {language} label')
  article[language]['category'] = category['names'][language]
for locale in LOCALES.values():
 locale['source'] = html_path(clean_path(locale['source']))
 locale['index'] = clean_path(locale['index']).lstrip('/')
def ld(data):return '<script type="application/ld+json">'+json.dumps({'@context':'https://schema.org',**data},ensure_ascii=False,indent=2)+'</script>'
BLOG_MOTIVATION={
 'uk': ('Ви вже почали вивчати польську мову!',
  'Читаючи наш блог, ви вже робите крок до впевненого спілкування польською. Вивчайте нові слова, знайомтеся з повсякденними фразами та розбирайте реальні життєві ситуації, з якими можете зіткнутися в Польщі.',
  'Бачите на картці статті позначку «<span class="blog-badge">Тест 🔥</span>»? Прочитайте матеріал і пройдіть інтерактивне тестування. Це чудова можливість перевірити себе, закріпити отримані знання та поступово підготуватися до завдань мовних іспитів.',
  'Не бійтеся помилятися. Повертайтеся до матеріалів через кілька днів, проходьте тести повторно та покращуйте свої результати. Регулярна практика допоможе вам краще засвоїти матеріал і впевненіше використовувати польську мову в повсякденному житті.',
  'А чи зможете ви пройти всі наші тести на 10 із 10?',
  'Киньте собі виклик! Обирайте статтю, вивчайте польську та перевіряйте свої знання.'),
 'ru': ('Вы уже начали изучать польский язык!',
  'Читая наш блог, вы уже делаете шаг к уверенному общению на польском языке. Изучайте новые слова, знакомьтесь с повседневными фразами и разбирайте реальные жизненные ситуации, с которыми можете столкнуться в Польше.',
  'Видите на карточке статьи отметку «<span class="blog-badge">Тест 🔥</span>»? Прочитайте материал и пройдите интерактивное тестирование. Это отличная возможность проверить себя, закрепить полученные знания и постепенно подготовиться к заданиям языковых экзаменов.',
  'Не бойтесь ошибаться. Возвращайтесь к материалам через несколько дней, проходите тесты повторно и улучшайте свои результаты. Регулярная практика поможет вам лучше усвоить материал и увереннее использовать польский язык в повседневной жизни.',
  'А сможете ли вы пройти все наши тесты на 10 из 10?',
  'Бросьте себе вызов! Выбирайте статью, изучайте польский язык и проверяйте свои знания.')}
def blog_motivation(lang):
 title,first,badge,practice,question,challenge=BLOG_MOTIVATION[lang]
 return f'<section class="blog-motivation" aria-labelledby="blog-motivation-title"><h2 id="blog-motivation-title">{title}</h2><p>{first}</p><p>{badge}</p><p>{practice}</p><p class="blog-motivation__challenge"><strong>{question}</strong></p><p>{challenge}</p><p lang="pl">Powodzenia! 🇵🇱</p></section>'
@lru_cache(maxsize=2)
def team_profiles(lang):
    source = (ROOT / LOCALES[lang]['root'].lstrip('/') / 'nasha-komanda/index.html').read_text()
    nodes = Parser(source).root
    schemas = (json.loads(node.text_raw()) for node in nodes.all('script')
               if node.attrs.get('type') == 'application/ld+json')
    team = next(schema for schema in schemas if schema['@type'] == 'AboutPage')
    anchors = {node.attrs.get('id') for node in nodes.all('article') if node.has('teacher-card')}
    profiles = {}
    for person in team['about']['employee']:
        anchor = person['@id'].split('#', 1)[1]
        if anchor in anchors:
            profile = {key: person[key] for key in ('@type', '@id', 'name', 'jobTitle', 'image', 'worksFor')}
            profiles[anchor] = {**profile, 'url': team['url'] + '#' + anchor}
    return profiles


def article_credit(lang, item):
    if item[lang].get('byline'):
        return {'author': PUBLISHER}
    return {'author': team_profiles(lang)[item['author']]}


def article_dates(lang, item):
    data = item[lang]
    published = data.get('published', item.get('published'))
    modified = data.get('modified', item.get('modified', published))
    return {key: value for key, value in (('datePublished', published), ('dateModified', modified)) if value}


def article_byline(lang, author, dates, byline=None):
    labels = ARTICLE_LABELS[lang]
    name = escape(byline or author['name'])
    photo = SCHOOL_BYLINE_IMAGE if byline else escape(author['image'].removeprefix(BASE), quote=True)
    url = escape(author['url'].removeprefix(BASE), quote=True)
    if byline:
        url = LOCALES[lang]['root']
    lines = [f'<p>{labels["author"]}: <a href="{url}" rel="author">{name}</a></p>']
    if job_title := author.get('jobTitle'):
        lines.append(f'<p>{escape(job_title)}</p>')
    for key, date in dates.items():
        if key == 'dateModified' and date == dates.get('datePublished'):
            continue
        display = '.'.join(reversed(date.split('-')))
        lines.append(f'<p>{labels[key]}: <time datetime="{date}">{display}</time></p>')
    school_class = ' blog-byline__school' if byline else ''
    return (f'<div class="blog-byline blog-byline__person{school_class}">'
            f'<img src="{photo}" alt="" width="56" height="56">'
            f'<div>{"".join(lines)}</div></div>')


@lru_cache(maxsize=None)
def article_has_interactive_quiz(article_id, lang):
    fragment = ROOT / 'content/blog' / f'{article_id}-{lang}.html'
    if not fragment.is_file():
        return False
    return any(node.attrs.get('data-quiz') for node in Parser(fragment.read_text()).root.all())


@lru_cache(maxsize=None)
def article_has_local_audio(article_id, lang):
    fragment = ROOT / 'content/blog' / f'{article_id}-{lang}.html'
    if not fragment.is_file():
        return False
    for source in Parser(fragment.read_text()).root.all('source'):
        path = source.attrs.get('src', '')
        if path.startswith('/audio/') and (ROOT / path.lstrip('/')).is_file():
            return True
    return False


def validate_editorial_card_order():
    expected = ('pharmacy-polish', 'car-service-polish', 'christmas-family', 'postal-services-polish')
    actual = tuple(item['id'] for item in ARTICLES[:4])
    if actual != expected:
        raise ValueError(f'Unexpected editorial blog card order: {actual!r}')
    for lang in LOCALES:
        if not article_has_local_audio('christmas-family', lang):
            raise ValueError(f'christmas-family-{lang}: localized audio source is missing or unavailable')


def category_for(article, lang):
    category_id = article.get('category_id')
    category = CATEGORIES_BY_ID.get(category_id)
    if category is None:
        raise ValueError(f'Article {article.get("id", "<unknown>")}: unknown or missing category_id {category_id!r}')
    if lang not in category.get('names', {}):
        raise ValueError(f'Article {article.get("id", "<unknown>")}: category {category_id!r} has no {lang} label')
    return category


def validate_categories():
    validate_editorial_card_order()
    ids = set()
    for article in ARTICLES:
        article_id = article.get('id', '<unknown>')
        if article_id in ids:
            raise ValueError(f'Duplicate article in central catalog: {article_id}')
        ids.add(article_id)
        for lang in LOCALES:
            category_for(article, lang)
            if lang not in article or not article[lang].get('path'):
                raise ValueError(f'Article {article_id}: missing {lang} route in central catalog')


def blog_filter_block(lang, counts, total, quiz_total):
    if lang == 'uk':
        heading, description = ('Оберіть тему для навчання',
                                'Знайдіть корисні матеріали за темою або оберіть статті з інтерактивними тестами, щоб перевірити свої знання польської мови.')
        all_label, quiz_label = 'Усі статті', 'З тестами'
        result = f'Показано {total} із {total} статей'
        reset = 'Скинути фільтри'
        empty = ('За вибраними фільтрами статей поки немає.',
                 'Спробуйте обрати іншу тему або вимкнути фільтр «З тестами».', 'Показати всі статті')
    else:
        heading, description = ('Выберите тему для обучения',
                                'Найдите полезные материалы по теме или выберите статьи с интерактивными тестами, чтобы проверить свои знания польского языка.')
        all_label, quiz_label = 'Все статьи', 'С тестами'
        result = f'Показано {total} из {total} статей'
        reset = 'Сбросить фильтры'
        empty = ('По выбранным фильтрам пока нет статей.',
                 'Попробуйте выбрать другую тему или отключить фильтр «С тестами».', 'Показать все статьи')
    chips = [f'<button type="button" class="blog-filter-chip is-active" data-blog-filter="all" aria-pressed="true"><span>{all_label}</span><span class="blog-filter-chip__count" data-filter-count>{total}</span></button>',
             f'<button type="button" class="blog-filter-chip" data-blog-filter="with-quiz" aria-pressed="false"><span aria-hidden="true">🔥</span><span>{quiz_label}</span><span class="blog-filter-chip__count" data-filter-count>{quiz_total}</span></button>']
    for category in CATEGORY_REGISTRY:
        category_id = category['id']
        if not counts.get(category_id):
            continue
        chips.append(f'<button type="button" class="blog-filter-chip" data-blog-filter="{category_id}" aria-pressed="false"><span aria-hidden="true">{escape(category["icon"])}</span><span>{escape(category["names"][lang])}</span><span class="blog-filter-chip__count" data-filter-count>{counts[category_id]}</span></button>')
    return (f'<section class="blog-filters" aria-labelledby="blog-filters-title"><h2 id="blog-filters-title">{heading}</h2><p>{description}</p>'
            '<div class="blog-filters__interactive" data-blog-filter-ui hidden><div class="blog-filter-chips">' + ''.join(chips) + '</div>'
            f'<div class="blog-filter-results"><p data-blog-results aria-live="polite">{result}</p><button type="button" class="blog-filter-reset" data-blog-reset hidden>{reset}</button></div>'
            f'<div class="blog-filter-empty" data-blog-empty hidden><p><strong>{empty[0]}</strong></p><p>{empty[1]}</p><button type="button" class="blog-filter-reset" data-blog-reset-all>{empty[2]}</button></div></div></section>')


def faq_schema(body, lang):
    faq = next(node for node in Parser(body).root.all('section') if node.has('blog-faq'))
    entries = [node for node in faq.children if node.tag in ('h3', 'p')]
    questions = [
        {'@type': 'Question', 'name': question.text(),
         'acceptedAnswer': {'@type': 'Answer', 'text': answer.text()}}
        for question, answer in zip(entries[::2], entries[1::2], strict=True)
    ]
    return {'@type': 'FAQPage', 'inLanguage': lang, 'mainEntity': questions}


def render(lang, item=None):
 cfg=LOCALES[lang]; source=(ROOT/cfg['source']).read_text()
 category=category_for(item,lang) if item else None
 data=({**item[lang],'category':category['names'][lang],'category_id':category['id']} if item else
       {'path':cfg['index'],'title':cfg['title'],'seo':cfg['title']+' | Expres Polish','description':cfg['description']})
 path=data['path']; title=data['title']; desc=data['description']; url=BASE+'/'+path
 pairs={l:BASE+'/'+(item[l]['path'] if item else LOCALES[l]['index']) for l in LOCALES}
 head=strip_integration(source).split('<head>',1)[1].split('</head>',1)[0]
 head=re.sub(r'(?m)^[ \t]+$', '', head)
 head=head.rstrip()
 head=re.sub(r'<script type="application/ld\+json">.*?</script>','',head,flags=re.S)
 head=re.sub(r'<title>.*?</title>',lambda _: '<title>'+escape(data['seo'])+'</title>',head,flags=re.S)
 head=re.sub(r'<meta\b[^>]*(?:name="(?:description|author|twitter:[^"]+)"|property="(?:og|article):[^"]+")[^>]*>','',head,flags=re.S)
 head=re.sub(r'<link\b[^>]*(?:rel="canonical"|hreflang=|href="/styles/exams.css")[^>]*>','',head,flags=re.S)
 head+='\n<meta name="description" content="'+escape(desc,quote=True)+'">\n<link rel="canonical" href="'+url+'">\n<link rel="stylesheet" href="/styles/blog.css">\n'
 for l,u in pairs.items():head+=f'<link rel="alternate" hreflang="{l}" href="{u}">\n'
 head+=f'<link rel="alternate" hreflang="x-default" href="{pairs["uk"]}">\n'
 if item:
  head+=f'<meta name="ep:category-id" content="{escape(category["id"],quote=True)}">\n'
 for k,v in {'type':'article' if item else 'website','locale':'uk_UA' if lang=='uk' else 'ru_RU','locale:alternate':'ru_RU' if lang=='uk' else 'uk_UA','site_name':'Expres Polish','title':data.get('og_title',data['seo']),'description':data.get('og_description',desc),'url':url}.items():head+=f'<meta property="og:{k}" content="{escape(v,quote=True)}">\n'
 crumbs=[(cfg['home'],BASE+cfg['root']),('Блог',BASE+'/'+cfg['index'])]
 if item:crumbs.append((title,url))
 head+=ld({'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':u} for i,(n,u) in enumerate(crumbs)]})
 schema={'@type':'BlogPosting' if item else 'Blog','@id':url+'#'+('article' if item else 'blog'),'url':url,'name':title,'description':desc,'inLanguage':lang}
 if item:
  dates=article_dates(lang,item)
  credits=article_credit(lang,item)
  author=credits['author']
  schema.update(headline=title,mainEntityOfPage=url,isPartOf={'@id':BASE+'/'+cfg['index']+'#blog'},articleSection=data['category'],publisher=PUBLISHER,**dates,**credits)
  if item.get('about'):
   schema['about'] = item['about']
  if item.get('series'):
   schema['isPartOf'] = [schema['isPartOf'], {'@type':'CreativeWorkSeries','name':item['series']}]
  if item.get('level'):
   schema['educationalLevel']=item['level']
  head+=f'<meta name="author" content="{escape(data.get("byline",author["name"]),quote=True)}">\n'
  head+=f'<meta property="article:author" content="{escape(author["url"],quote=True)}">\n'
  for key, prop in (('datePublished','published_time'),('dateModified','modified_time')):
   if key in dates:
    head+=f'<meta property="article:{prop}" content="{dates[key]}">\n'
 else:schema['blogPost']=[{'@type':'BlogPosting','headline':a[lang]['title'],'url':BASE+'/'+a[lang]['path']} for a in ARTICLES]
 if item and item['id'] in ('geography','false-friends'):
  schema.update(about=['Polish language','Geographical names' if item['id']=='geography' else 'False friends'],educationalLevel='A1–B1',image=BASE+'/img/og-image.jpg')
  head+=f'<meta property="og:image" content="{BASE}/img/og-image.jpg">\n'
  for k,v in {'card':'summary_large_image','title':data['seo'],'description':desc,'image':BASE+'/img/og-image.jpg'}.items():head+=f'<meta name="twitter:{k}" content="{escape(v,quote=True)}">\n'
 if item and item['id']=='christmas-family':
  audio = {
   'uk': ('christmas-family-traditions-uk.m4a', 'Послухайте аудіоматеріал про польське Різдво',
          'Дізнайтеся більше про значення польських різдвяних традицій, родинні цінності та культурний контекст польської мови. Ви можете слухати аудіоматеріал перед читанням статті або після нього.', 'PT22M43.683S'),
   'ru': ('christmas-family-traditions-ru.m4a', 'Послушайте аудиоматериал о польском Рождестве',
          'Узнайте больше о значении польских рождественских традиций, семейных ценностях и культурном контексте польского языка. Вы можете прослушать аудиоматериал до или после чтения статьи.', 'PT13M12.681S'),
  }[lang]
  schema['audio'] = {'@type': 'AudioObject', 'name': audio[1], 'description': audio[2],
                     'contentUrl': BASE + '/audio/' + audio[0], 'encodingFormat': 'audio/mp4',
                     'inLanguage': lang, 'duration': audio[3]}
 if item and item['id']=='christmas-new-year':
  schema['educationalLevel']='A1–B1'
 if item and item['id']=='telc-retelling':
  if lang=='uk':
   schema['audio']={'@type':'AudioObject','name':'Чому ми розуміємо польську мову, але не говоримо?','description':'Додатковий аудіоматеріал про труднощі переходу від розуміння іноземної мови до активного мовлення.','contentUrl':BASE+'/audio/chomu-my-rozumiyemo-movu-ale-movchymo.m4a','encodingFormat':'audio/mp4','inLanguage':'uk'}
 if item and item.get("created"):
  schema["dateCreated"]=item["created"]
 if item and (hub := data.get('testing_center')):
  hub_url = BASE + hub
  schema.update(about=data['about'], mentions=[
   {'@type':'Organization','name':'Raccoon SEO Studio','url':'https://raccoon-studio.com.ua/'},
   {'@id':hub_url+'#webpage','url':hub_url},
  ])
  head+=f'<meta property="og:image" content="{BASE}/img/og-image.jpg">\n'
 if item and item['id'] not in ('geography','false-friends','b1','compare'):
  for k,v in {'card':'summary','title':data['seo'],'description':desc}.items():head+=f'<meta name="twitter:{k}" content="{escape(v,quote=True)}">\n'
 if item and item.get("interactive"):
  widget=item.get('widget','introduction')
  head+=f'<link rel="stylesheet" href="/styles/learning-widgets.css">\n<script type="module" src="/scripts/{widget}.js"></script>\n'
 if not item:
  head+='<script type="module" src="/scripts/blog-filters.js"></script>\n'
 if item and item['id']=='telc-retelling':
  head+='<script type="module" src="/scripts/telc-checklist.js"></script>\n'
 head+=ld(schema)
 chrome=source.split('<body',1)[1].split('>',1)[1].split('<main>',1)[0]
 gtm_match=re.match(r'\s*(<!-- Google Tag Manager \(noscript\) -->.*?<!-- End Google Tag Manager \(noscript\) -->)\s*',chrome,re.S)
 if not gtm_match:
  raise ValueError(f'GTM noscript snippet missing from {cfg["source"]}')
 gtm_noscript=gtm_match.group(1)
 chrome=chrome[gtm_match.end():]
 def clear_main_nav_current(match):
  opening,content,closing=match.groups()
  main,marker,language=content.partition('<div class="language-switcher"')
  main=re.sub(r'\s+aria-current="page"','',main)
  return opening+main+(marker+language if marker else '')+closing
 chrome=re.sub(r'(<nav class="(?:header__nav|mobile-nav)"[^>]*>)(.*?)(</nav>)',clear_main_nav_current,chrome,flags=re.S)
 def switch(m):
  t=m[0]
  for l,u in pairs.items():t=re.sub(r'<a href="[^"]+" lang="'+l+r'"[^>]*>',f'<a href="{u.removeprefix(BASE)}" lang="{l}"'+(' aria-current="page"' if l==lang else '')+'>',t)
  return t
 chrome=re.sub(r'<div class="language-switcher".*?</div>',switch,chrome,flags=re.S)
 if not item:chrome=chrome.replace(f'<a href="/{cfg["index"]}">',f'<a href="/{cfg["index"]}" aria-current="page">')
 tail=source.split('</main>',1)[1]
 breadcrumb='<nav class="blog-breadcrumbs" aria-label="'+cfg['crumb']+'"><ol>'
 for i,(n,u) in enumerate(crumbs):breadcrumb+='<li>'+('<span aria-current="page">'+escape(n)+'</span>' if i==len(crumbs)-1 else '<a href="'+u.removeprefix(BASE)+'">'+n+'</a>')+'</li>'
 breadcrumb+='</ol></nav>'
 if item:
  fragment_path=ROOT/'content/blog'/f'{item["id"]}-{lang}.html'
  body=normalize_html_urls(fragment_path.read_text(), source=fragment_path.relative_to(ROOT).as_posix(),
                           base_url=url, routes=ROUTE_REGISTRY)
  if item['id'] == 'polish-verbs':
   dictionary = ''
   for group in VERBS['groups']:
    dictionary += f'<h3 id="verbs-group-{group["id"]}">{escape(group["title"][lang])}</h3>'
    for entry in group['entries']:
     dictionary += (f'<p><strong>{entry["id"]}. <span lang="pl">{escape(entry["verb"])}</span> — {escape(entry["translation"][lang])}</strong><br>'
                    f'<span lang="pl">Ja: {escape(entry["ja"])} · Ty: {escape(entry["ty"])}</span><br>'
                    f'<span lang="pl">{escape(entry["example"])}</span><br>{escape(entry["exampleTranslation"][lang])}</p>')
   body = body.replace('<!-- POLISH VERBS DICTIONARY -->', dictionary)
  if item['id'] == 'polish-numbers-dates-time':
   dictionary = ''
   for start, end in ((0, 20), (21, 40), (41, 60), (61, 80), (81, 100)):
    rows = NUMBERS['numbers'][start:end + 1]
    group_title = f'{start}–{end}'
    dictionary += f'<h3 id="numbers-group-{start}">{group_title}</h3><div class="blog-table-wrap"><table><thead><tr><th scope="col">Число</th><th scope="col">{("Польською" if lang == "uk" else "По-польски")}</th><th scope="col">{("Українською" if lang == "uk" else "По-русски")}</th></tr></thead><tbody>'
    for row in rows:
     translation = row[lang]
     labels = ('Число', 'Польською', 'Українською') if lang == 'uk' else ('Число', 'По-польски', 'По-русски')
     dictionary += (f'<tr><td data-label="{labels[0]}">{row["n"]}</td>'
                    f'<td data-label="{labels[1]}" lang="pl">{escape(row["pl"])}</td>'
                    f'<td data-label="{labels[2]}">{escape(translation)}</td></tr>')
    dictionary += '</tbody></table></div>'
   body = body.replace('<!-- NUMBERS DICTIONARY -->', dictionary)
  if item.get('interactive'):
   hub = '/testuvannia/' if lang == 'uk' else '/ru/testirovanie/'
   label = 'Більше безкоштовних тестів з польської мови' if lang == 'uk' else 'Больше бесплатных тестов по польскому языку'
   body = re.sub(r'(<div\b[^>]*data-quiz="[^"]+"[^>]*>.*?</div>)', lambda match: match[0] + f'<p><a href="{hub}">{label}</a></p>', body, flags=re.S)
  if item.get('faq'):
   head+=ld(faq_schema(body,lang))
  main=f'<div class="container"><div class="blog-reading">{breadcrumb}<article><header class="blog-intro"><p class="blog-category">{data["category"]}</p><h1>{escape(title)}</h1>{article_byline(lang,author,dates,data.get("byline"))}</header><div class="blog-prose">{body}</div></article><p class="blog-back"><a href="/{cfg["index"]}">{cfg["back"]}</a></p></div></div>'
 else:
  cards=''
  category_counts={category['id']:0 for category in CATEGORY_REGISTRY}
  quiz_total=0
  for article in ARTICLES:
   if lang not in article:
    continue
   category_id=article['category_id']
   category_counts[category_id]+=1
   if article_has_interactive_quiz(article['id'],lang):
    quiz_total+=1
  for a in ARTICLES:
   d=a[lang]; card_title=d.get('card_title',d['title'])
   has_quiz=article_has_interactive_quiz(a['id'],lang)
   card_category=category_for(a,lang)
   has_audio=article_has_local_audio(a['id'],lang)
   audio_badge='Аудіо 🎧' if lang=='uk' else 'Аудио 🎧'
   badge=("Тест 🔥" if has_quiz
          else audio_badge if has_audio
          else a.get("badges", {}).get(lang, a.get("badge", "Важливо" if lang=="uk" else "Важно")))
   badge_html=f'<span class="blog-badge">{badge}</span>' if badge else ''
   cards+=f'<article class="card blog-card" data-blog-card data-category="{escape(card_category["id"],quote=True)}" data-has-quiz="{str(has_quiz).lower()}"><div class="blog-card-top"><p class="blog-category">{escape(card_category["names"][lang])}</p>{badge_html}</div><h2><a href="/{d["path"]}">{escape(card_title)}</a></h2><p class="blog-card-description">{d["card"]}</p><a class="blog-read" href="/{d["path"]}" aria-label="{escape(cfg["read"]+": "+card_title,quote=True)}">{cfg["read"]}</a></article>\n'
  filters=blog_filter_block(lang,category_counts,len([a for a in ARTICLES if lang in a]),quiz_total)
  main=f'<div class="container">{breadcrumb}<header class="blog-intro"><h1>{title}</h1><p>{desc}</p></header>{blog_motivation(lang)}{filters}<div class="cards blog-grid">{cards}</div></div>'
 page = integrate('<!doctype html>\n<html lang="'+lang+'">\n<head>'+head+'</head>\n<body id="top" class="has-social-menu blog-page">\n'+gtm_noscript+'\n<a class="blog-skip" href="#blog-main">'+cfg['skip']+'</a>'+chrome+'<main id="blog-main" class="blog-main">'+main+'</main>'+tail, html_path('/'+path))
 return normalize_html_urls(page, source=html_path('/'+path), base_url=url, routes=ROUTE_REGISTRY)

def outputs():
 global ROUTE_REGISTRY
 out={}
 validate_categories()
 sitemap_source=(ROOT/'sitemap.xml').read_text()
 article_urls=[BASE+'/'+item[lang]['path'] for item in ARTICLES for lang in LOCALES]
 article_urls.extend(BASE+'/'+locale['index'] for locale in LOCALES.values())
 ROUTE_REGISTRY=build_route_registry(sitemap_source, article_urls)
 for lang,cfg in LOCALES.items():
  out[html_path('/'+cfg['index'])]=render(lang)
  for a in ARTICLES:out[html_path('/'+a[lang]['path'])]=render(lang,a)
 sitemap=(ROOT/'sitemap.xml').read_text()
 sitemap=re.sub(r'\s*<!-- BLOG START -->.*?<!-- BLOG END -->','',sitemap,flags=re.S)
 block='\n  <!-- BLOG START -->\n'
 for a in [None]+ARTICLES:
  pairs={l:BASE+'/'+(a[l]['path'] if a else LOCALES[l]['index']) for l in LOCALES}
  for u in pairs.values():
   block+='  <url>\n    <loc>'+u+'</loc>\n'
   if a and a.get('modified'):
    block+=f'    <lastmod>{a["modified"]}</lastmod>\n'
   for l,v in {**pairs,'x-default':pairs['uk']}.items():block+=f'    <xhtml:link rel="alternate" hreflang="{l}" href="{v}" />\n'
   block+='  </url>\n'
 block+='  <!-- BLOG END -->\n'
 out['sitemap.xml']=normalize_sitemap_urls(sitemap.replace('</urlset>',block+'</urlset>'),
                                            routes=ROUTE_REGISTRY, source='sitemap.xml')
 # Stable output on repeated builds.
 out['sitemap.xml']=re.sub(r'\n+  <!-- BLOG START -->','\n  <!-- BLOG START -->',out['sitemap.xml'])
 out['_redirects']=redirects(out['sitemap.xml'])
 return out
if __name__=='__main__':
 stale=[]
 for name,html in outputs().items():
  p=ROOT/name
  if '--check' in sys.argv:
   if not p.exists() or p.read_text()!=html:stale.append(name)
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html)
 if stale:raise SystemExit('Stale: '+', '.join(stale))
 print('Blog: '+('fresh' if '--check' in sys.argv else 'generated')+f' ({len(LOCALES)*(1+len(ARTICLES))} pages + sitemap)')
