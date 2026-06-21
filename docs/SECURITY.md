# Güvenlik modeli

MehmetOS fail-closed çalışır. Kimliği doğrulanmamış istekler tool katmanına
ulaşamaz; tanımsız tool/parametre/komut/path reddedilir. LLM güvenlik otoritesi
değil, güvenilmeyen bir plan üreticisidir.

| Seviye | Davranış | Örnek |
|---|---|---|
| READ_ONLY | Auth + audit | sistem durumu, süreç/dosya listesi |
| LOW_RISK | Auth + audit + içerik limiti | text okuma, proje metadata |
| APPROVAL_REQUIRED | Süreli, hash'li, tek kullanımlık insan onayı | terminal, kill, move, screenshot |
| FORBIDDEN | Onayla dahi çalışmaz | credential erişimi, persistence, bypass |

## Approval sistemi

Tool adı ve doğrulanmış parametreler canonical JSON'a çevrilir ve SHA-256 hash'i
saklanır. Onay sürelidir. Execution öncesi hash tekrar hesaplanır ve kayıt SQL
koşullu update ile atomik claim edilir. Başarılı, başarısız veya reddedilmiş kayıt
yeniden kullanılamaz. UI gerçek parametreleri, terminalde gerçek `argv/cwd`
önizlemesini, riski, süreyi ve geri alınabilirlik bilgisini gösterir.

## Path policy

`Path.resolve()` ile normalizasyon yapılır; gerçek hedef bir allowed root'un
altında olmalıdır. `C:\Windows`, Program Files, AppData, `.ssh`, `.aws`, `.azure`,
`.gnupg` ve browser profil göstergeleri engellenir. Symlink'in resolve edilmiş
hedefi de aynı kontrole girer. Secret dosyalarının yalnızca varlığı raporlanabilir;
içerikleri okunmaz. UTF-8 allowlist, binary kontrolü ve byte limiti uygulanır.

Dosya sistemi TOCTOU riski tamamen yok edilemez. Yüksek güvenli kurulumlarda
allowed root izinleri başka yerel hesapların symlink/reparse point değiştirmesini
engelleyecek NTFS ACL'leriyle sınırlandırılmalıdır.

## Command policy

`terminal.run_template` serbest komut almaz. Template tam `argv` üretir; yürütme
`shell=False`, sabit timeout, doğrulanmış cwd, sınırlı stdout/stderr ve secret
masking ile yapılır. Encoded PowerShell, pipe-to-shell, registry/system yönetimi,
persistence, disk ve credential işlemleri template olarak sunulmaz.

## Secret masking ve audit

Key adları (`token`, `password`, `authorization`, `private_key`), inline atamalar,
Bearer değerleri, private-key blokları ve yaygın token biçimleri maskelenir.
Audit; kullanıcı, IP, action, risk, status, maskeli params/sonuç, approval ve süreyi
kaydeder. MVP audit tablosu imzalı WORM log değildir; DB yazabilen yerel yönetici
kayıtları değiştirebilir. İleride hash-chain ve harici log sink eklenecektir.

## Auth ve network

Parolalar Argon2 ile hash'lenir. JWT kısa ömürlüdür; frontend token'ı yalnızca
`sessionStorage` içinde tutar. Login ve API için sliding-window limit vardır.
CORS yalnızca yapılandırılmış localhost origin'lerini kabul eder. Default host
`127.0.0.1`; remote mode false, screenshot false ve strict mode true'dur.

WebSocket MVP'de token'ı query parametresinde alır. Localhost dışında reverse proxy
access loglarında query string mutlaka redakte edilmeli; production sürümünde
short-lived WS ticket veya güvenli cookie/protocol tabanlı auth'a geçilmelidir.

## Browser otomasyonu

Browser erişimi Google, YouTube ve ChatGPT domain allowlist'iyle sınırlıdır.
MehmetOS ayrı, görünür Chrome profili kullanır; mevcut Chrome cookie, password,
local storage veya profil dosyalarını okumaz. İndirmeler kapalıdır. Site açmak
düşük risklidir; arama sorgusu veya ChatGPT promptu göndermek exact metin ve
destination içeren approval gerektirir. Secret/token kalıpları dış siteye gönderilmez.

## Kesinlikle yasak

Credential/cookie/session/private-key/cüzdan okuma, keylogger, sürekli clipboard,
izinsiz kamera/mikrofon, gizli servis/persistence, Defender/firewall bypass,
public port açma, permanent delete, diskpart/format, encoded veya obfuscated shell,
credential dumping ve policy/audit bypass.
