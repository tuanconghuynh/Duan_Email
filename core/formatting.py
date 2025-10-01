# core/formatting.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hàm định dạng & logic điều kiện.
- is_true: chuyển chuỗi cờ -> bool
- compute_ok: quyết định 'đủ điều kiện' (ổn định)
- format_contact_deadline: format ngày dd/MM/yyyy
"""

from __future__ import annotations
from datetime import date, datetime

TRUE_SET = {"1", "true", "yes", "y", "ok", "x"}

def is_true(val) -> bool:
    s = str(val or "").strip().lower()
    return s in TRUE_SET

def compute_ok(ctx: dict) -> bool:
    """
    Ưu tiên cột khóa nhị phân:
      - is_graduated / qualified: True/False/1/0/yes/no/x
    Nếu không có, suy luận từ 'status' chứa 'đủ điều kiện' (không có 'không').
    """
    for key in ("is_graduated", "qualified"):
        if key in ctx and str(ctx[key]).strip() != "":
            v = str(ctx[key]).strip().lower()
            if v in TRUE_SET:
                return True
            if v in {"0", "false", "no", "n"}:
                return False
    status = str(ctx.get("status", "")).lower()
    if "đủ điều kiện" in status or "du dieu kien" in status:
        if ("không" not in status) and ("khong" not in status):
            return True
    return False

def _fmt_ddmmyyyy(v) -> str:
    if isinstance(v, (date, datetime)):
        try:
            return v.strftime("%d/%m/%Y")
        except Exception:
            return str(v)
    return str(v) if v is not None else ""

def format_contact_deadline(ctx: dict, key: str = "contact_deadline"):
    """
    Biến đổi ctx[key] (nếu là date/datetime) -> 'dd/MM/yyyy'.
    """
    if key in ctx:
        ctx[key] = _fmt_ddmmyyyy(ctx[key])
