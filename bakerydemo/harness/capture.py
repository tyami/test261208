"""기대값 뽑기 — 2022년 판(원본 가상환경)에서 한 번만 돌려 `expected/legacy.json`을 만든다.

    .\.venv\Scripts\python.exe harness\capture.py

기준점 커밋 뒤에는 다시 돌리지 않는다(기대값은 고치지 않는다).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bakerydemo.settings.dev')

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402
from django.test.runner import DiscoverRunner  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402

from bakerydemo.tests import snapshot  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), '..', 'bakerydemo', 'tests', 'expected', 'legacy.json')

setup_test_environment()
runner = DiscoverRunner(verbosity=0, interactive=False)
old = runner.setup_databases()
try:
    snapshot.load_fixture()
    result = snapshot.collect(Client())
finally:
    runner.teardown_databases(old)

import platform  # noqa: E402
import wagtail  # noqa: E402
result['_source'] = {'django': django.get_version(), 'wagtail': wagtail.__version__,
                     'python': platform.python_version(),
                     'captured': time.strftime('%Y-%m-%d')}
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(snapshot.dump(result) + '\n')
print('wrote', os.path.normpath(OUT))
