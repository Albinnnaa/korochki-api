from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

# Попробуем подключить шрифт с кириллицей (DejaVuSans), если он есть в системе
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_NAME = "Helvetica"

if os.path.exists(FONT_PATH):
    pdfmetrics.registerFont(TTFont("ArialUnicode", FONT_PATH))
    FONT_NAME = "ArialUnicode"

def _base_pdf(filename, title, lines):
    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4

    c.setFont(FONT_NAME, 16)
    c.drawCentredString(width / 2, height - 25 * mm, title)

    c.setFont(FONT_NAME, 12)
    y = height - 45 * mm
    for line in lines:
        c.drawString(20 * mm, y, line)
        y -= 8 * mm

    c.save()
    return filename

def generate_contract(request):
    filename = f"static/docs/contract_{request.id}.pdf"
    os.makedirs("static/docs", exist_ok=True)
    lines = [
        f"Договор № {request.id}",
        f"Заявитель: {request.user.fio}",
        f"Курс: {request.course.name}",
        f"Дата начала обучения: {request.data_nach}",
        f"Способ оплаты: {request.payment.method}",
        "",
        "Подпись заявителя: ____________________",
        "Подпись исполнителя: ____________________",
    ]
    return _base_pdf(filename, "ДОГОВОР НА ОБУЧЕНИЕ", lines)

def generate_receipt(request):
    filename = f"static/docs/receipt_{request.id}.pdf"
    os.makedirs("static/docs", exist_ok=True)
    lines = [
        f"Квитанция № {request.id}",
        f"Плательщик: {request.user.fio}",
        f"Курс: {request.course.name}",
        f"Способ оплаты: {request.payment.method}",
        f"Дата: {request.data_nach}",
        "",
        "Сумма: ____________________",
        "Подпись: ____________________",
    ]
    return _base_pdf(filename, "КВИТАНЦИЯ ОБ ОПЛАТЕ", lines)

def generate_certificate(request):
    filename = f"static/docs/certificate_{request.id}.pdf"
    os.makedirs("static/docs", exist_ok=True)
    lines = [
        f"Сертификат № {request.id}",
        f"Выдан: {request.user.fio}",
        f"За прохождение курса: {request.course.name}",
        f"Дата завершения: {request.data_nach}",
        "",
        "Директор учебного центра: ____________________",
    ]
    return _base_pdf(filename, "СЕРТИФИКАТ", lines)