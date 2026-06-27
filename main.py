import os
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, EmailStr

from database import get_db, init_db, hash_password, verify_password
import models
from ai_service import AIService

app = FastAPI(title="AI-Supported LMS API", version="1.0.0")

# Enable CORS for frontend compatibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()

# --- Pydantic Schemas ---
class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str = "student"  # 'student' or 'admin'

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    
    class Config:
        orm_mode = True

class CourseCreate(BaseModel):
    title: str
    description: Optional[str] = None
    instructor_id: int

class CourseResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    instructor_id: int
    
    class Config:
        orm_mode = True

class LessonCreate(BaseModel):
    title: str
    content: Optional[str] = None

class LessonResponse(BaseModel):
    id: int
    title: str
    content: Optional[str]
    course_id: int
    
    class Config:
        orm_mode = True

class SummarizeRequest(BaseModel):
    text: str
    provider: str = "gemini"
    api_key: Optional[str] = None

class SummarizeResponse(BaseModel):
    summary: str

class AnalyzeRequest(BaseModel):
    text: str
    provider: str = "gemini"
    api_key: Optional[str] = None
    student_id: Optional[int] = None
    lesson_id: Optional[int] = None

class AnalyzeResponse(BaseModel):
    analysis: str

class AnalysisHistoryResponse(BaseModel):
    id: int
    student_id: int
    lesson_id: Optional[int]
    input_text: str
    analysis_result: str
    analysis_type: str
    created_at: str
    
    class Config:
        orm_mode = True

# --- API Endpoints ---

# Auth Endpoints
@app.post("/api/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    # Check if username or email exists
    db_user_username = db.query(models.User).filter(models.User.username == user_data.username).first()
    if db_user_username:
        raise HTTPException(status_code=400, detail="Bu kullanıcı adı zaten alınmış.")
        
    db_user_email = db.query(models.User).filter(models.User.email == user_data.email).first()
    if db_user_email:
        raise HTTPException(status_code=400, detail="Bu e-posta adresi zaten kullanımda.")
        
    # Validate role
    role = user_data.role.lower()
    if role not in ["student", "admin"]:
        role = "student"
        
    new_user = models.User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/api/auth/login", response_model=UserResponse)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == login_data.username).first()
    if not db_user or not verify_password(login_data.password, db_user.hashed_password):
        raise HTTPException(status_code=400, detail="Kullanıcı adı veya şifre hatalı.")
    return db_user


# Course Endpoints
@app.get("/api/courses/", response_model=List[CourseResponse])
def get_courses(db: Session = Depends(get_db)):
    return db.query(models.Course).all()

@app.post("/api/courses/", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(course_data: CourseCreate, db: Session = Depends(get_db)):
    # Verify instructor exists and is admin
    instructor = db.query(models.User).filter(models.User.id == course_data.instructor_id).first()
    if not instructor or instructor.role != "admin":
        raise HTTPException(status_code=403, detail="Yalnızca öğretmenler kurs oluşturabilir.")
        
    new_course = models.Course(
        title=course_data.title,
        description=course_data.description,
        instructor_id=course_data.instructor_id
    )
    db.add(new_course)
    db.commit()
    db.refresh(new_course)
    return new_course

@app.get("/api/courses/{course_id}/lessons", response_model=List[LessonResponse])
def get_lessons(course_id: int, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs bulunamadı.")
    return course.lessons

@app.post("/api/courses/{course_id}/lessons", response_model=LessonResponse, status_code=status.HTTP_201_CREATED)
def create_lesson(course_id: int, lesson_data: LessonCreate, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs bulunamadı.")
        
    new_lesson = models.Lesson(
        title=lesson_data.title,
        content=lesson_data.content,
        course_id=course_id
    )
    db.add(new_lesson)
    db.commit()
    db.refresh(new_lesson)
    return new_lesson

@app.post("/api/courses/{course_id}/enroll")
def enroll_course(course_id: int, student_id: int, db: Session = Depends(get_db)):
    # Check if student and course exist
    student = db.query(models.User).filter(models.User.id == student_id).first()
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    
    if not student:
        raise HTTPException(status_code=404, detail="Öğrenci bulunamadı.")
    if not course:
        raise HTTPException(status_code=404, detail="Kurs bulunamadı.")
        
    # Check if already enrolled
    existing = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == student_id,
        models.Enrollment.course_id == course_id
    ).first()
    
    if existing:
        return {"message": "Zaten kayıtlısınız.", "enrolled": True}
        
    enrollment = models.Enrollment(student_id=student_id, course_id=course_id)
    db.add(enrollment)
    db.commit()
    return {"message": "Kursa başarıyla kayıt olundu.", "enrolled": True}

@app.get("/api/courses/{course_id}/is_enrolled")
def is_enrolled(course_id: int, student_id: int, db: Session = Depends(get_db)):
    existing = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == student_id,
        models.Enrollment.course_id == course_id
    ).first()
    return {"enrolled": existing is not None}


# AI Services Endpoints
@app.post("/api/ai/summarize", response_model=SummarizeResponse)
def summarize_text(req: SummarizeRequest):
    result = AIService.summarize(text=req.text, provider=req.provider, api_key=req.api_key)
    return {"summary": result}

@app.post("/api/ai/analyze", response_model=AnalyzeResponse)
def analyze_student_text(req: AnalyzeRequest, db: Session = Depends(get_db)):
    result = AIService.analyze_text(text=req.text, provider=req.provider, api_key=req.api_key)
    
    # Save the analysis history if student_id is provided
    if req.student_id:
        try:
            analysis_rec = models.AIAnalysis(
                student_id=req.student_id,
                lesson_id=req.lesson_id,
                input_text=req.text,
                analysis_result=result,
                analysis_type="text-analysis"
            )
            db.add(analysis_rec)
            db.commit()
        except Exception as e:
            print(f"Error saving analysis log: {e}")
            db.rollback()
            
    return {"analysis": result}

@app.get("/api/ai/history/{student_id}")
def get_student_history(student_id: int, db: Session = Depends(get_db)):
    history = db.query(models.AIAnalysis).filter(
        models.AIAnalysis.student_id == student_id
    ).order_by(models.AIAnalysis.created_at.desc()).all()
    
    results = []
    for item in history:
        # Resolve lesson name if linked
        lesson_title = "Genel Yazı Analizi"
        if item.lesson_id:
            lesson = db.query(models.Lesson).filter(models.Lesson.id == item.lesson_id).first()
            if lesson:
                lesson_title = lesson.title
                
        results.append({
            "id": item.id,
            "student_id": item.student_id,
            "lesson_title": lesson_title,
            "input_text": item.input_text,
            "analysis_result": item.analysis_result,
            "analysis_type": item.analysis_type,
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return results
