# Güvenli uzak erişim

MehmetOS varsayılan olarak yalnızca `127.0.0.1` üzerinde çalışır. Kendi kendine
tunnel açmaz, firewall değiştirmez ve public port yayınlamaz. Router port-forward
ve backend'i doğrudan `0.0.0.0` üzerinde yayınlamak önerilmez.

## Önerilen yaklaşım 1: Tailscale

Bilgisayar ve telefon aynı tailnet'e alınır. MehmetOS localhost'ta kalır;
[Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve) yerel
servisi yalnızca tailnet içinden yayınlayan reverse proxy olarak kullanılabilir.
Tailnet ACL/grants ile yalnızca kullanıcının cihazlarına izin verin, cihaz onayı ve
MFA kullanın. Funnel public internet yayınlar; MehmetOS için kullanılmamalıdır.

## Önerilen yaklaşım 2: Cloudflare Tunnel

Tunnel outbound bağlantı kurduğu için router portu açılmaz. Resmi
[local tunnel rehberi](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/get-started/create-local-tunnel/)
izlenmeli ve origin yalnızca `http://127.0.0.1:<port>` olmalıdır. DNS hostname'i
tek başına yeterli değildir: Cloudflare Access policy ile belirli kullanıcı/e-posta,
MFA ve mümkünse cihaz posture şartı uygulanmalıdır.

## Zorunlu kontrol listesi

1. Güçlü, benzersiz admin parolası ve rastgele JWT secret.
2. HTTPS; düz HTTP ile internet/trusted olmayan LAN üzerinden erişim yok.
3. Tunnel/VPN kimliği yanında MehmetOS JWT auth açık kalır.
4. IP/identity allowlist ve rate limit uygulanır.
5. Reverse proxy access loglarında `Authorization` ve WebSocket `token` query'si redakte edilir.
6. Frontend ve API mümkünse aynı HTTPS origin arkasında sunulur; CORS tam origin ile sınırlandırılır.
7. `ENABLE_REMOTE_MODE=true` yalnızca yukarıdaki kontrollerden sonra verilir.
8. DB ve `.env` dosyaları yalnızca ilgili Windows hesabının NTFS erişimine açık olur.
9. Otomatik güncelleme yerine kontrollü dependency/security audit yapılır.

## MVP uyarısı

2FA backend'in içinde, trusted-proxy/IP doğrulaması, refresh token rotasyonu,
kriptografik audit log ve production frontend serving henüz yoktur. Bu nedenle
uzaktan erişim kişisel, düşük kullanıcı sayılı ve VPN/Zero Trust arkasında olmalı;
çıplak public servis olarak değerlendirilmemelidir.

