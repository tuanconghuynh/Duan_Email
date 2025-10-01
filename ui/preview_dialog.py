# ui/preview_dialog.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk

try:
    from tkinterweb import HtmlFrame
    _HAS_WEB = True
except Exception:
    _HAS_WEB = False


class PreviewDialog(tk.Toplevel):
    def __init__(self, master, subject: str, html_body: str, to: str = "(người nhận)"):
        super().__init__(master)
        self.title("Xem trước email (đã render)")
        self.geometry("900x650")
        self.minsize(740, 520)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ttk.Label(header, text=f"To: {to}").pack(anchor="w")
        ttk.Label(header, text=f"Subject: {subject}", font=("Arial", 11, "bold")).pack(anchor="w")

        # Body
        if _HAS_WEB:
            view = HtmlFrame(self, messages_enabled=False)
            view.grid(row=1, column=0, sticky="nsew", padx=8)
            view.load_html(html_body)
        else:
            info = ttk.Frame(self)
            info.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
            info.rowconfigure(1, weight=1)
            info.columnconfigure(0, weight=1)
            ttk.Label(info, text="(Bạn chưa cài tkinterweb: hiển thị HTML dạng text)").grid(row=0, column=0, sticky="w")
            txt = tk.Text(info, wrap="word")
            txt.grid(row=1, column=0, sticky="nsew")
            txt.insert("1.0", html_body)
            txt.configure(state="disabled")

        ttk.Button(self, text="Đóng", command=self.destroy).grid(row=2, column=0, pady=8)
