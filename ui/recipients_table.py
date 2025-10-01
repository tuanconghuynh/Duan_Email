# ui/recipients_table.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk
from typing import List, Dict, Any
from ui.ttk_theme import apply_ttk_style

class RecipientsTable(ttk.Frame):
    """
    Bảng preview danh sách người nhận (đọc từ Excel/CSV).
    - show_rows(rows): rows = list[dict]
    - Hiển thị tối đa max_rows hàng để nhẹ UI (mặc định 100).
    - Có scrollbar dọc + ngang.
    """
    def __init__(self, master, max_rows: int = 100):
        super().__init__(master)
        self.max_rows = max_rows
        self._columns: List[str] = []

        # layout khung ngoài
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # áp style ttk theo theme hiện hành
        apply_ttk_style()

        # khung bọc tree + scrollbars
        wrap = ttk.Frame(self, style="Bulk.TFrame")
        wrap.grid(row=0, column=0, sticky="nsew")
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(0, weight=1)

        # Treeview
        self.tree = ttk.Treeview(
            wrap,
            show="headings",
            height=8,
            style="Bulk.Treeview"
        )
        self.tree.grid(row=0, column=0, sticky="nsew")

        # Scrollbar dọc
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview, style="Bulk.Vertical.TScrollbar")
        vsb.grid(row=0, column=1, sticky="ns", padx=(0,0))
        self.tree.configure(yscrollcommand=vsb.set)

        # Scrollbar ngang
        hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky="ew", pady=(2,0))
        self.tree.configure(xscrollcommand=hsb.set)

        # Cập nhật style khi app đổi theme
        self.bind_all("<<AppAppearanceChanged>>", self._on_appearance_changed, add="+")

    # ---- theme cập nhật khi đổi Dark/Light ----
    def _on_appearance_changed(self, _evt=None):
        apply_ttk_style()

    # ---- cấu hình cột ----
    def _setup_columns(self, headers: List[str]):
        # clear dữ liệu + cột cũ
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = headers

        # đặt heading + độ rộng hợp lý để có thể cuộn ngang
        # stretch=False để tổng width có thể vượt khung -> hiện scrollbar ngang
        for h in headers:
            self.tree.heading(h, text=h)
            # width default: 160; riêng cột dài như 'AttachFiles' để 320
            base_w = 320 if h.lower() in {"attachfiles", "attachments"} else 160
            self.tree.column(h, width=base_w, stretch=False, anchor="w")

        self._columns = headers

    # ---- API: hiển thị dữ liệu ----
    def show_rows(self, rows: List[Dict[str, Any]]):
        if not rows:
            self._setup_columns(["(Danh sách trống)"])
            return

        # xác định headers theo dòng đầu tiên (giữ thứ tự cột trong file)
        headers = list(dict(rows[0]).keys())
        self._setup_columns(headers)

        # chèn tối đa max_rows
        add = self.tree.insert
        for r in rows[: self.max_rows]:
            vals = [r.get(h, "") for h in headers]
            add("", "end", values=vals)

    # ---- API: xóa dữ liệu ----
    def clear(self):
        self.tree.delete(*self.tree.get_children())
