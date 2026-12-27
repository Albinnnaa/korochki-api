from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment
import os
import models
from sqlalchemy.orm import Session

def export_requests_to_excel(db: Session, filename="static/docs/requests.xlsx"):
    os.makedirs("static/docs", exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Заявки"

    headers = ["ID", "ФИО", "Курс", "Дата начала", "Оплата", "Статус"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    requests = db.query(models.Request).order_by(models.Request.id).all()
    for r in requests:
        ws.append([
            r.id,
            r.user.fio if r.user else "",
            r.course.name if r.course else "",
            r.data_nach,
            r.payment.method if r.payment else "",
            r.status.name if r.status else "",
        ])

    wb.save(filename)
    return filename

def export_courses_to_excel(db: Session, filename="static/docs/courses.xlsx"):
    os.makedirs("static/docs", exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Курсы"
    ws.append(["ID", "Название курса"])
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for c in db.query(models.Course).all():
        ws.append([c.id, c.name])
    wb.save(filename)
    return filename

def import_courses_from_excel(db: Session, filepath: str):
    wb = load_workbook(filepath)
    ws = wb.active
    added = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[1]:
            continue
        name = str(row[1]).strip()
        if name and not db.query(models.Course).filter(models.Course.name == name).first():
            db.add(models.Course(name=name))
            added += 1
    db.commit()
    return added

def import_users_from_excel(db: Session, filepath: str):
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    wb = load_workbook(filepath)
    ws = wb.active
    added = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[1]:
            continue
        login = str(row[1]).strip()
        password = str(row[2]).strip() if row[2] else "12345678"
        fio = str(row[3]).strip() if row[3] else "Без имени"
        phone = str(row[4]).strip() if row[4] else ""
        email = str(row[5]).strip() if row[5] else ""
        role_id = int(row[6]) if row[6] else 1

        if not db.query(models.User).filter(models.User.login == login).first():
            db.add(models.User(
                login=login,
                password=pwd_context.hash(password),
                fio=fio, phone=phone, email=email, role_id=role_id
            ))
            added += 1
    db.commit()
    return added