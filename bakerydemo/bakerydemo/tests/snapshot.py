"""화면 · API · DB에서 「유저가 보는 결과」만 뽑는다.

구현(쿼리 · 함수 이름)은 보지 않는다. 같은 함수가 2022년 판(Wagtail 2.16)과
목표 판(Wagtail 8.1) 양쪽에서 돌아야 하므로 Django 테스트 클라이언트와 표준
라이브러리만 쓴다. 기대값(`expected/legacy.json`)은 2022년 판이 실제로 낸 값이다.
"""
import json
import re
from datetime import datetime
from html import unescape
from unittest import mock

from django.core.management import call_command

# 영업 상태 문구는 현재 시각에 따라 갈리므로 시각을 고정해 둘 다 본다(월요일).
OPEN_AT = datetime(2024, 1, 1, 12, 0)    # 월요일 낮
CLOSED_AT = datetime(2024, 1, 1, 3, 0)   # 월요일 새벽
SEARCH_TERMS = ['bread', 'bagel', 'yeast', 'Iceland', 'Reykjavik', 'zzzz-nothing']


def load_fixture():
    # load_initial_data와 같게: Wagtail이 설치할 때 만든 기본 사이트 · 첫 페이지는 지운다.
    try:
        from wagtail.models import Page, Site  # Wagtail 3 이상
    except ImportError:
        from wagtail.core.models import Page, Site  # Wagtail 2
    Site.objects.filter(hostname='localhost').delete()
    Page.objects.filter(title='Welcome to your new Wagtail site!').delete()
    call_command('loaddata', 'bakerydemo/base/fixtures/bakerydemo.json', verbosity=0)
    call_command('update_index', verbosity=0)


def text(fragment):
    fragment = re.sub(r'<script.*?</script>|<style.*?</style>', '', fragment, flags=re.S)
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', fragment))).strip()


def get(client, url, **kw):
    follow = kw.pop('follow', False)
    response = client.get(url, follow=follow, **kw)
    assert response.status_code == 200, (url, response.status_code)
    return response.content.decode('utf-8')


def menu(client):
    """홈과 위 메뉴: 메뉴 항목과 그 주소, 각 주소가 열리는지, ☰ 단추가 있는지."""
    html = get(client, '/')
    nav = re.search(r'<nav[^>]*id="main-navigation".*?</nav>', html, re.S).group(0)
    items = [[text(label), href] for href, label in
             re.findall(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', nav, re.S)]
    statuses = {href: client.get(href).status_code for _, href in items}
    statuses['/'] = client.get('/').status_code
    return {
        'items': items,
        'statuses': statuses,
        'has_toggle_button': bool(re.search(r'<button[^>]*navbar-toggle', html)),
    }


def _titles(html):
    return [text(t) for t in re.findall(r'<h2 class="blog-list-title">(.*?)</h2>', html, re.S)]


def blog(client):
    html = get(client, '/blog/')
    tags = re.findall(r'<a href="(/blog/tags/[^"]+)">(.*?)</a>', html, re.S)
    return {
        'order': _titles(html),
        'tags': {href: {'label': text(label), 'posts': _titles(get(client, href, follow=True))}
                 for href, label in tags},
    }


def breads(client):
    index = get(client, '/breads/')
    result = {}
    for href in sorted(set(re.findall(r'href="(/breads/[^"/]+/)"', index))):
        html = get(client, href)
        meta = {}
        for key in ('Origin', 'Type'):
            m = re.search(r'<h4>%s</h4>\s*<p>(.*?)</p>' % key, html, re.S)
            meta[key] = text(m.group(1)) if m else None
        result[href] = {'title': text(re.search(r'<h1>(.*?)</h1>', html, re.S).group(1)), **meta}
    return result


def locations(client):
    index = get(client, '/locations/')
    result = {}
    for href in sorted(set(re.findall(r'href="(/locations/[^"/]+/)"', index))):
        entry = {}
        for label, moment in (('open_at', OPEN_AT), ('closed_at', CLOSED_AT)):
            with mock.patch('bakerydemo.locations.models.datetime') as fake:
                fake.now.return_value = moment
                html = get(client, href)
            entry[label] = 'open' if 'This location is currently open' in html else (
                'closed' if 'Sorry, this location is currently closed' in html else 'MISSING')
        entry['hours'] = [text(t) for t in re.findall(
            r'<time itemprop="openingHours".*?</time>', html, re.S)]
        result[href] = entry
    return result


def search(client):
    result = {}
    for term in SEARCH_TERMS:
        html = get(client, '/search/', data={'q': term})
        hits = [text(t) for t in re.findall(r'<h4>(.*?)</h4>', html, re.S)]
        result[term] = hits or [text(re.search(r'No results found|You didn.t search', html).group(0))]
    return result


def _fill(form_html):
    """폼의 칸마다 알맞은 값을 채운다(칸 이름은 화면에서 읽는다)."""
    post = {}
    for tag, attrs in re.findall(r'<(input|textarea|select)([^>]*)>', form_html):
        name = re.search(r'name="([^"]+)"', attrs)
        if not name or name.group(1) == 'csrfmiddlewaretoken':
            continue
        name = name.group(1)
        kind = (re.search(r'type="([^"]+)"', attrs) or [None, 'text'])[1]
        if kind == 'submit':
            continue
        post[name] = {'email': 'baker@example.com'}.get(kind, 'hello')
    for name, body in re.findall(r'<select[^>]*name="([^"]+)"[^>]*>(.*?)</select>', form_html, re.S):
        post[name] = re.search(r'<option[^>]*value="([^"]*)"', body).group(1)
    for name, value in re.findall(r'<input[^>]*type="radio"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', form_html):
        post[name] = value
    return post


def contact(client):
    """문의 화면: 입력 칸 이름과, 보낸 뒤 뜨는 감사 화면의 글(보낸 문의가 저장된 수 포함)."""
    from wagtail.contrib.forms.models import FormSubmission
    html = get(client, '/contact-us/')
    form = re.search(r'<form[^>]*method="POST".*?</form>', html, re.S | re.I).group(0)
    fields = [n for n in re.findall(r'<(?:input|textarea|select)[^>]*name="([^"]+)"', form)
              if n != 'csrfmiddlewaretoken']
    before = FormSubmission.objects.count()
    response = client.post('/contact-us/', _fill(form), follow=True)
    thanks = re.search(r'<div class="container form-page-thanks">(.*?)</div>\s*</div>\s*</div>',
                       response.content.decode('utf-8'), re.S)
    return {'fields': fields, 'status': response.status_code,
            'thanks': text(thanks.group(1)) if thanks else None,
            'submissions_added': FormSubmission.objects.count() - before}


def api(client):
    # 한 번에 20개까지만 준다(API 기본 상한) — 끝까지 이어 받는다.
    pages = {'items': []}
    while True:
        part = client.get('/api/v2/pages/?limit=20&offset=%d' % len(pages['items'])).json()
        pages['total_count'] = part['meta']['total_count']
        pages['items'] += part['items']
        if not part['items'] or len(pages['items']) >= pages['total_count']:
            break
    detail = {}
    for item in pages['items']:
        if item['meta']['type'] in ('blog.BlogPage', 'breads.BreadPage', 'locations.LocationPage'):
            key = item['meta']['type']
            detail.setdefault(key, client.get('/api/v2/pages/%d/' % item['id']).json())
    return {'list': pages, 'detail': detail}


def data():
    """DB의 페이지와 이미지. 마이그레이션이 더한 칸은 보지 않고 사용자가 만든 내용만 본다."""
    try:
        from wagtail.models import Page  # Wagtail 3 이상
    except ImportError:
        from wagtail.core.models import Page  # Wagtail 2
    from wagtail.images.models import Image
    pages = [[p.id, p.title, p.slug, p.url_path, p.live, p.content_type.model]
             for p in Page.objects.order_by('path').select_related('content_type')]
    images = [[i.id, i.title, i.file.name, i.width, i.height]
              for i in Image.objects.order_by('id')]
    return {'page_count': len(pages), 'image_count': len(images),
            'pages': pages, 'images': images}


def collect(client):
    return {
        'menu': menu(client), 'blog': blog(client), 'breads': breads(client),
        'locations': locations(client), 'search': search(client),
        'contact': contact(client), 'api': api(client), 'data': data(),
    }


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True)
