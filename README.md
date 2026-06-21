# MehmetOS — Secure Personal AI Computer Agent

MehmetOS, Windows bilgisayarı doğal dil ve yapılandırılmış araçlarla yönetmek
için güvenlik odaklı kişisel bir işletim katmanıdır. LLM yalnızca plan önerir;
dosya, process ve terminal işlemlerine doğrudan erişemez. Policy, approval ve
audit katmanları her yürütme yolunun önündedir.

Bu depo çalışan Faz 1–3 MVP temelini içerir: tek kullanıcı setup/login, JWT,
sistem durumu, process listesi, izinli köklerde dosya arama/okuma, proje analizi,
tek kullanımlık approval, allowlist terminal şablonları, audit log, mock chat
planner, memory API, WebSocket durumu ve React yönetim paneli.

Chat MVP komutları arasında “Valorant'ı çalıştır”, “Görev Yöneticisi'ni kapat”,
“müziği durdur/oynat” ve “sesi kapat” bulunur. Uygulama başlatma ve process
sonlandırma gerçek hedef bilgilerini gösteren approval ister; medya kontrolleri
düşük riskli, audit'li işlemlerdir.

Browser komutları “YouTube'u aç”, “Google'da ... ara” ve “ChatGPT'ye ... sor”
ifadelerini destekler. MehmetOS mevcut kişisel Chrome profilini okumaz; ayrı ve
görünür bir `%LOCALAPPDATA%\MehmetOS\BrowserProfile` kullanır. Arama ve ChatGPT
mesajı dış siteye metin ilettiğinden exact destination/metin approval'ı ister.

## Hızlı kurulum

Gereksinimler: Windows 10/11, Python 3.11/3.12, Node.js 20+ ve npm.

```powershell
cd mehmets-os
.\scripts\setup.ps1
```

Script, `.venv` kurar, bağımlılıkları yükler ve Git tarafından yok sayılan
`backend/.env` içine kriptografik olarak rastgele bir JWT secret yazar. Sonra iki
PowerShell penceresinde:

```powershell
.\scripts\dev_backend.ps1
```

```powershell
.\scripts\dev_frontend.ps1
```

Panel: `http://127.0.0.1:5173`. İlk açılışta en az 12 karakterli yönetici
parolası oluşturulur.

### İstenen manuel komutlar

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
# .env içindeki JWT_SECRET değerini güçlü, rastgele bir değerle değiştirin.
uvicorn app.main:app --reload
```

Windows'ta `python` alias'ı yoksa ilk satırda `py -3.12 -m venv .venv` kullanın.

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
pytest
```

## Güvenlik modeli

- `READ_ONLY`: Auth gerekir, doğrudan çalışır ve audit edilir.
- `LOW_RISK`: Güvenli içerik/metadata analizi; audit zorunludur.
- `APPROVAL_REQUIRED`: Tam parametre hash'i, süre ve tek kullanım doğrulanır.
- `FORBIDDEN`: Kullanıcı istese ve onaylasa bile yürütülmez.

Terminal serbest metin kabul etmez. Yalnızca `terminal.run_template` ile kayıtlı
şablonlardan argüman listesi üretilir; `subprocess.run(..., shell=False)` kullanılır.
Dosya erişimi normalize edilmiş `ALLOWED_ROOTS` ile sınırlıdır; traversal,
symlink kaçışı, `.env`, credential dizinleri, binary ve büyük dosyalar engellenir.

Approval isteyen işlemler: terminal şablonları, process sonlandırma, dosya
taşıma/yeniden adlandırma, recycle bin'e gönderme ve ekran görüntüsü. Ekran
görüntüsü ayrıca varsayılan olarak feature flag ile kapalıdır.

Özellikle yapılmayanlar: credential/cookie/token okuma, keylogger, clipboard veya
kamera/mikrofon izleme, persistence, Defender/firewall bypass, public port açma,
encoded/obfuscated komut, kalıcı dosya silme ve sınırsız shell.

## Uzak erişim

Backend ve frontend yalnızca `127.0.0.1` üzerinde başlar. Uygulama tunnel açmaz.
Tailscale Serve veya Cloudflare Tunnel + Access ile ilgili güvenlik kontrol listesi
[REMOTE_ACCESS.md](docs/REMOTE_ACCESS.md) içindedir. MVP, internet üzerinde çıplak
port veya production-grade çok kullanıcılı servis olarak kullanılmamalıdır.

## Proje yapısı ve belgeler

- `backend/`: FastAPI, SQLAlchemy, policy, tools, tests
- `frontend/`: React + TypeScript + Vite paneli
- `docs/`: mimari, güvenlik, tehdit modeli, uzak erişim, kullanım ve roadmap
- `scripts/`: güvenli localhost kurulum ve geliştirme başlatıcıları

Başlangıç noktaları: [ARCHITECTURE.md](docs/ARCHITECTURE.md),
[SECURITY.md](docs/SECURITY.md), [THREAT_MODEL.md](docs/THREAT_MODEL.md) ve
[USER_MANUAL.md](docs/USER_MANUAL.md).

## Bilinen MVP sınırları

Audit kayıtları maskeli ve kapsamlıdır fakat kriptografik olarak imzalı/değişmez
değildir. Refresh token, 2FA, trusted-proxy doğrulaması, paketlenmiş production UI,
approval için çok kullanıcılı rol ayrımı ve otomatik screenshot silme henüz yoktur.
Remote mode bu kontroller tamamlanmadan production kabul edilmemelidir.
