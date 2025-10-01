# ui/tab_f3_invite_lecturers.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from tkinter import filedialog, messagebox
from typing import List
try:
    import customtkinter as ctk
except Exception:
    import tkinter as ctk

from core.sender_worker import SendWorker
from core.io_utils import export_excel_template_by_tab, read_recipients
from ui.merge_field_picker import MergeFieldPicker
from ui.recipients_table import RecipientsTable

F3_SAMPLE_SUBJECT = "[V.HT-PTĐT] THƯ MỜI GIẢNG HỌC KỲ {{ Semester }} NĂM HỌC {{ SchoolYear }}"
F3_SAMPLE_BODY = """\
Kính gửi Quý Thầy/Cô {{ NameTeacher }},<br>
Trước tiên, {{ Department }} (Viện) - {{ SchoolName }} chân thành cảm ơn Quý Thầy/Cô đã nhận lời tham gia hợp tác và hỗ trợ thực hiện công tác giảng dạy với Viện vào học kỳ {{ Semester }} năm học {{ SchoolYear }}.<br>
Trong học kỳ mới, đối với các lớp mà Quý Thầy/Cô đã nhận thời khóa biểu giảng dạy và trong thời gian sau này khi tham gia giảng dạy, Quý Thầy/Cô vui lòng thực hiện đúng các quy định của Nhà trường, đặc biệt là về thời gian giảng dạy và công tác vắng bù (kể cả đột xuất). Trường hợp báo Vắng/Bù, Thầy/Cô vui lòng điền thông tin trên form link:<a href="{{ FormReport }}">{{ FormReport }}</a>
(đăng ký trước 02 ngày / vắng gấp: liên hệ cho thư ký).<br>
{{ abbreviation }} xin gửi đến Quý Thầy/Cô thông tin mời giảng các học phần <b>(Chi tiết Quý Thầy/Cô vui lòng xem file đính kèm bên dưới)</b>.<br>
Để chuẩn bị tốt cho công tác giảng dạy ở học kỳ mới cũng như theo chỉ đạo từ Ban Giám Hiệu, {{ abbreviation }} xin trân trọng kính mời quý Thầy/Cô tham dự buổi gặp mặt giảng viên đầu học kỳ, thông tin chi tiết như sau:
<ul style="margin: 0; padding-left: 20px;">
<li><b>Chủ trì cuộc họp: PGS. TS. Nguyễn Thanh Phương – Phó Hiệu trưởng Nhà trường</b></li>
<li><b>Thời gian:</b> {{ MeetingTime }} ngày {{ MeetingDate }}</li>
<li><b>Link meet:</b> <a href="{{ MeetLink }}">{{ MeetLink }}</a></li>
</ul>
<b>Quý Thầy/Cô vui lòng phản hồi <a href="{{ FormConfirm }}" target="_blank"><span style="color:#0000ff"><span style="background-color:#ffff00">Tại đây</span></span></a> để Viện biết thư đã đến tay người nhận.<br></b>
{{ abbreviation }} luôn có nhân viên trực vào các ngày học để hỗ trợ Quý Thầy/Cô (kể cả thứ 7 và chủ nhật). Khi cần hỗ trợ, Quý Thầy/Cô vui lòng liên hệ với:
<ul style="margin: 0; padding-left: 20px;">
<li>Hotline {{ abbreviation }}: (028) 6686 6465</li>
<li>Cô Lâm Trần Minh Hạnh – SĐT: 085 495 1837 – Email: ltm.hanh@hutech.edu.vn</li>
<li>Cô Nguyễn Trần Ngọc Trâm – SĐT: 076 899 3004 – Email: ntn.tram@hutech.edu.vn</li>
</ul>
Kính chúc Quý Thầy/Cô thật nhiều sức khỏe.<br>
Viện xin chân thành cảm ơn!<br>
--<br>
Trân trọng./.<br>
{% if AttachFiles %}
<b>Tệp đính kèm:</b><br>
{% for f in AttachFiles.split(';') %}
- {{ f.strip().split('/')[-1].split('\\')[-1] }}<br>
{% endfor %}
<br>
{% endif %}
"""


class TabF3InviteLecturers(ctk.CTkFrame):
    """
    F3: Mời giảng viên
    - Chọn Excel + NẠP DANH SÁCH (bảng preview)
    - Subject/Body + WYSIWYG
    - Picker biến từ Excel
    - Map cột To/CC/BCC + CC/BCC tĩnh
    - Đính kèm CHUNG (cho tất cả) + Đính kèm RIÊNG mỗi người qua cột AttachFiles
    - Gửi / Tạm dừng / Hủy + Nhật ký
    - Tạo Excel mẫu (F3) -> lưu Template_Excel/ và hiện thông báo
    """
    def __init__(self, master):
        super().__init__(master)
        self._worker = None
        self._paused = False
        self._attachments: List[str] = []   # đính kèm CHUNG qua UI
        self._rows = []
        self._headers = []
        self._build()

    def _build(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        outer = ctk.CTkScrollableFrame(self)
        outer.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # Top bar
        top = ctk.CTkFrame(outer); top.pack(fill="x", pady=(0,8))
        ctk.CTkButton(top, text="Tạo file Excel mẫu (F3)",
                      command=self._on_make_template_f3).pack(side="left", padx=6)
        ctk.CTkButton(top, text="Điền nội dung mẫu", command=self._fill_sample).pack(side="left", padx=6)
        ctk.CTkButton(top, text="Soạn thảo WYSIWYG", command=self._open_wysiwyg).pack(side="left", padx=6)

        # SMTP
        smtp = ctk.CTkFrame(outer); smtp.pack(fill="x", pady=(0,8))
        ctk.CTkLabel(smtp, text="SMTP Host").grid(row=0, column=0, padx=6, pady=4, sticky="e")
        ctk.CTkLabel(smtp, text="Port").grid(row=0, column=2, padx=6, pady=4, sticky="e")
        ctk.CTkLabel(smtp, text="Bảo mật").grid(row=0, column=4, padx=6, pady=4, sticky="e")

        ctk.CTkLabel(smtp, text="SMTP User").grid(row=1, column=0, padx=6, pady=4, sticky="e")
        ctk.CTkLabel(smtp, text="Password").grid(row=1, column=2, padx=6, pady=4, sticky="e")

        ctk.CTkLabel(smtp, text="From name").grid(row=2, column=0, padx=6, pady=4, sticky="e")
        ctk.CTkLabel(smtp, text="From email").grid(row=2, column=2, padx=6, pady=4, sticky="e")
        ctk.CTkLabel(smtp, text="Reply-To").grid(row=2, column=4, padx=6, pady=4, sticky="e")

        self.entry_smtp_host = ctk.CTkEntry(smtp, width=220)
        self.entry_smtp_port = ctk.CTkEntry(smtp, width=80)
        self.var_security = ctk.StringVar(value="SSL")
        self.opt_security = ctk.CTkOptionMenu(smtp, values=["SSL","STARTTLS","PLAIN"], variable=self.var_security)

        self.entry_smtp_user = ctk.CTkEntry(smtp, width=220)
        self.entry_smtp_pass = ctk.CTkEntry(smtp, show="•", width=220)

        self.entry_from_name = ctk.CTkEntry(smtp, width=220, placeholder_text="Viện Hợp tác & Phát triển Đào tạo")
        self.entry_from_addr = ctk.CTkEntry(smtp, width=220, placeholder_text="from@domain.edu.vn (bỏ trống = dùng SMTP user)")
        self.entry_reply_to  = ctk.CTkEntry(smtp, width=220, placeholder_text="reply@domain.edu.vn")

        # defaults
        self.entry_smtp_host.insert(0, os.getenv("SMTP_HOST","smtp.gmail.com"))
        self.entry_smtp_port.insert(0, os.getenv("SMTP_PORT","465"))  # mặc định 465
        self.entry_smtp_user.insert(0, os.getenv("SMTP_USER","@gmail.com"))
        self.entry_smtp_pass.insert(0, os.getenv("SMTP_PASS",""))
        self.entry_from_name.insert(0, "Viện Hợp tác & Phát triển Đào tạo")

        # grid
        self.entry_smtp_host.grid(row=0, column=1, padx=6, pady=4, sticky="w")
        self.entry_smtp_port.grid(row=0, column=3, padx=6, pady=4, sticky="w")
        self.opt_security.grid(row=0, column=5, padx=6, pady=4, sticky="w")

        self.entry_smtp_user.grid(row=1, column=1, padx=6, pady=4, sticky="w")
        self.entry_smtp_pass.grid(row=1, column=3, padx=6, pady=4, sticky="w")

        self.entry_from_name.grid(row=2, column=1, padx=6, pady=4, sticky="w")
        self.entry_from_addr.grid(row=2, column=3, padx=6, pady=4, sticky="w")
        self.entry_reply_to.grid(row=2, column=5, padx=6, pady=4, sticky="w")

        for col in range(6): smtp.grid_columnconfigure(col, weight=1)

        # File + Nạp danh sách
        filefrm = ctk.CTkFrame(outer); filefrm.pack(fill="x", pady=(0,8))
        ctk.CTkLabel(filefrm, text="File Excel người nhận").grid(row=0, column=0, padx=6, pady=4, sticky="e")
        self.entry_excel = ctk.CTkEntry(filefrm); self.entry_excel.grid(row=0, column=1, padx=6, pady=4, sticky="ew")
        ctk.CTkButton(filefrm, text="Chọn…", command=self._pick_excel).grid(row=0, column=2, padx=6, pady=4)
        ctk.CTkButton(filefrm, text="Nạp danh sách", command=self._load_list).grid(row=0, column=3, padx=6, pady=4)

        ctk.CTkLabel(filefrm, text="Đính kèm CHUNG").grid(row=1, column=0, padx=6, pady=4, sticky="e")
        self.entry_attach = ctk.CTkEntry(filefrm); self.entry_attach.grid(row=1, column=1, padx=6, pady=4, sticky="ew")
        ctk.CTkButton(filefrm, text="Thêm…", command=self._add_attach).grid(row=1, column=2, padx=6, pady=4)
        filefrm.grid_columnconfigure(1, weight=1)

        tip = ctk.CTkLabel(filefrm,
            text="Gợi ý: Nếu cần đính kèm RIÊNG cho từng giảng viên, thêm cột AttachFiles trong Excel (nhiều file cách nhau ';').",
            wraplength=820, justify="left")
        tip.grid(row=2, column=0, columnspan=4, padx=6, pady=(0,6), sticky="w")

        # Bảng preview danh sách
        list_panel = ctk.CTkFrame(outer); list_panel.pack(fill="both", expand=False, pady=(0,8))
        ctk.CTkLabel(list_panel, text="Danh sách (xem nhanh):").pack(anchor="w", padx=6, pady=(6,2))
        self.table = RecipientsTable(list_panel, max_rows=100)
        self.table.pack(fill="x", padx=6, pady=(0,6))

        # Subject/Body + merge picker
        form = ctk.CTkFrame(outer); form.pack(fill="both", expand=True)
        left = ctk.CTkFrame(form); left.grid(row=0, column=0, sticky="nsew", padx=(0,6))
        left.grid_columnconfigure(1, weight=1); left.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(left, text="Tiêu đề").grid(row=0, column=0, padx=6, pady=6, sticky="w")
        self.entry_subject = ctk.CTkEntry(left); self.entry_subject.grid(row=0, column=1, padx=6, pady=6, sticky="ew")

        ctk.CTkLabel(left, text="Nội dung (HTML/Jinja2)").grid(row=1, column=0, padx=6, pady=6, sticky="nw")
        self.txt_body = ctk.CTkTextbox(left, height=240); self.txt_body.grid(row=1, column=1, padx=6, pady=6, sticky="nsew")

        ctk.CTkLabel(left, text="CC (cố định, , hoặc ;)").grid(row=2, column=0, padx=6, pady=6, sticky="w")
        self.entry_cc_static = ctk.CTkEntry(left, placeholder_text="vd: a@x.com, b@y.com")
        self.entry_cc_static.grid(row=2, column=1, padx=6, pady=6, sticky="ew")

        ctk.CTkLabel(left, text="BCC (cố định, , hoặc ;)").grid(row=3, column=0, padx=6, pady=6, sticky="w")
        self.entry_bcc_static = ctk.CTkEntry(left, placeholder_text="vd: c@z.com")
        self.entry_bcc_static.grid(row=3, column=1, padx=6, pady=6, sticky="ew")

        mapf = ctk.CTkFrame(left); mapf.grid(row=4, column=0, columnspan=2, sticky="ew", padx=6, pady=(6,0))
        ctk.CTkLabel(mapf, text="Cột To").grid(row=0, column=0, padx=4, pady=4, sticky="e")
        ctk.CTkLabel(mapf, text="Cột CC").grid(row=0, column=2, padx=4, pady=4, sticky="e")
        ctk.CTkLabel(mapf, text="Cột BCC").grid(row=0, column=4, padx=4, pady=4, sticky="e")
        self.var_to_col  = ctk.StringVar(value="")
        self.var_cc_col  = ctk.StringVar(value="")
        self.var_bcc_col = ctk.StringVar(value="")
        self.opt_to  = ctk.CTkOptionMenu(mapf, values=[""], variable=self.var_to_col)
        self.opt_cc  = ctk.CTkOptionMenu(mapf, values=[""], variable=self.var_cc_col)
        self.opt_bcc = ctk.CTkOptionMenu(mapf, values=[""], variable=self.var_bcc_col)
        self.opt_to.grid(row=0, column=1, padx=4, pady=4, sticky="ew")
        self.opt_cc.grid(row=0, column=3, padx=4, pady=4, sticky="ew")
        self.opt_bcc.grid(row=0, column=5, padx=4, pady=4, sticky="ew")
        for c in (1,3,5): mapf.grid_columnconfigure(c, weight=1)

        right = ctk.CTkFrame(form); right.grid(row=0, column=1, sticky="nsw")
        inner = ctk.CTkFrame(right); inner.pack(fill="y", padx=4, pady=4)
        self.picker = MergeFieldPicker(inner, insert_to_subject=self.entry_subject, insert_to_body=self.txt_body)
        self.picker.pack(fill="both", expand=False)
        ctk.CTkButton(inner, text="Nạp cột từ Excel", command=self._reload_headers_into_picker).pack(fill="x", pady=(6,0))

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=0)

        # Buttons
        btnbar = ctk.CTkFrame(outer); btnbar.pack(fill="x", pady=(6,4))
        self.btn_send    = ctk.CTkButton(btnbar, text="Gửi email", command=self._start_send)
        self.btn_pause   = ctk.CTkButton(btnbar, text="Tạm dừng", command=self._toggle_pause)
        self.btn_stop    = ctk.CTkButton(btnbar, text="Hủy", command=self._cancel)
        self.btn_preview = ctk.CTkButton(btnbar, text="Mở Word mini (Preview)", command=self._open_wysiwyg)
        self.btn_send.pack(side="right", padx=4)
        self.btn_stop.pack(side="right", padx=4)
        self.btn_pause.pack(side="right", padx=4)
        self.btn_preview.pack(side="right", padx=4)

        # Log
        logf = ctk.CTkFrame(outer); logf.pack(fill="both", expand=True)
        ctk.CTkLabel(logf, text="Nhật ký").pack(anchor="w", padx=6, pady=(6,2))
        self.txt_log = ctk.CTkTextbox(logf, height=160); self.txt_log.pack(fill="both", expand=True, padx=6, pady=(0,6))

    # ===== Data =====
    def _pick_excel(self):
        path = filedialog.askopenfilename(
            title="Chọn Excel/CSV",
            filetypes=[("Excel/CSV","*.xlsx *.xls *.csv"), ("Tất cả","*.*")]
        )
        if path:
            self.entry_excel.delete(0,"end"); self.entry_excel.insert(0, path)
            self._load_list()

    def _on_make_template_f3(self):
        try:
            export_excel_template_by_tab("f3")
        except Exception as ex:
            messagebox.showerror("Xuất template", f"Lỗi khi tạo file mẫu F3:\n{ex}")

    def _load_list(self):
        path = self.entry_excel.get().strip()
        if not path:
            messagebox.showwarning("Thiếu dữ liệu", "Hãy chọn file Excel người nhận."); return
        try:
            self._rows = read_recipients(path) or []
        except Exception as ex:
            messagebox.showerror("Lỗi đọc Excel", str(ex)); return

        self.table.show_rows(self._rows)
        self._headers = list(self._rows[0].keys()) if self._rows else []
        self._reload_headers_into_picker()
        self._set_header_options_for_mapping()

    def _reload_headers_into_picker(self):
        path = self.entry_excel.get().strip()
        if not path:
            messagebox.showinfo("Thiếu file", "Chọn file Excel trước."); return
        self.picker.load_headers(path)

    def _set_header_options_for_mapping(self):
        headers = self._headers or [""]
        self.opt_to.configure(values=headers or [""])
        self.opt_cc.configure(values=headers or [""])
        self.opt_bcc.configure(values=headers or [""])
        default_to = "Email" if "Email" in headers else ("email" if "email" in headers else "")
        self.var_to_col.set(default_to)

    # ===== Actions =====
    def _fill_sample(self):
        self.entry_subject.delete(0, "end"); self.entry_subject.insert(0, F3_SAMPLE_SUBJECT)
        self.txt_body.delete("1.0","end"); self.txt_body.insert("1.0", F3_SAMPLE_BODY)

    def _open_wysiwyg(self):
        try:
            from ui.wysiwyg import open_wysiwyg
        except Exception as ex:
            messagebox.showerror("Lỗi", f"Không mở được WYSIWYG: {ex}"); return
        init_html = self.txt_body.get("1.0","end-1c")
        def _on_done(html):
            self.txt_body.delete("1.0","end"); self.txt_body.insert("1.0", html)
        open_wysiwyg(self, init_html=init_html, on_done=_on_done, title="Soạn nội dung (F3)")

    def _add_attach(self):
        paths = filedialog.askopenfilenames(title="Chọn tệp đính kèm")
        if not paths: return
        self._attachments.extend(list(paths))
        self.entry_attach.delete(0,"end")
        self.entry_attach.insert(0, "; ".join(self._attachments))

    def _smtp_kwargs(self):
        return {
            "host": self.entry_smtp_host.get().strip(),
            "port": int(self.entry_smtp_port.get().strip() or 465),
            "user": self.entry_smtp_user.get().strip(),
            "password": self.entry_smtp_pass.get().strip(),
            "security": self.var_security.get().strip() or "SSL",
            # From/Reply-To
            "from_name": self.entry_from_name.get().strip(),
            "from_addr": self.entry_from_addr.get().strip() or None,
            "reply_to": self.entry_reply_to.get().strip() or None,
        }

    def _start_send(self):
        if not getattr(self, "_rows", None):
            messagebox.showwarning("Chưa nạp danh sách", "Bấm 'Nạp danh sách' trước khi gửi."); return
        path = self.entry_excel.get().strip()
        subj = self.entry_subject.get().strip()
        body = self.txt_body.get("1.0","end-1c")
        if not subj or not body:
            messagebox.showwarning("Thiếu nội dung", "Hãy nhập Tiêu đề & Nội dung email."); return

        cc_static = [e.strip() for e in self.entry_cc_static.get().replace(";", ",").split(",") if e.strip()]
        bcc_static = [e.strip() for e in self.entry_bcc_static.get().replace(";", ",").split(",") if e.strip()]
        to_col  = (self.var_to_col.get()  or "").strip() or None
        cc_col  = (self.var_cc_col.get()  or "").strip() or None
        bcc_col = (self.var_bcc_col.get() or "").strip() or None

        def on_progress(i, total, ctx, status, err):
            who = ctx.get('Email') or ctx.get('email') or ''
            msg = f"[{i}/{total}] {status} {who}"
            if err: msg += f" — {err}"
            self.txt_log.insert("end", msg+"\n"); self.txt_log.see("end")

        self._worker = SendWorker(
            recipients_path=path,
            subject_tpl=subj,
            body_tpl=body,
            attachments=self._attachments,  # đính kèm CHUNG
            smtp_kwargs=self._smtp_kwargs(),
            rate_limit_per_sec=1.0,
            callback_on_progress=on_progress,
            dry_run=False,
            to_col=to_col, cc_col=cc_col, bcc_col=bcc_col,
            cc_static=cc_static, bcc_static=bcc_static,
        )
        self._worker.start()
        self.txt_log.insert("end","Bắt đầu gửi...\n")

    def _toggle_pause(self):
        if not self._worker or not self._worker.is_running(): return
        if not self._paused:
            self._worker.pause(); self._paused = True
            self.txt_log.insert("end","Đã tạm dừng.\n")
            self.btn_pause.configure(text="Tiếp tục")
        else:
            self._worker.resume(); self._paused = False
            self.txt_log.insert("end","Tiếp tục gửi...\n")
            self.btn_pause.configure(text="Tạm dừng")

    def _cancel(self):
        if self._worker:
            self._worker.cancel(); self.txt_log.insert("end","Đã yêu cầu hủy.\n")
