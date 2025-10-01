#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bulk Mailer CLI
- Đọc recipients.xlsx/csv (VN encodings)
- Subject/Body Jinja2 (file hoặc default)
- Tự format contact_deadline -> dd/MM/yyyy
- Tính cờ 'ok' (đủ điều kiện) từ cột is_graduated/qualified hoặc status
- FROM_NAME + FROM_EMAIL
- Đính kèm: chung/riêng
- Dry-run
Cách chạy:
  py -m pip install pandas openpyxl jinja2 python-dotenv
  # (SMTP: tạo .env hoặc truyền qua biến môi trường)
  py bulk_mailer.py --recipients recipients.xlsx --dry-run
"""

import os, time, argparse
from pathlib import Path

from core.io_utils import read_recipients
from core.templating import render_text
from core.formatting import compute_ok, format_contact_deadline
from core.mailer import connect_smtp, send_one
from dotenv import load_dotenv

load_dotenv()

DEFAULT_SUBJECT = "KẾT QUẢ XÉT TỐT NGHIỆP ĐỢT THÁNG {{ exam_month }} NĂM {{ exam_year }} — {{ name }}"
DEFAULT_BODY = (
    "<h3 style=\"text-align:center\">KẾT QUẢ XÉT TỐT NGHIỆP ĐỢT THÁNG {{ exam_month }} NĂM {{ exam_year }}</h3>"
    "<p><strong>{{ name }}</strong> (MSSV: {{ student_id }})</p>"
    "{% if ok %}"
    "<p><b>SINH VIÊN ĐÃ ĐỦ ĐIỀU KIỆN TỐT NGHIỆP</b></p>"
    "<p>Số tín chỉ tích lũy: ({{ total_credits }}/{{ required_credits }})</p>"
    "<p>Trung bình tích lũy hệ 4.00: ({{ gpa4 }} / {{ gpa4_max or '4.00' }})</p>"
    "{% else %}"
    "<p><b>SINH VIÊN KHÔNG ĐỦ ĐIỀU KIỆN TỐT NGHIỆP</b></p>"
    "{% if tuition_due|string|lower in ['true','1','x','yes'] %}"
    "<p style=\"color:#b00020\"><b>Chưa hoàn thành học phí.</b></p>"
    "<p style=\"text-transform:uppercase\">HỌC VIÊN VUI LÒNG TRUY CẬP VÀO HỆ THỐNG TRANG HỌC VIÊN ĐỂ KIỂM TRA VÀ HOÀN THÀNH HỌC PHÍ"
    "{% if tuition_portal %} — <a href=\"{{ tuition_portal }}\">MỞ TRANG</a>{% endif %}</p>"
    "{% endif %}"
    "{% if missing_docs %}<p><b>Hồ sơ còn thiếu:</b></p><ul>{% for d in (missing_docs or '')|replace('|',';')|split(';') %}{% if d.strip() %}<li>{{ d.strip() }}</li>{% endif %}{% endfor %}</ul>{% endif %}"
    "{% if failed_courses %}<p><b>Môn học chưa đạt:</b></p><ul>{% for c in (failed_courses or '')|replace('|',';')|split(';') %}{% if c.strip() %}<li>{{ c.strip() }}</li>{% endif %}{% endfor %}</ul>{% endif %}"
    "{% endif %}"
    "{% if supplement_link %}<p><b>Link bổ sung hồ sơ qua:</b> <a href=\"{{ supplement_link }}\">{{ supplement_link }}</a></p>{% endif %}"
    "{% if contact_dept or contact_deadline or contact_email %}"
    "<p><b>Lưu ý:</b> Nếu có thắc mắc, vui lòng phản hồi cho {{ contact_dept }} đến hết ngày {{ contact_deadline }} qua email: {{ contact_email }}.</p>"
    "<p><i>Cấu trúc email:</i> Mã số sinh viên; Họ tên; Lớp; Số điện thoại; Nội dung thắc mắc.</p>"
    "{% endif %}"
)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipients", required=True, help="Path tới recipients.xlsx/csv")
    ap.add_argument("--subject", help="Path subject.txt (tuỳ chọn)")
    ap.add_argument("--body", help="Path body.html (tuỳ chọn)")
    ap.add_argument("--attach-dir", help="Thư mục đính kèm chung (tuỳ chọn)")
    ap.add_argument("--dry-run", action="store_true", help="In thử, không gửi thật")
    args = ap.parse_args()

    rows = read_recipients(Path(args.recipients))

    subject_tpl = DEFAULT_SUBJECT
    if args.subject and Path(args.subject).exists():
        subject_tpl = Path(args.subject).read_text(encoding="utf-8")

    body_tpl = DEFAULT_BODY
    if args.body and Path(args.body).exists():
        body_tpl = Path(args.body).read_text(encoding="utf-8")

    # SMTP từ .env hoặc ENV
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
    SMTP_USER = os.getenv("SMTP_USER", os.getenv("FROM_EMAIL", ""))
    SMTP_PASS = os.getenv("SMTP_PASS", "")
    FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER)
    FROM_NAME  = os.getenv("FROM_NAME", "Phòng Đào tạo")
    SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "auto")

    server = None if args.dry_run else connect_smtp(SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, use_ssl=SMTP_USE_SSL, timeout=25, debug=0)

    total = len(rows)
    for i, row in enumerate(rows, start=1):
        try:
            # NaN-safe
            ctx = {k:(v if v==v else "") for k,v in row.items()}
            # Chuẩn hoá & tính 'ok'
            format_contact_deadline(ctx)
            ctx["ok"] = compute_ok(ctx)

            subject = render_text(subject_tpl, ctx).strip()
            html    = render_text(body_tpl, ctx)
            text    = html  # nếu cần plain text riêng, tuỳ chỉnh chỗ này

            to_addr = (str(ctx.get("email") or ctx.get("Email") or "")).strip()
            if not to_addr:
                raise ValueError("Thiếu email")

            # attachments
            atts = []
            att = (str(ctx.get("attachment") or ctx.get("Attachment") or "")).strip()
            if att: atts.append(att)
            if args.attach_dir:
                d = Path(args.attach_dir)
                if d.is_dir():
                    for fn in os.listdir(d):
                        atts.append(str(d / fn))

            if args.dry_run:
                print(f"[DRY] {i}/{total} -> {to_addr} | {subject}")
            else:
                from_disp = f"{FROM_NAME} <{FROM_EMAIL}>" if FROM_NAME else FROM_EMAIL
                send_one(server, from_disp, to_addr, subject, html, text, atts)
                print(f"[OK] {i}/{total} -> {to_addr}")
            time.sleep(0.25)
        except Exception as e:
            print(f"[FAIL] {i} -> {row.get('email') or row.get('Email')}: {e}")

    if server:
        try: server.quit()
        except: pass

if __name__ == "__main__":
    main()
