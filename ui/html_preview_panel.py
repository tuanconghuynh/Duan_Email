# ui/html_preview_panel.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk
import re

try:
    from tkinterweb import HtmlFrame
    _HAS_WEB = True
except Exception:
    _HAS_WEB = False

from core.templating import render_text
from core.io_utils import read_recipients
from core.formatting import compute_ok, format_contact_deadline


def _nl_to_br_if_plain(html_text: str) -> str:
    """
    Nếu nội dung chưa có thẻ block phổ biến, chuyển newline -> <br>
    để preview xuống dòng như mong muốn.
    """
    if not html_text:
        return html_text
    if re.search(r"<\s*(p|br|ul|ol|li|table|tr|td|div|h[1-6])", html_text, flags=re.I):
        return html_text
    return html_text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>\n")


class HtmlPreviewPanel(ttk.Frame):
    """
    Panel preview HTML nhúng trong Tab.
    - HtmlFrame (nếu có tkinterweb) để render HTML thật (đậm/nhạt/highlight, ảnh, bảng…)
    - Fallback Text nếu thiếu tkinterweb (sẽ thấy mã HTML thô)
    API:
        update_raw(subject, body_html, to_addr="(test)")
        update_from_templates(subject_tpl, body_tpl, recipients_path=None, sample_index=0)
    """
    def __init__(self, master, height=260, **kwargs):
        super().__init__(master, **kwargs)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        caption = "Preview (HtmlFrame)" if _HAS_WEB else \
                  "Preview (cài 'pip install tkinterweb' để xem định dạng)"
        ttk.Label(self, text=caption).grid(row=0, column=0, sticky="w", padx=4, pady=(4,2))

        if _HAS_WEB:
            self.viewer = HtmlFrame(self, messages_enabled=False)
            self.viewer.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0,4))
        else:
            self.viewer = tk.Text(self, wrap="word", state="disabled", height=height)
            self.viewer.grid(row=1, column=0, sticky="nsew", padx=0, pady=(0,4))

        # header info (To, Subject)
        hdr = ttk.Frame(self); hdr.grid(row=2, column=0, sticky="ew", padx=4, pady=(0,6))
        hdr.columnconfigure(1, weight=1)
        ttk.Label(hdr, text="To:").grid(row=0, column=0, sticky="e")
        self.lbl_to = ttk.Label(hdr, text="")
        self.lbl_to.grid(row=0, column=1, sticky="w", padx=6)

        ttk.Label(hdr, text="Subject:").grid(row=1, column=0, sticky="e")
        self.lbl_subj = ttk.Label(hdr, text="", font=("Arial", 10, "bold"))
        self.lbl_subj.grid(row=1, column=1, sticky="w", padx=6)

    # ---- Public API ----
    def update_raw(self, subject: str, body_html: str, to_addr="(test)"):
        body_html = _nl_to_br_if_plain(body_html)
        self.lbl_to.configure(text=to_addr)
        self.lbl_subj.configure(text=subject)
        if _HAS_WEB:
            self.viewer.load_html(body_html)
        else:
            self.viewer.configure(state="normal")
            self.viewer.delete("1.0","end")
            self.viewer.insert("1.0", body_html)
            self.viewer.configure(state="disabled")

    def update_from_templates(self, subject_tpl: str, body_tpl: str,
                              recipients_path: str = None, sample_index: int = 0):
        subject = subject_tpl or ""
        body = body_tpl or ""
        to_addr = "(không có email)"

        if recipients_path:
            try:
                rows = read_recipients(recipients_path) or []
            except Exception as ex:
                self.update_raw(f"[Lỗi đọc recipients] {ex}", f"<pre>{ex}</pre>")
                return
            if rows:
                sample_index = max(0, min(sample_index, len(rows)-1))
                ctx = dict(rows[sample_index])

                # enrich như lúc gửi
                try:
                    ctx["ok"] = compute_ok(ctx)
                except Exception:
                    pass
                try:
                    if "contact_deadline" in ctx:
                        format_contact_deadline(ctx, "contact_deadline")
                    elif "ContactDeadline" in ctx:
                        format_contact_deadline(ctx, "ContactDeadline")
                except Exception:
                    pass

                try:
                    subject = render_text(subject_tpl, ctx).strip()
                except Exception as ex:
                    subject = f"[Lỗi render subject] {ex}"
                try:
                    body = render_text(body_tpl, ctx)
                except Exception as ex:
                    body = f"<pre style='color:#c00'>[Lỗi render body]\n{ex}</pre>"

                to_addr = ctx.get("Email") or ctx.get("email") or to_addr

        body = _nl_to_br_if_plain(body)
        self.update_raw(subject, body, to_addr=to_addr)
