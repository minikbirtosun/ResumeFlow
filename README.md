# ResumeFlow

**ResumeFlow**, Chrome ve diğer tarayıcılarda yarıda kalan büyük boyutlu (50 GB+) eksik indirmeleri (`.crdownload`, `.part`, `.partial` veya yarım kalmış herhangi bir dosya) kaldığı yerden güvenli bir şekilde devam ettirmek için geliştirilmiş modern, sade ve hafif bir Python masaüstü uygulamasıdır.

---

## Özellikler

- **Güvenli Devam Ettirme (HTTP Range & 206 Doğrulaması):**
  - Seçilen dosyanın diskteki tam byte boyutunu okur ve sunucuya `Range: bytes=<mevcut_boyut>-` + `Accept-Encoding: identity` başlıklarıyla istek gönderir.
  - Sunucunun **mutlaka `206 Partial Content`** döndüğünü ve `Content-Range` başlangıç offsetinin diskteki dosya boyutuyla birebir eşleştiğini doğrular.
  - Sunucu devam ettirmeyi desteklemiyorsa (örneğin `200 OK` dönüyorsa) mevcut dosyayı **kesinlikle açmaz, bozmaz ve üzerine yazmaz**; kullanıcıyı net bir uyarı penceresiyle bilgilendirir.
- **50 GB+ Dosyalar İçin RAM Dostu Yazma:**
  - Veriyi belleğe doldurmadan 1 MB'lık parçalar (chunked streaming) hâlinde `append binary` (`ab`) modunda diske yazar.
  - İndirme başlamadan önce diskteki boş alanı kontrol eder, periyodik `flush` ve tamamlanma/duraklatma anında `os.fsync()` ile veri bütünlüğünü güvence altına alır.
  - Sunucunun beyan edilen `Content-Range` sınırından fazla veri göndermesine veya erken bağlantı kopmasına (premature EOF) karşı koruma içerir.
- **Otomatik Yeniden Deneme (Retry) ve Ağ Dayanıklılığı:**
  - Bağlantı koptuğunda, zaman aşımı olduğunda veya geçici sunucu hatalarında (`408`, `429`, `5xx`) üstel geri çekilme (exponential backoff) ile otomatik yeniden dener.
  - Her yeniden denemede diskteki güncel dosya boyutunu yeniden okuyarak zaten yazılmış verinin tekrarlanmasını engeller.
- **Donmayan Modern Masaüstü Arayüzü:**
  - `CustomTkinter` ile göz yormayan koyu tema ve çoklu iş parçacığı (multi-threading + thread-safe kuyruk) mimarisi.
  - Dosya seçildiğinde mevcut boyutun otomatik hesaplanması (KB / MB / GB / TB).
  - Hızlı **Yapıştır** butonu, canlı ilerleme çubuğu, yüzdelik oran, anlık hız (`MB/s`), indirilen / toplam boyut, tahmini kalan süre (`ETA`) ve zaman damgalı durum/log alanı.
  - İndirme tamamlandığında `.crdownload` / `.part` uzantısını güvenli biçimde (mevcut dosyaların üzerine yazmadan) otomatik temizleme veya kullanıcıya sorma seçeneği.

---

## Proje Yapısı

```text
ResumeFlow/
├── main.py                  # Uygulama giriş noktası
├── requirements.txt         # Çalıştırma bağımlılıkları
├── requirements-dev.txt     # Test ve .exe derleme bağımlılıkları
├── build.bat                # Tek tıkla PyInstaller .exe derleme betiği
├── .gitignore               # Python, PyInstaller ve geçici dosya hariç tutmaları
├── LICENSE                  # MIT Lisansı
├── README.md                # Proje dokümantasyonu
├── src/
│   ├── __init__.py
│   ├── constants.py         # Sabitler, HTTP kodları, Enum'lar ve mesaj şablonları
│   ├── models.py            # İlerleme, sonuç ve Content-Range veri modelleri
│   ├── utils.py             # Boyut/ETA biçimlendirme, URL/header doğrulama, disk kontrolü
│   ├── downloader.py        # Çekirdek devam ettirme (Resume) indirme motoru
│   └── ui/
│       ├── __init__.py
│       ├── theme.py         # Tema renkleri, yazı tipleri ve arayüz metin sabitleri
│       └── app.py           # CustomTkinter ana uygulama penceresi
└── tests/
    ├── __init__.py
    └── test_downloader.py   # Yerel HTTP sunucusu ile otomatik motor testleri
```

---

## Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.10 veya üzeri (Windows önerilir)

### Kaynak Koddan Çalıştırma

```powershell
# 1. Sanal ortam oluşturun ve etkinleştirin
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Gerekli kütüphaneleri yükleyin
pip install -r requirements.txt

# 3. Uygulamayı başlatın
python main.py
```

---

## Kullanım

1. **Dosya Seç:** Bilgisayarınızdaki yarım kalmış `.crdownload` veya eksik dosyayı seçin. Mevcut boyut otomatik hesaplanıp ekranda gösterilir.
2. **İndirme Bağlantısı:** Tarayıcıdan veya indirme kaynağından aldığınız güncel indirme linkini yapıştırın (**Yapıştır** butonunu kullanabilirsiniz).
3. **Başlat / Devam Et:** İndirmeyi başlatın. Dilediğiniz zaman **Duraklat** ile güvenle durdurup daha sonra kaldığınız yerden devam ettirebilirsiniz.
4. **Tamamlama:** İndirme bittiğinde `.crdownload` uzantısı seçiminize göre otomatik veya onayınızla temizlenir.

---

## Testleri Çalıştırma

```powershell
pip install -r requirements-dev.txt
pytest -v
```

---

## Tek Dosya (`.exe`) Olarak Derleme (PyInstaller)

Python kurulu olmayan Windows bilgisayarlarda da çalışacak tek bir `.exe` dosyası oluşturmak için proje klasöründeki `build.bat` dosyasına çift tıklamanız veya terminalden çalıştırmanız yeterlidir:

```powershell
.\build.bat
```

Derleme tamamlandığında çalıştırılabilir dosya `dist\ResumeFlow.exe` konumunda oluşturulur.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
