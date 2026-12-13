# HEIC Studio — Galeri Görüntüleyici & Dönüştürücü

iPhone ve modern cihazlardan aktarılan `.HEIC` fotoğrafları, standart görselleri ve videoları Windows üzerinde hızlıca görüntülemek, yönetmek ve `.JPG` / `.PNG` formatına dönüştürmek için Python ile geliştirilmiş masaüstü uygulaması.

## ✨ Özellikler

- **Geniş Format Desteği:** `.heic`, `.jpg`, `.jpeg`, `.png`, `.webp` görselleri ile `.mp4`, `.hevc`, `.mov` videolarını tek arayüzde açar.
- **Tekli ve Toplu Dönüştürme:** Açık olan görseli JPG/PNG olarak kaydedebilir veya klasördeki tüm `.heic` dosyalarını tek tıkla toplu olarak JPG formatına çevirebilirsin.
- **Akıcı Galeri Deneyimi:** Küçük resimler (thumbnail) arka planda yüklenir, büyük klasörlerde arayüz donmaz.
- **Akıllı Görüntüleme:** iPhone fotoğraflarındaki EXIF yön bilgisini otomatik düzeltir, manuel 90° döndürme ve tam ekran modu sunar.
- **Video Oynatıcı:** En-boy oranını koruyarak video oynatır (`Space` ile duraklatma/devam ettirme).
- **Modern Koyu Tema:** Göz yormayan arayüz, canlı çözünürlük/boyut bilgisi ve hızlı dosya silme desteği.

## 🚀 Kurulum

Projeyi bilgisayarına indirip gerekli kütüphaneleri kurmak için terminalde şu komutları çalıştır:

```bash
git clone [https://github.com/elemozkan/heic_uygulama.git](https://github.com/elemozkan/heic_uygulama.git)
cd heic_uygulama
pip install -r requirements.txt

💻 Kullanım

python uygulama.py

1.Klasör Aç butonuna tıklayarak fotoğraf ve videolarının bulunduğu klasörü seç.

2.Alt şeritten veya yön tuşlarıyla dosyalar arasında gez.

3.Tekli dönüştürme için Bu Resmi JPG Yap, klasördeki tüm HEIC dosyaları için Tüm HEIC'leri Dönüştür butonunu kullan.

🛠️ Kullanılan Teknolojiler

Python 3

Tkinter (Masaüstü arayüz)

Pillow & pillow-heif (Görsel işleme ve HEIC desteği)

OpenCV (Video oynatma)

📄 Lisans

Bu proje kişisel kullanım ve geliştirme amacıyla açık kaynak olarak paylaşılmıştır.
---

### 3. GitHub'a Gönderme
Dosyaları kaydettikten sonra PowerShell'de sırasıyla şu komutları çalıştırarak reponu güncelleyebilirsin:

```powershell
git add .
git commit -m "HEIC Studio arayuzu, toplu donusturme ve dokumantasyon eklendi"
git push

