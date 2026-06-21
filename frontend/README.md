# MehmetOS Frontend

React, TypeScript ve Vite tabanlı yerel yönetim panelidir. Access token yalnızca
sekme ömründeki `sessionStorage` içinde tutulur. Backend varsayılan olarak
`http://127.0.0.1:8000` adresindedir.

```powershell
npm install
npm run dev
```

Farklı bir backend adresi için yerel, Git'e eklenmeyen `.env.local` dosyasında
`VITE_API_URL` tanımlanabilir.

