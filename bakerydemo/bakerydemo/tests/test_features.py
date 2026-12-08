"""기능 중심 테스트 — 2022년 판이 낸 결과(expected/legacy.json)가 올린 뒤에도 그대로인지 본다.

기준점 커밋 뒤에는 이 파일과 expected/ 를 고치지 않는다.
테스트 이름은 CLAUDE.md의 「지킬 기능」 번호(f1~f8)로 시작한다.
"""
import json
import os

from django.test import TestCase

from . import snapshot

with open(os.path.join(os.path.dirname(__file__), 'expected', 'legacy.json'), encoding='utf-8') as f:
    EXPECTED = json.load(f)


class FeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        snapshot.load_fixture()

    # 기대값이 비어 있으면 아무것도 지키지 못한다 — 먼저 그것을 막는다.
    def test_f0_expected_is_not_empty(self):
        self.assertEqual(len(EXPECTED['menu']['items']), 6)
        self.assertEqual(len(EXPECTED['blog']['order']), 6)
        self.assertTrue(all(t['posts'] for t in EXPECTED['blog']['tags'].values()))
        self.assertEqual(len(EXPECTED['breads']), 11)
        self.assertEqual(len(EXPECTED['locations']), 6)
        self.assertEqual(EXPECTED['data']['page_count'], 31)
        self.assertEqual(EXPECTED['data']['image_count'], 37)

    # 메뉴: 홈과 위 메뉴로 모든 화면에 간다 (☰ 단추가 열리는 동작은 harness/menu_toggle.py)
    def test_f1_menu_reaches_every_screen(self):
        self.assertEqual(snapshot.menu(self.client), EXPECTED['menu'])

    # 블로그: 글 목록의 순서가 그대로이고, 태그를 누르면 그 태그의 글만 남는다
    def test_f2_blog_order_and_tag_filter(self):
        self.assertEqual(snapshot.blog(self.client), EXPECTED['blog'])

    # 빵: 빵마다 원산지와 종류가 보인다
    def test_f3_bread_origin_and_type(self):
        self.assertEqual(snapshot.breads(self.client), EXPECTED['breads'])

    # 매장: 영업시간과 영업 상태 문구가 보인다 (열린 시각과 닫힌 시각 양쪽)
    def test_f4_location_hours_and_open_status(self):
        got = snapshot.locations(self.client)
        self.assertEqual(got, EXPECTED['locations'])
        self.assertEqual({v['open_at'] for v in got.values()}, {'open'})
        self.assertEqual({v['closed_at'] for v in got.values()}, {'closed'})

    # 검색: 검색하면 맞는 글 · 빵 · 매장이 나온다 (결과 없음 포함)
    def test_f5_search_finds_posts_breads_locations(self):
        self.assertEqual(snapshot.search(self.client), EXPECTED['search'])

    # 문의: 문의를 보내면 감사 화면이 뜬다 (저장된 문의 1건)
    def test_f6_contact_form_shows_thanks(self):
        got = snapshot.contact(self.client)
        self.assertEqual(got, EXPECTED['contact'])
        self.assertEqual(got['submissions_added'], 1)

    # 외부 연동 API: /api/v2/pages/ 응답의 항목 이름과 값이 그대로다
    def test_f7_api_pages_names_and_values(self):
        got = snapshot.api(self.client)
        self.assertEqual(got['list'], EXPECTED['api']['list'])
        self.assertEqual(got['detail'], EXPECTED['api']['detail'])

    # 데이터: DB의 페이지와 이미지가 그대로다
    def test_f8_data_pages_and_images(self):
        self.assertEqual(snapshot.data(), EXPECTED['data'])
