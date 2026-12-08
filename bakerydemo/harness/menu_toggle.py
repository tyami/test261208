r"""f1′ ☰ 단추를 누르면 메뉴가 열린다(좁은 화면) — 브라우저로 확인한다.

서버가 떠 있어야 한다(원본 8040 · 목표 판 8041). Playwright는 개발용이다:
    .venv-tools\Scripts\python.exe -m pip install playwright      (사람이 승인한 뒤)
    .venv-tools\Scripts\python.exe harness\menu_toggle.py http://127.0.0.1:8040/

설치된 Chrome(channel="chrome")을 쓰므로 브라우저를 따로 받지 않는다.
2022년 판은 jQuery + bootstrap.js, 목표 판은 새 코드로 접는다 — 겉으로 보이는 동작만 같으면 된다.
"""
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8040/'
steps = []


def check(name, ok):
    steps.append((name, ok))
    print(('[통과] ' if ok else '[실패] ') + name)


with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 375, 'height': 700})
    page.goto(url)
    nav, button = page.locator('#main-navigation'), page.locator('.navbar-toggle')
    check('좁은 화면에서 ☰ 단추가 보인다', button.is_visible())
    check('처음에는 메뉴가 닫혀 있다', not nav.is_visible())
    button.click()
    page.wait_for_timeout(600)  # 접기 애니메이션
    check('☰를 누르면 메뉴가 열린다', nav.is_visible())
    check('열린 메뉴에 항목 6개(Breads · Locations · Blog · Gallery · Contact Us · About)',
          nav.locator('a').count() >= 6 and all(
              nav.get_by_text(t, exact=True).first.is_visible()
              for t in ['Breads', 'Locations', 'Blog', 'Gallery', 'Contact Us', 'About']))
    button.click()
    page.wait_for_timeout(600)
    check('한 번 더 누르면 닫힌다', not nav.is_visible())
    page.set_viewport_size({'width': 1280, 'height': 800})
    page.wait_for_timeout(300)
    check('넓은 화면에서는 ☰ 없이 메뉴가 바로 보인다', nav.is_visible() and not button.is_visible())
    browser.close()

failed = [n for n, ok in steps if not ok]
print('[메뉴 접기] %d개 중 %d개 통과' % (len(steps), len(steps) - len(failed)))
sys.exit(1 if failed else 0)
