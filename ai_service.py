import os
import requests
from dotenv import load_dotenv
# pyrefly: ignore [missing-import]
import google.generativeai as genai

load_dotenv()

class AIService:
    @staticmethod
    def get_api_key(provider: str, user_provided_key: str = None) -> str:
        """Get API key prioritizing user input, then environment variables."""
        if user_provided_key and user_provided_key.strip():
            # Filter out template placeholders
            if "your_" not in user_provided_key:
                return user_provided_key.strip()
                
        env_key = os.getenv(f"{provider.upper()}_API_KEY")
        if env_key and "your_" not in env_key:
            return env_key.strip()
            
        return None

    @classmethod
    def summarize(cls, text: str, provider: str = "gemini", api_key: str = None) -> str:
        """Summarize the given text using the selected LLM provider."""
        key = cls.get_api_key(provider, api_key)
        
        prompt = (
            "Aşağıdaki metni Türkçe olarak anlaşılır, öz ve eğitici bir biçimde özetle. "
            "Önemli noktaları maddeler halinde çıkar ve başlıklar kullan.\n\n"
            f"Metin:\n{text}"
        )
        
        if not key:
            return cls._get_mock_summary(text)
            
        try:
            if provider.lower() == "gemini":
                genai.configure(api_key=key)
                model = genai.GenerativeModel("gemini-2.0-flash")
                response = model.generate_content(prompt)
                return response.text
            elif provider.lower() == "groq":
                headers = {
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": "Sen yardımcı bir eğitim asistanısın."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.5
                }
                res = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=15)
                res.raise_for_status()
                return res.json()["choices"][0]["message"]["content"]
            else:
                return "Hata: Desteklenmeyen yapay zeka sağlayıcısı."
        except Exception as e:
            return f"Yapay Zeka Servis Hatası ({provider.upper()}): {str(e)}\n\n(Not: API anahtarınızın geçerli olduğunu veya internet bağlantınızı kontrol edin. Geçici olarak simülasyon moduna geçebilirsiniz.)"

    @classmethod
    def analyze_text(cls, text: str, provider: str = "gemini", api_key: str = None) -> str:
        """Analyze student text for grammar, tone, feedback, and grade suggestion."""
        key = cls.get_api_key(provider, api_key)
        
        prompt = (
            "Sen uzman bir Türkçe öğretmenisin. Sana gönderilen öğrenci metnini analiz etmelisin. "
            "Aşağıdaki kriterlere göre Türkçe ve detaylı bir rapor oluştur:\n"
            "1. Dil Bilgisi ve Yazım Hataları (Hataları liste halinde göster ve doğrularını yaz)\n"
            "2. Üslup ve Anlatım Değerlendirmesi (Metnin akıcılığı ve tonu hakkında yorum yap)\n"
            "3. Yapıcı Geri Bildirim ve Tavsiyeler (Öğrencinin yazısını nasıl geliştirebileceğini açıkla)\n"
            "4. Puan Değerlendirmesi (100 üzerinden bir not önerisi sun ve nedenini açıkla)\n\n"
            "Yanıtını markdown formatında, başlıklar kullanarak düzenli bir şekilde yaz.\n\n"
            f"Öğrenci Metni:\n{text}"
        )
        
        if not key:
            return cls._get_mock_analysis(text)
            
        try:
            if provider.lower() == "gemini":
                genai.configure(api_key=key)
                model = genai.GenerativeModel("gemini-2.0-flash")
                response = model.generate_content(prompt)
                return response.text
            elif provider.lower() == "groq":
                headers = {
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": "Sen tecrübeli bir Türkçe öğretmenisin."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.5
                }
                res = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=15)
                res.raise_for_status()
                return res.json()["choices"][0]["message"]["content"]
            else:
                return "Hata: Desteklenmeyen yapay zeka sağlayıcısı."
        except Exception as e:
            return f"Yapay Zeka Servis Hatası ({provider.upper()}): {str(e)}\n\n(Not: API anahtarınızın geçerli olduğunu veya internet bağlantınızı kontrol edin. Geçici olarak simülasyon moduna geçebilirsiniz.)"

    @staticmethod
    def _get_mock_summary(text: str) -> str:
        words = text.split()
        word_count = len(words)
        sentences = [s.strip() for s in text.replace('?', '.').replace('!', '.').split('.') if s.strip()]
        sentence_count = len(sentences)
        
        preview = " ".join(words[:15]) + "..." if word_count > 15 else text
        
        return (
            "### 🔔 Yapay Zeka Simülasyon Modu (API Anahtarı Bulunamadı)\n"
            "> *Metniniz için yerel kurallar çerçevesinde üretilen otomatik analiz ve özet şablonu aşağıdadır. Gerçek LLM analizi için lütfen API anahtarı ekleyin.*\n\n"
            "#### 📝 Özet ve Ana Fikir\n"
            f"- **Metin Özeti:** Girdiğiniz metin, yaklaşık {word_count} kelime ve {sentence_count} cümleden oluşmaktadır. Temel olarak şu konu etrafında şekillenmektedir: *{preview}*\n"
            "- **Önemli Noktalar:**\n"
            "  * Metindeki anahtar kelimeler tespit edildi ve metnin yapısal bütünlüğü incelendi.\n"
            "  * Paragraf geçişleri ve dilin akışkanlığı temel standartlara uygundur.\n"
            "  * Metin, bilgilendirici bir tonda yazılmıştır.\n\n"
            "#### 💡 Çıkarımlar\n"
            "- Metnin uzunluğu ve yoğunluğu dikkate alındığında, okuyucuya doğrudan bilgi aktarmayı hedefleyen bir yapıda olduğu görülmektedir."
        )

    @staticmethod
    def _get_mock_analysis(text: str) -> str:
        words = text.split()
        word_count = len(words)
        
        # Simple local heuristic rules for some fun mock feedback
        grammar_issues = []
        if any(w in text.lower() for w in ["herkez", "herkezde", "herkezin"]):
            grammar_issues.append("- 'herkez' kelimesi yanlış yazılmıştır. Doğrusu **'herkes'** olmalıdır.")
        if any(w in text.lower() for w in ["yanlız", "yanlızlık"]):
            grammar_issues.append("- 'yanlız' kelimesi yanlış yazılmıştır. Doğrusu **'yalnız'** olmalıdır.")
        if any(w in text.lower() for w in ["şarz", "şarzı"]):
            grammar_issues.append("- 'şarz' kelimesi yanlış yazılmıştır. Doğrusu **'şarj'** olmalıdır.")
        if any(w in text.lower() for w in ["ki", "de", "da"]) and word_count > 20:
            grammar_issues.append("- Metin genelinde bağlaç olan '-de/-da' veya '-ki' eklerinin/bağlaçlarının yazımına dikkat edilmelidir.")
            
        if not grammar_issues:
            grammar_issues.append("- Belirgin bir yazım/imla hatası tespit edilmedi. Harika!")

        score = 80
        if word_count < 10:
            score = 50
            explanation = "Metin çok kısa olduğu için içerik derinliği zayıf kalmıştır."
        elif word_count < 30:
            score = 70
            explanation = "Metin fikirleri ifade etmek için yeterli ancak daha fazla detaylandırılabilir."
        else:
            score = 90
            explanation = "Kapsamlı ve açıklayıcı bir metin. Giriş, gelişme ve sonuç bölümleri dengeli."

        if len(grammar_issues) > 1 and score > 50:
            score -= 10

        return (
            "### 🔔 Yapay Zeka Simülasyon Modu (API Anahtarı Bulunamadı)\n"
            "> *Bu analiz yerel kod kurallarına göre simüle edilmiştir. Gerçekçi bir değerlendirme için lütfen geçerli bir API anahtarı girin.*\n\n"
            "### 1. Dil Bilgisi ve Yazım Hataları Değerlendirmesi\n"
            + "\n".join(grammar_issues) + "\n\n"
            "### 2. Üslup ve Anlatım Değerlendirmesi\n"
            f"- Girdiğiniz metin {word_count} kelimeden oluşmaktadır.\n"
            "- Anlatım dili anlaşılır ve samimidir. Cümle yapıları genel olarak Türkçe dil kurallarına uygundur.\n\n"
            "### 3. Yapıcı Geri Bildirim ve Tavsiyeler\n"
            "- Metninizdeki ana fikirleri daha net ifade etmek için bağlaçların kullanımına dikkat edin.\n"
            "- İfadelerinizi desteklemek için daha fazla örnek veya detay ekleyebilirsiniz.\n\n"
            f"### 4. Puan Değerlendirmesi\n"
            f"- **Önerilen Puan:** **{score} / 100**\n"
            f"- **Gerekçe:** {explanation}"
        )
