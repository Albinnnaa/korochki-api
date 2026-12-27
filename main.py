from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from passlib.context import CryptContext
from pydantic import BaseModel
from database import SessionLocal
import models
from fastapi.responses import FileResponse
from fastapi import UploadFile, File
import os
import shutil
import pdf_utils
import excel_utils
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="secret-key-change-me")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory="static"), name="static")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(request: Request, db: Session):
    uid = request.session.get("user_id")
    if not uid:
        return None
    return db.query(models.User).filter(models.User.id == uid).first()

class RegisterIn(BaseModel):
    login: str
    password: str
    confirm_password: str
    fio: str
    phone: str
    email: str

class LoginIn(BaseModel):
    login: str
    password: str

class RequestIn(BaseModel):
    course_id: int
    payment_id: int
    data_nach: str

class StatusIn(BaseModel):
    status_id: int

class ReviewIn(BaseModel):
    comment: str
    stars: int = 5

@app.get("/")
def root():
    return FileResponse("static/index.html")

@app.post("/api/register")
def api_register(data: RegisterIn, db: Session = Depends(get_db)):
    if data.password != data.confirm_password:
        raise HTTPException(status_code=400, detail="Пароли не совпадают")
    if db.query(models.User).filter(models.User.login == data.login).first():
        raise HTTPException(status_code=400, detail="Логин уже занят")
    user = models.User(
        login=data.login,
        password=pwd_context.hash(data.password),
        fio=data.fio, phone=data.phone, email=data.email, role_id=1
    )
    db.add(user)
    db.commit()
    return {"message": "ok"}

@app.post("/api/login")
def api_login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.login == data.login).first()
    if not user or not pwd_context.verify(data.password, user.password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    request.session["user_id"] = user.id
    return {"message": "ok", "role": user.role_id}

@app.get("/api/logout")
def api_logout(request: Request):
    request.session.clear()
    return {"message": "ok"}

@app.get("/api/me")
def api_me(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return JSONResponse({"user": None})
    return {"user": {"id": user.id, "login": user.login, "fio": user.fio, "role_id": user.role_id}}

@app.get("/api/courses")
def api_courses(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name} for c in db.query(models.Course).all()]

@app.get("/api/payments")
def api_payments(db: Session = Depends(get_db)):
    return [{"id": p.id, "method": p.method} for p in db.query(models.Payment).all()]

@app.get("/api/statuses")
def api_statuses(db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name} for s in db.query(models.Status).all()]

@app.get("/api/requests")
def api_requests(
    request: Request,
    status_id: int = 0,
    page: int = 1,
    limit: int = 3,
    db: Session = Depends(get_db)
):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")

    q = db.query(models.Request)
    if user.role_id != 2:
        q = q.filter(models.Request.user_id == user.id)
    if status_id > 0:
        q = q.filter(models.Request.status_id == status_id)

    total = q.count()
    total_pages = max(1, (total + limit - 1) // limit)
    page = max(1, min(page, total_pages))

    reqs = q.order_by(models.Request.id.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        "items": [{
            "id": r.id,
            "course": r.course.name if r.course else None,
            "status_id": r.status_id,
            "status": r.status.name if r.status else None,
            "payment": r.payment.method if r.payment else None,
            "data_nach": r.data_nach,
            "user": r.user.fio if r.user else None,
            "review": {"comment": r.review.comment, "stars": r.review.stars} if r.review else None
        } for r in reqs],
        "page": page,
        "total_pages": total_pages,
        "total": total
    }

@app.post("/api/requests")
def api_create_request(data: RequestIn, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    if user.role_id == 2:
        raise HTTPException(status_code=403, detail="Администратор не может создавать заявки")
    req = models.Request(
        course_id=data.course_id,
        payment_id=data.payment_id,
        data_nach=data.data_nach,
        status_id=1,
        user_id=user.id
    )
    db.add(req)
    db.commit()
    return {"id": req.id}

@app.post("/api/requests/{req_id}/review")
def api_review(req_id: int, data: ReviewIn, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    req = db.query(models.Request).filter(
        models.Request.id == req_id,
        models.Request.user_id == user.id
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if req.status_id != 3:
        raise HTTPException(status_code=400, detail="Отзыв можно оставить только после завершения курса")
    if req.review_id:
        review = db.query(models.Review).get(req.review_id)
        review.comment = data.comment
        review.stars = data.stars
    else:
        review = models.Review(comment=data.comment, stars=data.stars)
        db.add(review)
        db.commit()
        req.review_id = review.id
    db.commit()
    return {"message": "ok"}

@app.put("/api/requests/{req_id}/status")
def api_update_status(req_id: int, data: StatusIn, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user or user.role_id != 2:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    req.status_id = data.status_id
    db.commit()
    return {"message": "ok"}
    # ---------- PDF-документы ----------
@app.get("/api/requests/{req_id}/contract")
def api_contract(req_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if user.role_id != 2 and req.user_id != user.id:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    filename = pdf_utils.generate_contract(req)
    return FileResponse(filename, filename=f"contract_{req.id}.pdf", media_type="application/pdf")

@app.get("/api/requests/{req_id}/receipt")
def api_receipt(req_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if user.role_id != 2 and req.user_id != user.id:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    filename = pdf_utils.generate_receipt(req)
    return FileResponse(filename, filename=f"receipt_{req.id}.pdf", media_type="application/pdf")

@app.get("/api/requests/{req_id}/certificate")
def api_certificate(req_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if req.status_id != 3:
        raise HTTPException(status_code=400, detail="Сертификат доступен только после завершения курса")
    filename = pdf_utils.generate_certificate(req)
    return FileResponse(filename, filename=f"certificate_{req.id}.pdf", media_type="application/pdf")

# ---------- Excel-экспорт ----------
@app.get("/api/export/requests")
def api_export_requests(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user or user.role_id != 2:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    filename = excel_utils.export_requests_to_excel(db)
    return FileResponse(filename, filename="requests.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.get("/api/export/courses")
def api_export_courses(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user or user.role_id != 2:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    filename = excel_utils.export_courses_to_excel(db)
    return FileResponse(filename, filename="courses.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ---------- Excel-импорт ----------
@app.post("/api/import/courses")
def api_import_courses(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user or user.role_id != 2:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    temp_path = f"static/docs/upload_{file.filename}"
    os.makedirs("static/docs", exist_ok=True)
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    added = excel_utils.import_courses_from_excel(db, temp_path)
    return {"message": f"Добавлено курсов: {added}"}

@app.post("/api/import/users")
def api_import_users(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user or user.role_id != 2:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    temp_path = f"static/docs/upload_{file.filename}"
    os.makedirs("static/docs", exist_ok=True)
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    added = excel_utils.import_users_from_excel(db, temp_path)
    return {"message": f"Добавлено пользователей: {added}"}