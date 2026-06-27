import os
import hashlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from models import Base, User, Course, Lesson

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./lms.db")

# Create engine
# connect_args={"check_same_thread": False} is required for SQLite in multi-threaded environments like FastAPI/Streamlit
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Helper function to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Password hashing helper (portable & secure using salt + SHA256)
SALT = "lms_yapayzeka_secure_salt_2026!"

def hash_password(password: str) -> str:
    return hashlib.sha256((password + SALT).encode('utf-8')).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password

# Database seeding
def init_db():
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if database is already seeded
        if db.query(User).first() is None:
            print("Seeding database with default data...")
            
            # Create a default teacher/admin
            teacher = User(
                username="teacher",
                email="teacher@lms.com",
                hashed_password=hash_password("password123"),
                role="admin"
            )
            
            # Create a default student
            student = User(
                username="student",
                email="student@lms.com",
                hashed_password=hash_password("password123"),
                role="student"
            )
            
            db.add(teacher)
            db.add(student)
            db.commit()
            db.refresh(teacher)
            db.refresh(student)
            
            # Create a default course
            course = Course(
                title="Yapay Zeka ve Doğal Dil İşlemeye Giriş",
                description="Bu kurs yapay zeka, büyük dil modelleri (LLM) ve doğal dil işleme (NLP) konularını temel düzeyde öğretmeyi amaçlar.",
                instructor_id=teacher.id
            )
            db.add(course)
            db.commit()
            db.refresh(course)
            
            # Create a couple of default lessons
            lesson1 = Lesson(
                title="1. Ünite: Büyük Dil Modelleri (LLM) Nedir?",
                content="Büyük Dil Modelleri (LLM), milyarlarca parametre içeren ve insan dilini taklit edebilen yapay sinir ağlarıdır. Bu modeller, büyük miktarda metin verisi üzerinde eğitilir. Örnek olarak OpenAI'ın GPT serisi, Google'ın Gemini serisi ve Groq platformunun kullandığı LLaMA modelleri gösterilebilir. Temel yetenekleri arasında metin üretimi, çeviri, özetleme, kodlama ve dil analizi bulunur.",
                course_id=course.id
            )
            
            lesson2 = Lesson(
                title="2. Ünite: Prompt Engineering (İstem Mühendisliği)",
                content="Prompt Engineering, bir LLM'den istenilen çıktıyı en yüksek doğrulukla almak için girdi metnini (promp) optimize etme sanatıdır. İyi bir prompt belirgin bir rol tanımı, bağlam (context), girdi verisi ve çıktı biçimlendirmesi içerir. Örneğin: 'Bir öğretmen rolünü üstlen ve şu konuyu 10 yaşındaki bir çocuğun anlayacağı şekilde açıkla...' yapısı başarılı bir prompt örneğidir.",
                course_id=course.id
            )
            
            db.add(lesson1)
            db.add(lesson2)
            db.commit()
            print("Database seeding completed.")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
