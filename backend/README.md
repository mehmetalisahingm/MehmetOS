# MehmetOS Backend

FastAPI tabanlı yerel API; auth, merkezi policy, approval, tool registry ve audit
katmanlarını içerir. Python 3.11 veya 3.12 önerilir.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# .env içindeki JWT_SECRET ve gerekiyorsa ALLOWED_ROOTS değerlerini değiştirin.
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Test ve statik kontrol:

```powershell
pytest
ruff check app tests
```

API dokümanı backend çalışırken `http://127.0.0.1:8000/docs` adresindedir.
`JWT_SECRET=change-me` production ve remote mode için reddedilir.

