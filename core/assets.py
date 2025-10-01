# core/assets.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tải tài nguyên (icon/logo/template) cả khi chạy source lẫn khi đóng gói PyInstaller.
- resource_path("email.ico") -> trả về đường dẫn tuyệt đối có thể dùng mở file.
"""

from __future__ import annotations
import sys
from pathlib import Path

def _candidates(rel: str) -> list[Path]:
    rel_path = Path(rel)
    out: list[Path] = []
    # 1) PyInstaller bundle (_MEIPASS)
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
        out += [base / "assets" / rel_path, base / rel_path]
    # 2) Cạnh file thực thi / script
    exe_dir = Path(getattr(sys, "executable", __file__)).resolve().parent
    out += [exe_dir / "assets" / rel_path, exe_dir / rel_path]
    # 3) Cạnh mã nguồn (core/.. -> repo root)
    src_dir = Path(__file__).resolve().parents[1]
    out += [src_dir / "assets" / rel_path, src_dir / rel_path]
    return out

def resource_path(rel: str) -> str:
    for p in _candidates(rel):
        if p.exists():
            return str(p.resolve())
    # Trả về phương án cuối cùng (dù chưa tồn tại) để caller tự xử lý
    return str((_candidates(rel)[-1]).resolve())
