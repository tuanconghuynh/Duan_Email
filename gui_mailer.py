#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import customtkinter as ctk
import os, sys, tkinter as tk

from ui.tab_f1_basic import TabF1Basic
from ui.tab_f2_templates import TabF2Templates
from ui.tab_f3_invite_lecturers import TabF3InviteLecturers
from ui.tab_f4_grad_notice import TabF4GradNotice

# ===== Helper: đường dẫn asset, icon =====
def app_base_dir():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS  # PyInstaller temp dir
    return os.path.dirname(os.path.abspath(__file__))

def res_path(*parts):
    """Trả về đường dẫn tài nguyên, hỗ trợ PyInstaller (_MEIPASS)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parts)

def set_taskbar_appid(appid="BulkEmailerPro.App"):
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(appid)
    except Exception:
        pass

def load_images_safe():
    """
    Tìm icon/logo ở các vị trí phổ biến:
    - assets/email.ico, assets/logo.png
    - email.ico, logo.png (fallback)
    """
    # các khả năng cho ico / png
    ico_candidates = [
        res_path("assets", "email.ico"),
        res_path("email.ico"),
    ]
    png_candidates = [
        res_path("assets", "logo.png"),
        res_path("assets", "email.png"),
        res_path("logo.png"),
        res_path("email.png"),
    ]

    ico_path = next((p for p in ico_candidates if os.path.exists(p)), None)
    png_path = next((p for p in png_candidates if os.path.exists(p)), None)

    imgs = {"ctk_logo": None, "tk_iconphoto": None, "ico_path": ico_path}

    # Logo PNG để hiển thị trên topbar và làm iconphoto fallback
    if png_path:
        try:
            from PIL import Image, ImageTk
            im = Image.open(png_path).resize((28, 28))
            imgs["ctk_logo"] = ctk.CTkImage(light_image=im, dark_image=im, size=(28, 28))
            imgs["tk_iconphoto"] = ImageTk.PhotoImage(Image.open(png_path))
        except Exception:
            # Fallback dùng Tk chỉ đọc png/gif
            try:
                imgs["tk_iconphoto"] = tk.PhotoImage(file=png_path)
            except Exception:
                pass

    return imgs

# ===== Window + Topbar =====
def init_window_and_branding(title_text="BULK EMAILER PRO"):
    set_taskbar_appid("BulkEmailerPro.App")
    root = ctk.CTk()
    root.title("BULK EMAILER PRO")
    root.geometry("1180x760"); root.minsize(980, 640)

    imgs = load_images_safe()

    # --- icon cho cửa sổ ---
    if imgs["ico_path"] and os.path.exists(imgs["ico_path"]):
        try:
            root.iconbitmap(imgs["ico_path"])
        except Exception as e:
            print("[icon] iconbitmap lỗi:", e)

    # PNG fallback cho taskbar/cửa sổ nếu .ico không set được
    if imgs["tk_iconphoto"] is not None:
        try:
            root.wm_iconphoto(True, imgs["tk_iconphoto"])
        except Exception as e:
            print("[iconphoto] PNG icon lỗi:", e)


    # --- topbar wrap (tách biệt) ---
    topbar_wrap = ctk.CTkFrame(root, fg_color="transparent")
    topbar_wrap.pack(fill="x", padx=12, pady=(10, 6))

    topbar = ctk.CTkFrame(topbar_wrap, corner_radius=14, height=48,
                          fg_color=("#ffffff", "#1f1f1f"))
    topbar.pack(fill="x")
    topbar.pack_propagate(False)

    # grid 5 cột
    topbar.grid_columnconfigure(0, weight=1)
    topbar.grid_columnconfigure(1, weight=0)
    topbar.grid_columnconfigure(2, weight=0)
    topbar.grid_columnconfigure(3, weight=1)
    topbar.grid_columnconfigure(4, weight=0)

    # center: logo + title
    if imgs["ctk_logo"] is not None:
        logo_lbl = ctk.CTkLabel(topbar, image=imgs["ctk_logo"], text="")
        logo_lbl.image = imgs["ctk_logo"]
        logo_lbl.grid(row=0, column=1, padx=(14,6), pady=8, sticky="e")
    else:
        print("[logo] Không hiển thị được logo.")

    title_lbl = ctk.CTkLabel(topbar, text=title_text, font=("", 16, "bold"))
    title_lbl.grid(row=0, column=2, padx=(6,14), pady=8, sticky="w")

    # right: appearance selector
    def on_mode_change(choice: str):
        ctk.set_appearance_mode(choice)
        from ui.ttk_theme import apply_ttk_style
        apply_ttk_style(choice)
        topbar.winfo_toplevel().event_generate("<<AppAppearanceChanged>>", when="tail")

    mode_opt = ctk.CTkOptionMenu(
        topbar,
        values=["System", "Light", "Dark"],
        command=on_mode_change,
        width=120
    )
    mode_opt.set("System")
    mode_opt.grid(row=0, column=4, padx=12, pady=8, sticky="e")

    # separator dưới topbar
    sep = ctk.CTkFrame(root, height=1, fg_color=("#eaeaea", "#2a2a2a"))
    sep.pack(fill="x", padx=12, pady=(0, 8))

    return root

# ===== Main =====
def main():
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")

    root = init_window_and_branding("BULK EMAILER PRO")

    tabview = ctk.CTkTabview(root)
    tabview.pack(fill="both", expand=True, padx=8, pady=8)

    tab_f1 = tabview.add("Server 1 - Email Basic")
    TabF1Basic(tab_f1).pack(fill="both", expand=True)

    tab_f2 = tabview.add("Server 2 - Email Templates")
    TabF2Templates(tab_f2).pack(fill="both", expand=True)

    tab_f3 = tabview.add("Server 3 - Invite Lecturers")
    TabF3InviteLecturers(tab_f3).pack(fill="both", expand=True)

    tab_f4 = tabview.add("Server 4 - Graduation Notice")
    TabF4GradNotice(tab_f4).pack(fill="both", expand=True)

    root.mainloop()

if __name__ == "__main__":
    main()
