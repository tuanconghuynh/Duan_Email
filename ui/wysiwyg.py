# ui/wysiwyg.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
import html, re

# Optional HTML viewer (pretty preview)
_HAS_WEB = False
try:
    from tkinterweb import HtmlFrame
    _HAS_WEB = True
except Exception:
    _HAS_WEB = False


class _Tooltip:
    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _e=None):
        if self.tip: return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        lbl = ttk.Label(tw, text=self.text, background="#FFFFE0", relief="solid", borderwidth=1)
        lbl.pack(ipadx=5, ipady=2)

    def _hide(self, _e=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


def _get_sel_or_word(text: tk.Text):
    try:
        start = text.index("sel.first")
        end   = text.index("sel.last")
    except tk.TclError:
        start = text.index("insert wordstart")
        end   = text.index("insert wordend")
    return start, end, text.get(start, end)


def _wrap(text: tk.Text, left: str, right: str):
    s, e, val = _get_sel_or_word(text)
    text.delete(s, e)
    text.insert(s, f"{left}{val}{right}")


def _apply_inline_style(text: tk.Text, css: str):
    s, e, val = _get_sel_or_word(text)
    text.delete(s, e)
    text.insert(s, f'<span style="{css}">{val}</span>')


def _apply_block(text: tk.Text, tag_open: str, tag_close: str):
    try:
        s = text.index("sel.first linestart")
        e = text.index("sel.last lineend")
    except tk.TclError:
        s = text.index("insert linestart")
        e = text.index("insert lineend")
    content = text.get(s, e).strip("\n")
    text.delete(s, e)
    text.insert(s, f"{tag_open}{content}{tag_close}")


def _make_list(text: tk.Text, ordered=False):
    try:
        s = text.index("sel.first linestart")
        e = text.index("sel.last lineend")
    except tk.TclError:
        s = text.index("insert linestart"); e = text.index("insert lineend")
    block = text.get(s, e)
    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    if not lines: return
    items = "".join([f"<li>{html.escape(ln)}</li>" for ln in lines])
    tag = "ol" if ordered else "ul"
    text.delete(s, e)
    text.insert(s, f"<{tag}>{items}</{tag}>")


def _insert_link(text: tk.Text):
    s, e, val = _get_sel_or_word(text)
    url_win = tk.Toplevel(text); url_win.title("Chèn liên kết")
    url_win.transient(text); url_win.grab_set()
    ttk.Label(url_win, text="URL:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    ent = ttk.Entry(url_win, width=40); ent.grid(row=0, column=1, padx=6, pady=6)
    ent.insert(0, "https://")
    def ok():
        url = ent.get().strip()
        label = val or url
        text.delete(s, e)
        text.insert(s, f'<a href="{html.escape(url)}" target="_blank">{html.escape(label)}</a>')
        url_win.destroy()
    ttk.Button(url_win, text="OK", command=ok).grid(row=1, column=0, columnspan=2, pady=8)
    ent.focus_set()
    text.wait_window(url_win)


def _insert_image(text: tk.Text):
    path = filedialog.askopenfilename(
        title="Chọn ảnh",
        filetypes=[("Ảnh", "*.png;*.jpg;*.jpeg;*.gif;*.webp"), ("Tất cả", "*.*")]
    )
    if not path: return
    safe_path = path.replace("\\", "/")
    html_tag = f'<p><img src="file:///{safe_path}" alt="image" /></p>'
    text.insert("insert", html_tag)


def _insert_table(text: tk.Text):
    tbl = tk.Toplevel(text); tbl.title("Chèn bảng")
    tbl.transient(text); tbl.grab_set()
    ttk.Label(tbl, text="Số hàng:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    ttk.Label(tbl, text="Số cột:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
    e_r = ttk.Entry(tbl, width=8); e_c = ttk.Entry(tbl, width=8)
    e_r.grid(row=0, column=1, padx=6, pady=6); e_c.grid(row=1, column=1, padx=6, pady=6)
    e_r.insert(0, "2"); e_c.insert(0, "2")
    def ok():
        try:
            R, C = int(e_r.get()), int(e_c.get())
        except Exception:
            messagebox.showwarning("Lỗi", "Giá trị không hợp lệ"); return
        rows = []
        for _ in range(max(1, R)):
            tds = "".join(["<td>&nbsp;</td>" for __ in range(max(1, C))])
            rows.append(f"<tr>{tds}</tr>")
        html_tbl = '<table border="1" cellspacing="0" cellpadding="6">' + "".join(rows) + "</table>"
        text.insert("insert", html_tbl)
        tbl.destroy()
    ttk.Button(tbl, text="Chèn", command=ok).grid(row=2, column=0, columnspan=2, pady=8)
    e_r.focus_set()
    text.wait_window(tbl)


def _find_replace(parent: tk.Tk, text: tk.Text):
    win = tk.Toplevel(parent); win.title("Tìm & Thay"); win.transient(parent); win.grab_set()
    ttk.Label(win, text="Tìm:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    ttk.Label(win, text="Thay bằng:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
    e_find = ttk.Entry(win, width=40); e_rep = ttk.Entry(win, width=40)
    e_find.grid(row=0, column=1, padx=6, pady=6); e_rep.grid(row=1, column=1, padx=6, pady=6)
    def do_find():
        needle = e_find.get()
        if not needle: return
        text.tag_remove("sel", "1.0", "end")
        pos = text.search(needle, "insert", nocase=True, stopindex="end")
        if pos:
            end = f"{pos}+{len(needle)}c"
            text.tag_add("sel", pos, end)
            text.mark_set("insert", end)
            text.see(pos)
    def do_replace_one():
        if not text.tag_ranges("sel"): 
            do_find(); return
        text.delete("sel.first", "sel.last")
        text.insert("insert", e_rep.get())
    def do_replace_all():
        needle = e_find.get(); rep = e_rep.get()
        if not needle: return
        start = "1.0"
        while True:
            pos = text.search(needle, start, nocase=True, stopindex="end")
            if not pos: break
            end = f"{pos}+{len(needle)}c"
            text.delete(pos, end)
            text.insert(pos, rep)
            start = f"{pos}+{len(rep)}c"
    btns = ttk.Frame(win); btns.grid(row=2, column=0, columnspan=2, pady=6)
    ttk.Button(btns, text="Tìm", command=do_find).pack(side="left", padx=4)
    ttk.Button(btns, text="Thay 1", command=do_replace_one).pack(side="left", padx=4)
    ttk.Button(btns, text="Thay tất cả", command=do_replace_all).pack(side="left", padx=4)
    e_find.focus_set()
    parent.wait_window(win)


class WysiwygEditor(tk.Toplevel):
    """
    Mini Word:
    - Styles, Font, Size
    - Bold/Italic/Underline
    - Text color + Highlight
    - Align left/center/right
    - Bulleted / Numbered list
    - Headings / Quote / Code
    - Insert link, image, table
    - Undo/Redo, Clear formatting, Find/Replace
    - Live Preview (HtmlFrame nếu có)
    - Save HTML
    - Enter -> <br> (để preview xuống dòng đúng)
    """
    FONT_FAMILIES = ["Default", "Arial", "Helvetica", "Times New Roman", "Georgia", "Verdana", "Tahoma"]
    FONT_SIZES = ["Default", "12", "14", "16", "18", "20", "24", "28", "32"]

    def __init__(self, master=None, init_html: str = "", on_done=None, title="Soạn thảo WYSIWYG"):
        super().__init__(master)
        self.title(title)
        self.geometry("1000x680")
        self.minsize(860, 560)
        self.on_done = on_done

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        ribbon = ttk.Frame(self); ribbon.grid(row=0, column=0, sticky="ew", padx=6, pady=(8,4))
        for i in range(13): ribbon.columnconfigure(i, weight=0)
        ribbon.columnconfigure(12, weight=1)

        ttk.Label(ribbon, text="Kiểu:").grid(row=0, column=0, padx=(0,4))
        self.cmb_style = ttk.Combobox(ribbon, state="readonly", width=12,
                                      values=["Normal", "Heading 1", "Heading 2", "Heading 3", "Quote", "Code"])
        self.cmb_style.current(0); self.cmb_style.grid(row=0, column=1, padx=(0,10))
        self.cmb_style.bind("<<ComboboxSelected>>", self._apply_style)

        ttk.Label(ribbon, text="Font:").grid(row=0, column=2)
        self.cmb_font = ttk.Combobox(ribbon, state="readonly", width=18, values=self.FONT_FAMILIES)
        self.cmb_font.current(0); self.cmb_font.grid(row=0, column=3, padx=(0,10))
        self.cmb_font.bind("<<ComboboxSelected>>", self._apply_font)

        ttk.Label(ribbon, text="Size:").grid(row=0, column=4)
        self.cmb_size = ttk.Combobox(ribbon, state="readonly", width=6, values=self.FONT_SIZES)
        self.cmb_size.current(0); self.cmb_size.grid(row=0, column=5, padx=(0,10))
        self.cmb_size.bind("<<ComboboxSelected>>", self._apply_size)

        grp2 = ttk.Frame(self); grp2.grid(row=1, column=0, sticky="ew", padx=6, pady=(0,6))
        def b(text, cmd, col, w=4, tip=None):
            btn = ttk.Button(grp2, text=text, width=w, command=cmd); btn.grid(row=0, column=col, padx=2)
            if tip: _Tooltip(btn, tip)
            return btn

        b("B", lambda: _wrap(self.txt, "<b>", "</b>"), 0, tip="Đậm (Ctrl+B)")
        b("I", lambda: _wrap(self.txt, "<i>", "</i>"), 1, tip="Nghiêng (Ctrl+I)")
        b("U", lambda: _wrap(self.txt, "<u>", "</u>"), 2, tip="Gạch chân (Ctrl+U)")
        ttk.Separator(grp2, orient="vertical").grid(row=0, column=3, sticky="ns", padx=4)
        b("⟸", lambda: _apply_block(self.txt, "<p style='text-align:left'>", "</p>"), 4, tip="Canh trái")
        b("≡",  lambda: _apply_block(self.txt, "<p style='text-align:center'>", "</p>"), 5, tip="Canh giữa")
        b("⟹", lambda: _apply_block(self.txt, "<p style='text-align:right'>", "</p>"), 6, tip="Canh phải")
        ttk.Separator(grp2, orient="vertical").grid(row=0, column=7, sticky="ns", padx=4)
        b("•",  lambda: _make_list(self.txt, ordered=False), 8, tip="Danh sách chấm")
        b("1.", lambda: _make_list(self.txt, ordered=True), 9, tip="Danh sách số")
        ttk.Separator(grp2, orient="vertical").grid(row=0, column=10, sticky="ns", padx=4)
        b("A▾", self._pick_color, 11, tip="Màu chữ")
        b("HL",  self._pick_highlight, 12, tip="Tô màu highlight")
        b("Link", lambda: _insert_link(self.txt), 13, w=5)
        b("Ảnh", lambda: _insert_image(self.txt), 14, w=5)
        b("Bảng", lambda: _insert_table(self.txt), 15, w=6)
        b("Xoá định dạng", self._clear_formatting, 16, w=14)
        ttk.Separator(grp2, orient="vertical").grid(row=0, column=17, sticky="ns", padx=4)
        b("Hoàn tác", lambda: self.txt.event_generate("<<Undo>>"), 18, w=8)
        b("Làm lại", lambda: self.txt.event_generate("<<Redo>>"), 19, w=8)
        b("Tìm/Thay", lambda: _find_replace(self, self.txt), 20, w=9)

        body = ttk.Panedwindow(self, orient="horizontal"); body.grid(row=2, column=0, sticky="nsew", padx=6, pady=6)
        left = ttk.Frame(body); left.rowconfigure(1, weight=1); left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Soạn thảo (HTML có định dạng):").grid(row=0, column=0, sticky="w", padx=4, pady=(0,4))
        self.txt = tk.Text(left, wrap="word", undo=True); self.txt.grid(row=1, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(left, command=self.txt.yview); yscroll.grid(row=1, column=1, sticky="ns")
        self.txt.configure(yscrollcommand=yscroll.set)
        if init_html: self._set_html(init_html)

        right = ttk.Frame(body); right.rowconfigure(1, weight=1); right.columnconfigure(0, weight=1)
        cap = "Preview (HtmlFrame)" if _HAS_WEB else "Preview (cài 'pip install tkinterweb')"
        ttk.Label(right, text=cap).grid(row=0, column=0, sticky="w", padx=4, pady=(0,4))
        if _HAS_WEB:
            self.preview = HtmlFrame(right, messages_enabled=False); self.preview.grid(row=1, column=0, sticky="nsew")
        else:
            self.preview = tk.Text(right, wrap="word", state="disabled"); self.preview.grid(row=1, column=0, sticky="nsew")
        body.add(left, weight=3); body.add(right, weight=2)

        bottom = ttk.Frame(self); bottom.grid(row=3, column=0, sticky="ew", padx=6, pady=6)
        ttk.Button(bottom, text="Xem trước (F5)", command=self._preview).grid(row=0, column=0, sticky="w", padx=2)
        ttk.Button(bottom, text="Lưu HTML…", command=self._save_html).grid(row=0, column=1, padx=2)
        ttk.Button(bottom, text="OK", command=self._ok).grid(row=0, column=2, padx=2)
        ttk.Button(bottom, text="Hủy", command=self.destroy).grid(row=0, column=3, padx=2)

        # Shortcuts
        self.bind("<Control-b>", lambda e: (_wrap(self.txt, "<b>", "</b>"), "break"))
        self.bind("<Control-i>", lambda e: (_wrap(self.txt, "<i>", "</i>"), "break"))
        self.bind("<Control-u>", lambda e: (_wrap(self.txt, "<u>", "</u>"), "break"))
        self.bind("<Control-Shift-H>", lambda e: (_apply_inline_style(self.txt, "background-color:#fff59d"), "break"))
        self.bind("<F5>", lambda e: (self._preview(), "break"))
        # Enter -> <br>
        self.bind("<Return>", self._on_return)
        self.bind("<Shift-Return>", self._on_return)

    # helpers
    def _get_html(self) -> str:
        return self.txt.get("1.0", "end-1c")

    def _set_html(self, s: str):
        self.txt.delete("1.0", "end"); self.txt.insert("1.0", s)

    def _apply_style(self, _e=None):
        style = self.cmb_style.get()
        if style == "Normal": _apply_block(self.txt, "<p>", "</p>")
        elif style == "Heading 1": _apply_block(self.txt, "<h1>", "</h1>")
        elif style == "Heading 2": _apply_block(self.txt, "<h2>", "</h2>")
        elif style == "Heading 3": _apply_block(self.txt, "<h3>", "</h3>")
        elif style == "Quote": _apply_block(self.txt, "<blockquote>", "</blockquote>")
        elif style == "Code": _apply_block(self.txt, "<pre><code>", "</code></pre>")

    def _apply_font(self, _e=None):
        fam = self.cmb_font.get()
        if fam == "Default": return
        _apply_inline_style(self.txt, f"font-family:{fam}")

    def _apply_size(self, _e=None):
        size = self.cmb_size.get()
        if size == "Default": return
        _apply_inline_style(self.txt, f"font-size:{size}px")

    def _pick_color(self):
        c = colorchooser.askcolor(title="Chọn màu chữ")
        if not c or not c[1]: return
        _apply_inline_style(self.txt, f"color:{c[1]}")

    def _pick_highlight(self):
        c = colorchooser.askcolor(title="Chọn màu highlight")
        if not c or not c[1]: return
        _apply_inline_style(self.txt, f"background-color:{c[1]}")

    def _clear_formatting(self):
        s = self._get_html()
        s = re.sub(r"</?(b|i|u|em|strong)>", "", s, flags=re.I)
        s = re.sub(r"<span\s+style=['\"][^'\"]*['\"]>(.*?)</span>", r"\1", s, flags=re.I|re.S)
        self._set_html(s)

    def _preview(self):
        s = self._get_html()
        if _HAS_WEB:
            self.preview.load_html(s)
        else:
            self.preview.configure(state="normal")
            self.preview.delete("1.0", "end")
            self.preview.insert("1.0", s)
            self.preview.configure(state="disabled")

    def _save_html(self):
        path = filedialog.asksaveasfilename(defaultextension=".html",
                                            filetypes=[("HTML","*.html")])
        if not path: return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._get_html())
            messagebox.showinfo("Đã lưu", f"Đã lưu: {path}")
        except Exception as ex:
            messagebox.showerror("Lỗi", str(ex))

    def _ok(self):
        if callable(self.on_done):
            self.on_done(self._get_html())
        self.destroy()

    def _on_return(self, e=None):
        # Enter -> <br> để HTML hiểu ngắt dòng
        self.txt.insert("insert", "<br>\n")
        try: self._preview()
        except Exception: pass
        return "break"


def open_wysiwyg(master=None, init_html="", on_done=None, title="Soạn thảo WYSIWYG"):
    return WysiwygEditor(master, init_html=init_html, on_done=on_done, title=title)
