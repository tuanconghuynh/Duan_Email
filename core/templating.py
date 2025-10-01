# core/templating.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thiết lập Jinja2 Environment + các filter tiện dụng:
- split: "a;b;c" |split(';') -> list
- default_if_empty: trả về b nếu a rỗng/null
- yesno: yes/no tuỳ theo bool
- lower/upper có sẵn của Jinja
"""

from __future__ import annotations
from jinja2 import Environment, BaseLoader

def _filter_split(value, sep=';'):
    s = "" if value is None else str(value)
    return s.split(sep)

def _filter_default_if_empty(value, default=""):
    s = "" if value is None else str(value)
    return s if s.strip() else default

def _filter_yesno(value, yes="Yes", no="No"):
    b = False
    v = str(value or "").strip().lower()
    if v in {"1","true","yes","y","ok","x"}:
        b = True
    return yes if b else no

def jinja_env() -> Environment:
    env = Environment(loader=BaseLoader(), autoescape=False, trim_blocks=False, lstrip_blocks=False)
    env.filters["split"] = _filter_split
    env.filters["default_if_empty"] = _filter_default_if_empty
    env.filters["yesno"] = _filter_yesno
    return env

def render_text(template_str: str, ctx: dict) -> str:
    env = jinja_env()
    return env.from_string(template_str).render(**ctx)
