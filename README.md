# 🎓 AI-Destekli Akıllı Öğrenim Yönetim Sistemi (LMS)

Bu proje, modern bir Öğrenim Yönetim Sistemi (LMS) ile yapay zeka entegrasyonunu bir araya getirerek öğrenci metinlerini analiz eden ve ders içeriklerini özetleyen akıllı bir eğitim platformudur.

---

## 🛠️ Mimari ve Çalışma Prensibi

Uygulama iki ana katmandan oluşmaktadır:

1. **FastAPI Backend (Port: 8000)**: SQLite veritabanı işlemlerini, kullanıcı rollerini (Öğretmen/Öğrenci), kurs & ders oluşturma işlemlerini yönetir ve LLM (Google Gemini & Groq) API entegrasyonlarını sunar.
2. **Streamlit Frontend (Port: 8501)**: Kullanıcının (öğrenci veya öğretmen) sisteme giriş yapabileceği, ders içeriklerini okuyabileceği, yapay zeka ile özet çıkartabileceği ve ödev analizi yapabileceği zengin ve şık bir arayüzdür.

---

## ✨ Özellikler

* **Oturum ve Yetki Yönetimi**: Öğretmen ve Öğrenci rolleri ile güvenli giriş/kayıt sistemi.
* **Kurs & Ders Yönetimi**: Öğretmenlerin ders/kurs ekleyebilmesi, öğrencilerin kursa kayıt olup dersleri takip edebilmesi.
* **Yapay Zeka Destekli Metin Özetleme**: Herhangi bir metnin veya ders içeriğinin tek tıkla özetini çıkartma.
* **Yapay Zeka Destekli Yazı Analizi**: Öğrenci ödev ve kompozisyonlarının dil bilgisi, üslup ve puanlama (100 üzerinden) yönünden detaylı raporlanması.
* **Analiz Geçmişi**: Öğrencilerin geçmiş yapay zeka analiz raporlarını profilinde görebilmesi.
* **Simülasyon Modu**: API Anahtarı olmadan da yerel akıllı kurallarla uygulamanın çalışmaya devam etmesi.

---

## 🚀 Kurulum ve Çalıştırma

Aşağıdaki adımları sırayla takip ederek projeyi yerel bilgisayarınızda çalıştırabilirsiniz:

### 1. Bağımlılıkları Yükleyin

Öncelikle gerekli Python kütüphanelerini yükleyin:

```bash
pip install -r requirements.txt
```

### 2. API Anahtarlarını Yapılandırın (Opsiyonel)

`.env` dosyasını açarak `GEMINI_API_KEY` veya `GROQ_API_KEY` değerlerini güncelleyin. Eğer bir API anahtarınız yoksa, uygulamayı yine de çalıştırabilirsiniz (Yapay Zeka özellikleri otomatik olarak yerel simülasyon modunda çalışacaktır). Ayrıca Streamlit arayüzünden de dinamik olarak API anahtarınızı girebilirsiniz.

### 3. FastAPI Backend Sunucusunu Başlatın

Proje ana dizininde aşağıdaki komutla backend sunucusunu başlatın:

```bash
uvicorn main:app --reload
```
> Sunucu başladığında `lms.db` SQLite veritabanı otomatik olarak oluşturulacak ve örnek verilerle doldurulacaktır (seeding).

### 4. Streamlit Frontend Arayüzünü Başlatın

Yeni bir terminal penceresinde aşağıdaki komutla arayüzü başlatın:

```bash
streamlit run app.py
```
> Streamlit otomatik olarak tarayıcınızda `http://localhost:8501` adresini açacaktır.

---

## 🔑 Hazır Kullanıcı Bilgileri (Giriş için)

Uygulama ilk kez başlatıldığında test edebilmeniz için veritabanına aşağıdaki kullanıcılar otomatik olarak eklenir:

* **Öğretmen Hesabı (Kurs ve ders ekleyebilir):**
  * **Kullanıcı Adı:** `teacher`
  * **Şifre:** `password123`

* **Öğrenci Hesabı (Kursa kaydolabilir, yapay zeka analizi yapabilir):**
  * **Kullanıcı Adı:** `student`
  * **Şifre:** `password123`
