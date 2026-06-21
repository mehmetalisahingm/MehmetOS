# Threat model

## Korunan varlıklar

Kullanıcı dosyaları, credential ve tokenlar, OS bütünlüğü, kullanıcı oturumu,
approval niyeti, audit izi ve uzaktan erişim sınırıdır.

## Aktörler

- Malicious prompt veya dosyaya gömülü prompt injection.
- Aynı makinedeki düşük yetkili yerel saldırgan.
- Yanlış yapılandırılmış tunnel üzerinden remote saldırgan.
- Çalınmış JWT/parola kullanan saldırgan.
- Zararlı proje/dependency içeriği.
- Yönetici yetkili yerel saldırgan; MVP buna karşı tam koruma vaat etmez.

| Tehdit | Saldırı yolu | Temel azaltım | Kalan risk |
|---|---|---|---|
| Prompt injection | Mesaj/dosya policy bypass ister | İçerik veri kabul edilir; registry/policy deterministik | Planner sosyal mühendislik metni üretebilir |
| Path traversal | `..`, absolute path, junction/symlink | Resolve + allowed/blocked roots | Yerel TOCTOU/reparse race |
| Command injection | Shell metachar, encoded command | Template-only argv, Pydantic, `shell=False` | İzinli test scriptinin kendi davranışı zararlı olabilir |
| Credential leakage | `.env`, browser, private key, audit output | Klasör/dosya denylist, mask, memory rejection | Bilinmeyen secret formatı maskeden kaçabilir |
| Approval tampering | Parametre onaydan sonra değişir | Canonical hash + süre + atomik tek claim | DB admin bütün kaydı değiştirebilir |
| Replay/race | Aynı approval iki kez çağrılır | Status transition atomik ve fail-closed | Crash sonrası `approved` kayıt manuel inceleme ister |
| Unauthorized remote access | Public bind/tunnel hatası | Localhost default, JWT, CORS, rate limit | 2FA ve proxy-aware IP doğrulama henüz yok |
| Brute force | Login denemeleri | Argon2, kısa JWT, sliding-window limit | In-memory limit restart ile sıfırlanır |
| Malicious dependency | `npm install`, test/script side effects | Install template yok; test çalıştırma approval ister | Onaylı test kodu kullanıcı yetkisiyle çalışır |
| Process abuse | Kritik PID kill | System isim/PID/kullanıcı denylist, graceful terminate | İsim tabanlı sınıflandırma eksik kalabilir |
| Audit manipulation | SQLite dosyasını değiştir | Auth + kapsamlı kayıt | İmza/hash-chain yok |
| XSS/token theft | UI script injection | React escaping, CSP için remote proxy önerisi, sessionStorage | Dependency veya gelecekteki unsafe HTML hatası |

## Güven sınırları

LLM çıktısı, kullanıcı metni, dosya içeriği, proje scriptleri ve tunnel header'ları
güvenilmezdir. Backend policy kodu ve yerel admin tarafından korunan config güven
sınırıdır. Uzak erişim etkinleştirildiğinde proxy identity tek başına backend auth
yerine geçmez; iki katman birlikte kullanılmalıdır.

