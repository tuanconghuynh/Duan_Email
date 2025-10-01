# core/mailer.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from email.utils import formataddr
from pathlib import Path
from typing import List, Optional


def connect_smtp(
    host: str,
    port: int,
    user: str,
    password: str,
    security: str = "SSL",  # "SSL"(465) | "STARTTLS"(587) | "PLAIN"
):
    """
    Tạo kết nối SMTP theo kiểu bảo mật.
    - SSL: SMTP_SSL (thường 465)
    - STARTTLS: SMTP thường rồi nâng cấp TLS (thường 587)
    - PLAIN: SMTP thường, không TLS (chỉ dùng khi máy chủ cho phép)
    """
    sec = (security or "SSL").upper()
    if sec == "SSL":
        smtp = smtplib.SMTP_SSL(host, int(port), context=ssl.create_default_context(), timeout=60)
    else:
        smtp = smtplib.SMTP(host, int(port), timeout=60)
        if sec == "STARTTLS":
            smtp.starttls(context=ssl.create_default_context())
    if user:
        smtp.login(user, password)
    return smtp


def send_one(
    smtp,
    *,
    from_addr: str,
    subject: str,
    html: str,
    to_addrs: List[str],
    attachments: Optional[List[str]] = None,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None,
    from_name: Optional[str] = None,
    reply_to: Optional[str] = None,
):
    """
    Gửi 1 email HTML (To/Cc/Bcc, From name, Reply-To, đính kèm).
    """
    msg = MIMEMultipart("alternative")
    msg["From"] = formataddr((from_name or "", from_addr))
    msg["To"] = ", ".join(to_addrs)
    if cc:
        msg["Cc"] = ", ".join(cc)
    if reply_to:
        msg["Reply-To"] = reply_to
    msg["Subject"] = subject

    # body HTML
    msg.attach(MIMEText(html, "html", "utf-8"))

    # attachments
    for f in attachments or []:
        p = Path(f)
        if not p.exists():
            continue
        with p.open("rb") as fh:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(fh.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{p.name}"')
        msg.attach(part)

    all_rcpts = list(to_addrs) + (cc or []) + (bcc or [])
    smtp.sendmail(from_addr, all_rcpts, msg.as_string())
