# Sistem mimarisi

MehmetOS iki süreçten oluşur: localhost FastAPI backend ve React yönetim paneli.
SQLite kullanıcı, approval, memory ve audit kayıtlarını saklar. `MockLLMProvider`
MVP'de deterministik plan üretir; gerçek sağlayıcı eklendiğinde de execution
yetkisi almayacaktır.

```mermaid
flowchart LR
    UI["React panel"] -->|"JWT + yapılandırılmış istek"| API["FastAPI routes"]
    API --> AUTH["Auth + rate limit"]
    AUTH --> PLAN["Planner / MockLLM"]
    PLAN --> EXEC["Agent executor"]
    EXEC --> REG["Tool registry"]
    REG --> POLICY["Risk + path + command policy"]
    POLICY -->|"read / low risk"| TOOL["Tool handler"]
    POLICY -->|"approval required"| APPROVAL["Approval queue"]
    APPROVAL -->|"hash + expiry + one-time claim"| TOOL
    TOOL --> OS["Windows / allowed files / subprocess"]
    EXEC --> AUDIT["Masked audit log"]
    APPROVAL --> AUDIT
    AUTH --> AUDIT
```

## Sorumluluklar

- `auth/`: Argon2 parola hash'i, JWT üretimi/doğrulaması, ilk admin kurulumu.
- `security/`: risk seviyesi, path/command policy, sanitizer ve rate limiter.
- `tools/`: Pydantic parametre şemalı metadata registry ve küçük handler'lar.
- `agent/`: provider arayüzü, güvenilmeyen plan ve deterministik executor.
- `approvals/`: canonical JSON SHA-256 hash, süre, atomik claim, tek kullanım.
- `audit/`: secret-masked olay kaydı ve filtreli okuma API'si.
- `websocket/`: JWT doğrulamalı canlı sistem durumu.

## Agent akışı

1. Auth ve rate limit doğrulanır.
2. Planner yalnızca `{tool_name, params, explanation}` önerir.
3. Registry bilinmeyen tool'u ve fazla/bozuk parametreyi reddeder.
4. Risk policy `FORBIDDEN` işlemi durdurur.
5. `READ_ONLY/LOW_RISK` handler çalışır ve audit yazılır.
6. `APPROVAL_REQUIRED` için parametreler canonical hale getirilip hash'lenir.
7. Onayda süre, durum ve hash doğrulanır; kayıt atomik olarak claim edilir.
8. Aynı kayıt tekrar kullanılamaz; sonuç veya hata maskeli audit'e yazılır.

## Genişletme kuralı

Yeni capability önce Pydantic params modeli ve `ToolDefinition` ile kaydedilir.
Route veya LLM doğrudan OS API'sine erişmez. Yeni terminal davranışı yeni bir
`CommandPolicy` template'i gerektirir; serbest `command: str` alanı eklenmez.

