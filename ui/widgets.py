# ui/ttk_theme.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from tkinter import ttk
import customtkinter as ctk

def _palette(mode: str | None):
    if mode is None:
        try:
            mode = ctk.get_appearance_mode()
        except Exception:
            mode = "Light"
    is_dark = (str(mode).lower() == "dark")
    if is_dark:
        return {
            "BG": "#1f1f1f", "FG": "#d6d6d6", "ALT_BG": "#242424",
            "SEL_BG": "#3a7ebf", "SEL_FG": "#ffffff",
            "HDR_BG": "#2a2a2a", "HDR_FG": "#e5e5e5",
            "BD_COL": "#3a3a3a", "BTN_BG": "#2a2a2a", "BTN_FG": "#eaeaea",
        }
    else:
        return {
            "BG": "#ffffff", "FG": "#1a1a1a", "ALT_BG": "#f2f2f2",
            "SEL_BG": "#1f6aa5", "SEL_FG": "#ffffff",
            "HDR_BG": "#f0f0f0", "HDR_FG": "#1a1a1a",
            "BD_COL": "#cccccc", "BTN_BG": "#f5f5f5", "BTN_FG": "#1a1a1a",
        }

def listbox_colors(mode: str | None = None):
    """Màu dành cho tk.Listbox."""
    p = _palette(mode)
    return dict(
        bg=p["BG"], fg=p["FG"],
        selectbackground=p["SEL_BG"], selectforeground=p["SEL_FG"],
        highlightbackground=p["BD_COL"], highlightcolor=p["BD_COL"]
    )

def apply_ttk_style(mode: str | None = None, base: str = "Bulk"):
    """
    Đồng bộ ttk widgets với chế độ Dark/Light.
    - Gọi 1 lần lúc khởi động
    - Gọi lại MỖI LẦN đổi mode (System/Light/Dark)
    """
    p = _palette(mode)
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    # Treeview
    tv = f"{base}.Treeview"
    style.configure(tv,
        background=p["BG"], foreground=p["FG"],
        fieldbackground=p["BG"],
        bordercolor=p["BD_COL"], lightcolor=p["BD_COL"], darkcolor=p["BD_COL"],
        troughcolor=p["BG"], rowheight=24)
    style.map(tv,
        background=[("selected", p["SEL_BG"])],
        foreground=[("selected", p["SEL_FG"])],
    )
    hdr = f"{tv}.Heading"
    style.configure(hdr, background=p["HDR_BG"], foreground=p["HDR_FG"], relief="flat", bordercolor=p["BD_COL"])

    # Scrollbar dọc
    style.configure(f"{base}.Vertical.TScrollbar", background=p["BG"], troughcolor=p["BG"], bordercolor=p["BD_COL"])

    # Frame / Label / Button / Radiobutton cơ bản
    style.configure(f"{base}.TFrame", background=p["BG"])
    style.configure(f"{base}.TLabel", background=p["BG"], foreground=p["FG"])
    style.configure(f"{base}.TButton", background=p["BTN_BG"], foreground=p["BTN_FG"])
    style.map(f"{base}.TButton",
              background=[("active", p["ALT_BG"])],
              foreground=[("active", p["FG"])])
    style.configure(f"{base}.TRadiobutton", background=p["BG"], foreground=p["FG"])
