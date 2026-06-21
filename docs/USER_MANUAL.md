# Kullanım kılavuzu

## İlk kurulum

1. Proje kökünde `scripts/setup.ps1` çalıştırın.
2. `scripts/dev_backend.ps1` ve `scripts/dev_frontend.ps1` ayrı terminallerde açın.
3. `http://127.0.0.1:5173` adresinde ilk admin hesabını oluşturun.
4. Settings ekranından strict mode, localhost ve allowed root'ları doğrulayın.

Allowed root değiştirmek için backend'i durdurun, Git'e eklenmeyen
`backend/.env` içindeki `ALLOWED_ROOTS` değerini virgülle ayrılmış absolute Windows
yolları olarak düzenleyip backend'i yeniden başlatın.

## Ekranlar

- Dashboard: CPU, RAM, disk, uptime ve process sayısı.
- Chat: Sistem sorguları, allowlist uygulama başlatma, process kapatma ve Windows medya kontrolü.
- Browser: YouTube/Google/ChatGPT açma; approval ile arama ve ChatGPT prompt gönderme.
- Processes: Süreç listesi; kullanıcı süreçlerinde kill approval isteği.
- Files: İzinli kökte isim arama ve klasör listeleme.
- Projects: Güvenli metadata analizi ve pytest approval isteği.
- Approvals: Gerçek tool/params/argv, risk, süre, approve/reject.
- Audit Logs: Action, risk, status, özet ve yürütme süresi.
- Settings: Efektif güvenlik yapılandırmasının salt-okunur görünümü.

## Approval kullanımı

Onaylamadan önce target path, terminal `argv`, cwd, risk ve geri alınabilirliği
kontrol edin. Beklemediğiniz veya anlamadığınız işlemi reddedin. Approval tek
kullanımlıktır ve varsayılan 10 dakika içinde sona erer. Onay düğmesi işlemi hemen
yürütür; ayrı bir ikinci execute adımı yoktur.

ChatGPT komutunu ilk kez kullanmadan önce “ChatGPT'yi aç” yazın ve açılan ayrı
MehmetOS Chrome penceresinde hesabınıza giriş yapın. MehmetOS giriş bilgilerini
okumaz veya loglamaz; sonraki komutlarda bu izole profil oturumunu kullanır.

## Sorun giderme

- `python bulunamadı`: `py -0p` ile sürümleri görün, setup'ı `-PythonVersion 3.12` ile çalıştırın.
- 401: Oturumu kapatıp yeniden giriş yapın; JWT süresi 30 dakikadır.
- Path rejected: Yol allowed root dışında, protected alanda veya symlink ile kaçıyordur.
- Approval expired: Aynı işlemi yeniden isteyin; eski approval'ı tekrar kullanmayın.
- Frontend API'ye erişemiyor: Backend'in `127.0.0.1:8000`, frontend'in `127.0.0.1:5173` üzerinde olduğunu kontrol edin.
