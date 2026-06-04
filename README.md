# AppAware — Bütünleşik Bilgi Güvenliği Farkındalık Programı

Yazılım Gereksinim Analiz Dökümanı'na göre geliştirilmiş, kurum içi bilgi güvenliği
farkındalık ölçüm, eğitim ve raporlama platformu.

## Mimari

- **Backend:** Python 3 + Flask + psycopg2 + bcrypt + PyJWT
- **Frontend:** React 19 (Create React App) + react-router + axios — saf `.js` dosyalar
- **Veritabanı:** PostgreSQL (14 tablo)

```
labodev2/
├── backend/          # Flask API (port 5001)
├── frontend/         # React SPA (port 3001)
└── README.md
```

## Kurulum

### 1. PostgreSQL
PostgreSQL ve pgAdmin yüklü olmalı. `postgres` kullanıcısının parolası `backend/.env` ile aynı olmalı.

### 2. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt

python database.py           # appware DB + 14 tablo
python seed_roles.py         # admin/manager/user rolleri
python seed_admin.py         # admin / Admin123!
python seed_demo.py          # opsiyonel: demo veri (5 kullanıcı + soru seti + risk olayları)

python app.py                # http://localhost:5001
```

### 3. Frontend
```bash
cd frontend
npm install
npm start                    # http://localhost:3001
```

## Hesaplar

| Kullanıcı | Parola | Rol |
|---|---|---|
| `admin` | `Admin123!` | Sistem Yöneticisi |
| `manager1` | `Demo1234` | Yönetici (BG/İK) |
| `ahmet`, `ayse`, `mehmet`, `zeynep`, `hakan` | `Demo1234` | Son Kullanıcı |

> Demo kullanıcılar `seed_demo.py` çalıştırıldığında oluşur.

## Modüller (YGB Eşleşmesi)

| Modül | YGB | Yol |
|---|---|---|
| Kimlik Doğrulama (JWT, RBAC, 5/15dk kilit) | 3.2.1 | `/login` |
| Audit Log | 3.2.1.3 | `/admin/audit` |
| Departman & Kullanıcı Yönetimi | 3.8.1.1-3 | `/admin/departments`, `/admin/users` |
| Soru Seti Yönetimi | 3.2.2.2 | `/admin/question-sets` |
| Anket Atama + KEM Çözme + Bireysel Skor | 3.2.2 | `/admin/assignments`, `/my-assessments` |
| Risk Göstergeleri (DSEA) | 3.2.3, 3.8.1.10 | `/admin/risk-indicators` |
| Çok Boyutlu Olgunluk Skoru | 3.2.3 | `/dashboard` |
| Eğitim İçerikleri + Otomatik Atama | 3.2.4 | `/admin/training-*`, `/my-trainings` |
| Raporlama (CSV/JSON) | 3.1.3.4 | `/admin/reports` |

## Uçtan Uca Demo Senaryosu

1. `python seed_demo.py` çalıştır.
2. **admin** ile giriş → **Atamalar** → "Temel Bilgi Güvenliği Farkındalığı" setini tüm demo kullanıcılara ata.
3. **ahmet** olarak giriş → **Anketlerim** → anketi çöz → sonucu gör.
4. **admin** → **Risk Olayları** → birkaç olay ekle (zaten seed verisi de var).
5. **AYP Dashboard** → "Yeniden Hesapla" → kurumsal olgunluk skoru oluşur.
6. **Eğitim Atamaları** → ⚡ "Otomatik Ata" → düşük skorlu kullanıcılara eğitim atanır.
7. **ahmet** → **Eğitimlerim** → "Tamamlandı olarak işaretle".
8. **admin** → **Raporlar** → CSV indir, KPI'ları gör.
9. **admin** → **Audit Log** → tüm giriş denemeleri burada.

## API

Kimlik doğrulama: `POST /api/auth/login` → `{ token, user }`. Her istekte `Authorization: Bearer <token>` header'ı.

Tüm endpoint'ler `routes/` altındaki blueprint'lerde gruplandı:
- `auth_routes.py`, `audit_routes.py`
- `users.py`, `departments.py`, `roles.py`
- `question_sets.py`, `assessments.py`
- `risk_indicators.py`, `maturity.py`
- `training.py`, `reports.py`

## Güvenlik Notları

- Parolalar bcrypt salted hash ile saklanır.
- JWT süresi `.env` üzerinden 30 dk (YGB 3.2.1.3 oturum yönetimi).
- 5 ardışık hatalı denemede hesap 15 dk kilitlenir (YGB 3.2.1.1).
- Tüm giriş olayları `audit_log` tablosuna yazılır.
- CORS dev için açık; production'da kısıtlanmalı.
- `.env` dosyası asla commit edilmez (`.gitignore` var).

## Eksik / Production Öncesi Yapılacaklar

- HTTPS/TLS terminasyonu (nginx/reverse proxy)
- Gerçek SSO/LDAP entegrasyonu (3.1.3.1)
- SMTP e-posta bildirimleri (3.1.4.3)
- Veritabanında "encryption at rest" yapılandırması (3.5.4)
- KVKK uyumlu otomatik veri silme cron'u (3.7.1)
