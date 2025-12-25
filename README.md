# Bardakargo 🚚

**Bardakargo**, modern, hızlı ve güvenilir bir kargo takip ve yönetim sistemidir. Flask altyapısı üzerine inşa edilmiş olup, gerçek zamanlı rota optimizasyonu (OSRM), detaylı kurye/müşteri panelleri ve akıllı yönetim araçları sunar.

![Bardakargo Dashboard](https://via.placeholder.com/800x400?text=Bardakargo+Dashboard+Preview)

## 🌟 Özellikler

*   **📦 Kapsamlı Gönderi Yönetimi**: Kargo oluşturma, durum güncelleme, barkod (takip no) sistemi.
*   **🗺️ Akıllı Rota (OSRM)**: Kuryeler için gerçek yol ağını kullanan, virajına kadar doğru rota, mesafe ve süre hesaplaması.
*   **👤 Çoklu Rol Sistemi**:
    *   **Admin**: Tüm sistemi yönetir, kurye atar, istatistikleri görür.
    *   **Kurye**: Üzerine atanan kargoları görür, en iyi rotayı çizer, teslimat yapar.
    *   **Müşteri**: Kendi gönderilerini takip eder, geçmişini görüntüler.
*   **📍 Canlı Takip**: Gönderinin hangi aşamada olduğunu (Transfer Merkezi, Dağıtımda, Teslim Edildi) ve harita üzerindeki tahmini konumunu gösterir.
*   **🎨 Modern Arayüz**: Kullanıcı dostu, responsive ve şık tasarım.

## 🛠️ Teknolojiler

*   **Backend**: Python, Flask, MySQL
*   **Frontend**: HTML5, CSS3, JavaScript (Bootstrap 5)
*   **Harita & Rota**: Leaflet.js, OSRM (Open Source Routing Machine)
*   **Veritabanı**: MySQL

## 🚀 Kurulum

Projeyi kendi bilgisayarınızda çalıştırmak için adımları takip edin.

### Gereksinimler
*   Python 3.8+
*   MySQL Server

### Adım 1: Projeyi Klonlayın
```bash
git clone https://github.com/kullaniciadi/bardakargo.git
cd bardakargo
```

### Adım 2: Sanal Ortam (Venv) Kurun
```bash
# Windows
python -m venv .venv
.\.venv\Scripts\activate

# Mac/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Adım 3: Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
```

### Adım 4: Veritabanı Ayarları
1.  MySQL'de boş bir veritabanı oluşturun (örn: `kargo_db`).
2.  Proje ana dizinindeki `.env.example` dosyasının adını `.env` olarak değiştirin ve bilgileri güncelleyin:

```env
DB_HOST=127.0.0.1
DB_USER=root
DB_PASSWORD=sifreniz
DB_NAME=kargo_db
SECRET_KEY=gizli_anahtar
```

### Adım 5: Veritabanını Kurun
Veritabanı tablolarını ve örnek verileri (100+ müşteri, kurye, gönderi) otomatik yüklemek için:

```bash
python scripts/seed_bulk_users.py
```
> **Not:** Şema (`db/schema.sql`) otomatik olarak uygulanacaktır.

### Adım 6: Çalıştırın!
```bash
flask run
```
Tarayıcınızda `http://127.0.0.1:5000` adresine gidin.

## 🔑 Demo Giriş Bilgileri

Sistemde hazır tanımlı gelen kullanıcılar (Seed işlemi sonrası):

| Rol | Kullanıcı Adı / Email | Şifre |
| :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` |
| **Müşteri** | `musteri1@demo.local` | `123456` |
| **Kurye** | `kurye1` | `123456` |

> Tüm müşteriler için şifre: `123456`
> Tüm kuryeler için şifre: `123456`

## 📁 Proje Yapısı

```
bardakargo/
├── app/
│   ├── static/      # CSS, JS, Resimler
│   ├── templates/   # HTML Dosyaları
│   ├── routes.py    # URL Yönlendirmeleri ve API
│   ├── db.py        # Veritabanı Bağlantısı
│   └── routing.py   # OSRM ve Rota Algoritmaları
├── db/
│   └── schema.sql   # Veritabanı Şeması
├── scripts/         # Kurulum ve Veri Scripts
├── .env             # Hassas Ayarlar (Git'e atılmaz)
└── run.py           # Başlatıcı
```

## 🤝 Katkıda Bulunma
Pull request'ler kabul edilir. Büyük değişiklikler için önce tartışma başlatınız.

## 📄 Lisans
MIT
