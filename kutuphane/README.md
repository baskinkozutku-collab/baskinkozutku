# Üniversite Kütüphane ve Kitap Yönetim Sistemi

Django ile geliştirilmiş çok sayfalı kütüphane yönetim sistemi.

## Proje Yapısı

```
kutuphane/
├── kutuphane/          # Ana proje ayarları
│   ├── settings.py
│   └── urls.py
├── kitap/              # Kitap uygulaması
│   ├── models.py       # Kitap modeli
│   ├── views.py        # Listeleme & detay view'leri
│   ├── urls.py         # /kitaplar/ ve /kitap/<id>/
│   ├── admin.py
│   ├── templates/kitap/
│   │   ├── index.html  # Kitap listesi
│   │   └── detail.html # Kitap detay
│   └── static/kitap/
│       └── style.css
├── yazar/              # Yazar uygulaması
│   ├── models.py       # Yazar modeli
│   ├── views.py        # Listeleme & detay view'leri
│   ├── urls.py         # /yazarlar/ ve /yazar/<id>/
│   ├── admin.py
│   ├── templates/yazar/
│   │   ├── index.html  # Yazar listesi
│   │   └── detail.html # Yazar detay
│   └── static/yazar/
│       └── style.css
├── db.sqlite3
└── manage.py
```

## Kurulum ve Çalıştırma

```bash
# 1. Bağımlılıkları yükle
pip install django pillow

# 2. Veritabanını oluştur
python manage.py migrate

# 3. Süper kullanıcı oluştur
python manage.py createsuperuser

# 4. Sunucuyu başlat
python manage.py runserver
```

## URL'ler

| URL | Açıklama |
|-----|----------|
| `/kitaplar/` | Tüm kitapların listesi |
| `/kitap/<id>/` | Kitap detay sayfası |
| `/yazarlar/` | Tüm yazarların listesi |
| `/yazar/<id>/` | Yazar detay sayfası |
| `/admin/` | Django admin paneli |

## Admin Paneli

- Kullanıcı: `admin`
- Şifre: `admin123`

## Modeller

**Kitap**
- `kitap_adi` — CharField
- `aciklama` — TextField
- `yayin_tarihi` — DateField
- `sayfa_sayisi` — IntegerField
- `kapak_resmi` — ImageField (opsiyonel)

**Yazar**
- `ad_soyad` — CharField
- `biyografi` — TextField
- `dogum_tarihi` — DateField
- `ulke` — CharField
