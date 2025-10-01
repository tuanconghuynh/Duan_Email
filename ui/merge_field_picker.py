# ui/merge_field_picker.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk
from ui.ttk_theme import apply_ttk_style, listbox_colors


class MergeFieldPicker(ttk.Frame):
    """Bộ chọn biến từ Excel, double-click để chèn vào Subject/Body."""

    def __init__(self, master, insert_to_subject, insert_to_body):
        super().__init__(master, style="Bulk.TFrame")
        self.insert_to_subject = insert_to_subject
        self.insert_to_body = insert_to_body

        # áp style ttk hiện tại
        apply_ttk_style()

        self.columnconfigure(0, weight=1)

        ttk.Label(self, text="Biến từ Excel", style="Bulk.TLabel")\
            .grid(row=0, column=0, sticky="w", padx=4, pady=(4,2))

        tgt = ttk.Frame(self, style="Bulk.TFrame")
        tgt.grid(row=1, column=0, sticky="ew", padx=4)
        self.var_target = tk.StringVar(value="body")
        ttk.Radiobutton(tgt, text="Body",   variable=self.var_target, value="body", style="Bulk.TRadiobutton")\
            .pack(side="left")
        ttk.Radiobutton(tgt, text="Subject",variable=self.var_target, value="subject", style="Bulk.TRadiobutton")\
            .pack(side="left")

        # Listbox (tk) — set màu theo mode
        self.listbox = tk.Listbox(self, height=11, exportselection=False)
        self.listbox.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)
        self._apply_listbox_colors()  # <<< set màu ban đầu
        self.listbox.bind("<Double-Button-1>", self._on_insert)

        bar = ttk.Frame(self, style="Bulk.TFrame")
        bar.grid(row=3, column=0, sticky="ew", padx=4, pady=(0,6))
        ttk.Button(bar, text='default("…")', command=lambda: self._wrap_filter('default_if_empty("…")'),
                   style="Bulk.TButton").pack(side="left", padx=2)
        ttk.Button(bar, text="|upper", command=lambda: self._append_filter("upper"),
                   style="Bulk.TButton").pack(side="left", padx=2)
        ttk.Button(bar, text="|lower", command=lambda: self._append_filter("lower"),
                   style="Bulk.TButton").pack(side="left", padx=2)

        # nghe sự kiện app đổi giao diện để tự cập nhật màu
        self.bind_all("<<AppAppearanceChanged>>", self._on_appearance_changed, add="+")

    # ---- API công khai ----
    def set_headers(self, headers):
        self.listbox.delete(0, "end")
        for h in headers or []:
            self.listbox.insert("end", h)

    def load_headers(self, path):
        # nếu bạn đã có hàm này trước thì giữ nguyên logic, chỉ gọi set_headers([...])
        import pandas as pd
        from pathlib import Path
        p = Path(path)
        if not p.exists():
            return
        if p.suffix.lower() in [".xlsx", ".xls"]:
            df = pd.read_excel(p, nrows=1)
        elif p.suffix.lower() == ".csv":
            df = pd.read_csv(p, nrows=1)
        else:
            return
        self.set_headers([str(c).strip() for c in df.columns])

    # ---- nội bộ ----
    def _on_appearance_changed(self, _evt=None):
        apply_ttk_style()        # cập nhật ttk colors
        self._apply_listbox_colors()

    def _apply_listbox_colors(self):
        c = listbox_colors()
        self.listbox.configure(
            bg=c["bg"], fg=c["fg"],
            selectbackground=c["selectbackground"],
            selectforeground=c["selectforeground"],
            highlightbackground=c["highlightbackground"],
            highlightcolor=c["highlightcolor"],
            bd=0, relief="flat"
        )

    def _on_insert(self, _evt=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        target = self.var_target.get()
        token = "{{ " + name + " }}"
        if target == "subject":
            entry = self.insert_to_subject
            try:
                entry.insert("insert", token)
            except Exception:
                entry.insert(0, token)
        else:
            self.insert_to_body.insert("insert", token)

    def _append_filter(self, filt):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        token = "{{ " + name + " | " + filt + " }}"
        if self.var_target.get() == "subject":
            try:
                self.insert_to_subject.insert("insert", token)
            except Exception:
                self.insert_to_subject.insert(0, token)
        else:
            self.insert_to_body.insert("insert", token)

    def _wrap_filter(self, filt_call):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        token = "{{ " + name + " | " + filt_call + " }}"
        if self.var_target.get() == "subject":
            try:
                self.insert_to_subject.insert("insert", token)
            except Exception:
                self.insert_to_subject.insert(0, token)
        else:
            self.insert_to_body.insert("insert", token)
