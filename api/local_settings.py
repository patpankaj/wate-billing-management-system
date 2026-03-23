import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DEBUG = True
ALLOWED_HOSTS = ['*', 'localhost', '103.181.200.14']

DATABASES = echo { echo     'default': { echo         'ENGINE': 'django.db.backends.sqlite3', echo         'NAME': BASE_DIR / 'db.sqlite3', echo     } echo }
