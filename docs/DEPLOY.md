# Deploying the course demo on PythonAnywhere (DEC-368)

The demo runs at **https://uolstudentaffairs.pythonanywhere.com** on a free PythonAnywhere account
(username `uolstudentaffairs`), with its own MySQL database. It is a **demo server**: `DEBUG` is off,
and `UOL_DEMO_MODE=True` lets the two `DEMO_STAFF_EMAILS` Gmail addresses sign in as staff until real
`@se.uol.edu.pk` staff accounts exist. Your laptop's database is not touched.

Never paste secrets (passwords, the secret key, the Google client secret) into chat or commit them.
They go only into the `.env` file on PythonAnywhere.

## 1. Database (Databases tab)

1. Set a MySQL password (type it yourself; note it).
2. Create a database named `uolsa`. Its full name is `uolstudentaffairs$uolsa`.
3. Note the host shown there: `uolstudentaffairs.mysql.pythonanywhere-services.com`.

## 2. Code and virtual environment (a Bash console)

```bash
git clone https://github.com/azeemworks925-eng/uol-student-affairs.git
cd uol-student-affairs
mkvirtualenv --python=/usr/bin/python3.13 uolsa      # or python3.12 if 3.13 is not offered
pip install -r requirements.txt
```

## 3. The `.env` file (in `~/uol-student-affairs/`)

```bash
nano ~/uol-student-affairs/.env
```

```
DJANGO_SECRET_KEY=<a long random string>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=uolstudentaffairs.pythonanywhere.com
DJANGO_BEHIND_HTTPS_PROXY=True
DJANGO_CSRF_TRUSTED_ORIGINS=https://uolstudentaffairs.pythonanywhere.com

DB_NAME=uolstudentaffairs$uolsa
DB_USER=uolstudentaffairs
DB_PASSWORD=<the MySQL password from step 1>
DB_HOST=uolstudentaffairs.mysql.pythonanywhere-services.com
DB_PORT=3306

GOOGLE_OAUTH_CLIENT_ID=<same as on the laptop>
GOOGLE_OAUTH_CLIENT_SECRET=<same as on the laptop>
UOL_GOOGLE_REQUIRE_HOSTED_DOMAIN=True
UOL_GOOGLE_ALLOWED_HOSTED_DOMAINS=student.uol.edu.pk,uol.edu.pk

DEMO_STAFF_EMAILS=<the same two Gmail addresses as on the laptop>
UOL_DEMO_MODE=True
```

Make the secret key with:
`python -c "import secrets; print(secrets.token_urlsafe(50))"`

## 4. Database tables, static files, demo data

```bash
cd ~/uol-student-affairs
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo
```

## 5. Web app (Web tab)

1. Add a new web app → **Manual configuration** → the same Python version as the virtualenv.
2. **Source code:** `/home/uolstudentaffairs/uol-student-affairs`
3. **Virtualenv:** `/home/uolstudentaffairs/.virtualenvs/uolsa`
4. **Static files:** URL `/static/` → directory `/home/uolstudentaffairs/uol-student-affairs/staticfiles`
5. **Force HTTPS:** on.
6. **WSGI configuration file:** replace its contents with:

```python
import os, sys
path = "/home/uolstudentaffairs/uol-student-affairs"
if path not in sys.path:
    sys.path.insert(0, path)
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

7. **Reload.**

## 6. Google sign-in (Google Cloud Console → APIs & Services → Credentials → the OAuth client)

- **Authorized JavaScript origins:** add `https://uolstudentaffairs.pythonanywhere.com`
- **Authorized redirect URIs:** add `https://uolstudentaffairs.pythonanywhere.com/accounts/google/login/callback/`
- **OAuth consent screen:** if it is in *Testing*, only listed test users can sign in. To let any
  student in, **Publish app** (the app asks only for basic profile and email, so no review is needed).

## 7. Updating later

```bash
cd ~/uol-student-affairs && git pull
workon uolsa
python manage.py migrate && python manage.py collectstatic --noinput
```
Then **Reload** on the Web tab.

## Limits of the free plan

Limited CPU time and storage, and outbound internet only to an allowlist (Google is on it). Free web
apps must be renewed from the Web tab about once every three months. Fine for the course demo; a
departmental pilot needs a paid plan or a university server.
