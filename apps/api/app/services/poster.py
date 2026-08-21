from __future__ import annotations

import io

import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.core.config import get_settings
from app.models import Building, Elevator


def _qr_image(data: str) -> ImageReader:
    img = qrcode.make(data, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def build_building_poster_pdf(building: Building, elevators: list[Elevator]) -> bytes:
    """One page per elevator, meant to be printed and taped up inside that
    cabin: the building/elevator identity, a QR code straight to the portal's
    report form (pre-filled via ?id=), a second QR code to the Telegram bot
    (only if TELEGRAM_BOT_URL is configured), and the plain 4-digit code as a
    fallback for anyone who can't or won't scan."""
    settings = get_settings()
    buf = io.BytesIO()
    doc = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    qr_size = 55 * mm

    for elevator in elevators:
        report_url = f"{settings.portal_url}/report?id={elevator.code}"
        telegram_url = f"{settings.telegram_bot_url}?start={elevator.code}" if settings.telegram_bot_url else None

        doc.setFont("Helvetica-Bold", 22)
        doc.drawCentredString(width / 2, height - 35 * mm, "Report an elevator problem")

        doc.setFont("Helvetica", 13)
        doc.drawCentredString(width / 2, height - 47 * mm, building.name)
        doc.drawCentredString(width / 2, height - 54 * mm, building.address)
        doc.setFont("Helvetica-Bold", 15)
        doc.drawCentredString(width / 2, height - 66 * mm, elevator.label)

        y = height - 135 * mm
        if telegram_url:
            x1 = width / 2 - 70 * mm
            x2 = width / 2 + 15 * mm
            doc.drawImage(_qr_image(report_url), x1, y, qr_size, qr_size)
            doc.drawImage(_qr_image(telegram_url), x2, y, qr_size, qr_size)
            doc.setFont("Helvetica-Bold", 11)
            doc.drawCentredString(x1 + qr_size / 2, y - 8 * mm, "Scan to report online")
            doc.drawCentredString(x2 + qr_size / 2, y - 8 * mm, "Scan for the Telegram bot")
        else:
            x1 = width / 2 - qr_size / 2
            doc.drawImage(_qr_image(report_url), x1, y, qr_size, qr_size)
            doc.setFont("Helvetica-Bold", 11)
            doc.drawCentredString(width / 2, y - 8 * mm, "Scan to report online")

        fallback_lines = [f"Or go to {report_url}"]
        if telegram_url:
            fallback_lines.append(f"or {telegram_url}")
        fallback_lines.append("and enter this code:")

        doc.setFont("Helvetica", 10)
        line_y = y - 22 * mm
        for line in fallback_lines:
            doc.drawCentredString(width / 2, line_y, line)
            line_y -= 5.5 * mm

        doc.setFont("Helvetica-Bold", 26)
        doc.drawCentredString(width / 2, line_y - 6 * mm, elevator.code)

        doc.setFont("Helvetica", 8)
        doc.drawCentredString(width / 2, 15 * mm, "Emergencies are dispatched immediately — you do not need to wait.")

        doc.showPage()

    doc.save()
    return buf.getvalue()
