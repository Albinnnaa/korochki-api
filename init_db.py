from database import engine, SessionLocal, Base
import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if not db.query(models.Role).first():
    db.add_all([models.Role(id=1, name="user"), models.Role(id=2, name="employee")])
    db.commit()

if not db.query(models.Status).first():
    db.add_all([
        models.Status(id=1, name="Новая"),
        models.Status(id=2, name="Идёт обучение"),
        models.Status(id=3, name="Обучение завершено"),
    ])
    db.commit()

if not db.query(models.Payment).first():
    db.add_all([models.Payment(id=1, method="Наличными"), models.Payment(id=2, method="Переводом")])
    db.commit()

if not db.query(models.Course).first():
    db.add_all([
        models.Course(id=1, name="Основы алгоритмизации и программирования"),
        models.Course(id=2, name="Основы веб-дизайна"),
        models.Course(id=3, name="Основы проектирования баз данных"),
    ])
    db.commit()

db.close()
print("База данных создана.")
