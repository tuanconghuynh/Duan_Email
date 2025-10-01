# core/sender_worker.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import threading
import time
import traceback
from typing import Callable, Dict, List, Optional
from pathlib import Path

from core.io_utils import read_recipients
from core.templating import render_text
from core.mailer import connect_smtp, send_one


def _split_addrs(val):
    if not val:
        return []
    if isinstance(val, str):
        return [x.strip() for x in val.replace(";", ",").split(",") if x.strip()]
    if isinstance(val, (list, tuple, set)):
        return [str(x).strip() for x in val if str(x).strip()]
    return []


class SendWorker:
    def __init__(
        self,
        *,
        recipients_path: str,
        subject_tpl: str,
        body_tpl: str,
        attachments: Optional[List[str]],
        smtp_kwargs: Dict,
        rate_limit_per_sec: float = 1.0,
        callback_on_progress: Optional[
            Callable[[int, int, Dict, str, Optional[str]], None]
        ] = None,
        dry_run: bool = False,
        to_col: Optional[str] = None,
        cc_col: Optional[str] = None,
        bcc_col: Optional[str] = None,
        cc_static: Optional[List[str]] = None,
        bcc_static: Optional[List[str]] = None,
    ):
        self.recipients_path = recipients_path
        self.subject_tpl = subject_tpl
        self.body_tpl = body_tpl
        self.attachments = attachments or []  # đính kèm chung (tất cả người nhận)
        self.smtp_kwargs = smtp_kwargs
        self.rate_limit_per_sec = max(0.1, float(rate_limit_per_sec))
        self.callback_on_progress = callback_on_progress
        self.dry_run = dry_run

        self.to_col = to_col
        self.cc_col = cc_col
        self.bcc_col = bcc_col
        self.cc_static = cc_static or []
        self.bcc_static = bcc_static or []

        self._thread = None
        self._stop_flag = threading.Event()
        self._pause_flag = threading.Event()

    # lifecycle
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def is_running(self):
        return self._thread and self._thread.is_alive()

    def pause(self):
        self._pause_flag.set()

    def resume(self):
        self._pause_flag.clear()

    def cancel(self):
        self._stop_flag.set()

    def _resolve_per_row_attachments(self, ctx: Dict) -> List[str]:
        """
        Đọc cột AttachFiles (nếu có) để lấy danh sách file đính kèm riêng cho mỗi người.
        Nhiều file phân tách bằng ';'. Bỏ qua file không tồn tại (nhưng vẫn gửi các file tồn tại).
        """
        out = []
        raw = ctx.get("AttachFiles") or ctx.get("attachfiles") or ctx.get("attachments")
        if not raw:
            return out
        for item in str(raw).split(";"):
            p = Path(item.strip())
            if not p:
                continue
            # Nếu người dùng điền đường dẫn tương đối → chuẩn hóa relative theo working dir hiện tại
            if not p.is_absolute():
                p = Path.cwd() / p
            if p.exists():
                out.append(str(p))
        return out

    # core loop
    def _run(self):
        try:
            rows = read_recipients(self.recipients_path) or []
        except Exception as ex:
            if self.callback_on_progress:
                self.callback_on_progress(0, 0, {}, "error", f"Không đọc được recipients: {ex}")
            return

        total = len(rows)
        if self.callback_on_progress:
            self.callback_on_progress(0, total, {}, "start", None)

        smtp = None
        try:
            if not self.dry_run:
                smtp = connect_smtp(
                    self.smtp_kwargs.get("host",""),
                    int(self.smtp_kwargs.get("port", 465)),
                    self.smtp_kwargs.get("user",""),
                    self.smtp_kwargs.get("password",""),
                    self.smtp_kwargs.get("security","SSL"),
                )

            for idx, row in enumerate(rows, start=1):
                if self._stop_flag.is_set():
                    if self.callback_on_progress:
                        self.callback_on_progress(idx, total, row, "cancelled", None)
                    break

                while self._pause_flag.is_set() and not self._stop_flag.is_set():
                    time.sleep(0.2)

                ctx = dict(row)

                # ----- Chuẩn hoá flags F4 (an toàn, không ảnh hưởng F3) -----
                try:
                    val_grad = str(ctx.get("is_graduated", "")).strip().lower()
                    ok = val_grad in {"1", "y", "yes", "true"}
                    ctx["is_graduated"] = 1 if ok else 0
                    ctx["ok"] = ok
                    ctx["grad_status_text"] = "ĐỦ điều kiện tốt nghiệp" if ok else "CHƯA đủ điều kiện tốt nghiệp"
                except Exception:
                    pass

                try:
                    val_fee = str(ctx.get("tuition_due", "")).strip().lower()
                    fee_missing = val_fee in {"1", "y", "yes", "true"}
                    ctx["tuition_due"] = 1 if fee_missing else 0
                    ctx["tuition_text"] = "Thiếu học phí" if fee_missing else "Đủ học phí"
                except Exception:
                    pass

                # ----- render -----
                try:
                    subject = render_text(self.subject_tpl, ctx).strip()
                except Exception as ex:
                    subject = f"[Lỗi render subject] {ex}"

                try:
                    body_html = render_text(self.body_tpl, ctx)
                    # thay 2 enter bằng </p><p>
                    body_html = body_html.replace("\n\n", "</p><p>")
                    # các enter còn lại thành <br>
                    body_html = body_html.replace("\n", "<br>\n")
                except Exception as ex:
                    body_html = f"<pre style='color:#c00'>[Lỗi render body]\n{ex}</pre>"

                # ----- địa chỉ -----
                to_key = self.to_col or ("email" if "email" in ctx else "Email")
                to_addrs = _split_addrs(ctx.get(to_key))
                cc_addrs = ( _split_addrs(ctx.get(self.cc_col)) if self.cc_col and self.cc_col in ctx else [] ) + self.cc_static
                bcc_addrs = ( _split_addrs(ctx.get(self.bcc_col)) if self.bcc_col and self.bcc_col in ctx else [] ) + self.bcc_static

                # ----- attachments: chung + riêng theo dòng -----
                row_atts = self._resolve_per_row_attachments(ctx)
                final_attachments = list(self.attachments) + row_atts  # chung + riêng

                # ----- From / Reply-To -----
                from_addr = self.smtp_kwargs.get("from_addr") or self.smtp_kwargs.get("user")
                from_name = self.smtp_kwargs.get("from_name") or ""
                reply_to  = self.smtp_kwargs.get("reply_to") or None

                # ----- gửi -----
                try:
                    if not self.dry_run and smtp and to_addrs:
                        send_one(
                            smtp,
                            from_addr=from_addr,
                            from_name=from_name,
                            reply_to=reply_to,
                            to_addrs=to_addrs,
                            subject=subject,
                            html=body_html,
                            attachments=final_attachments or None,
                            cc=cc_addrs or None,
                            bcc=bcc_addrs or None,
                        )
                    if self.callback_on_progress:
                        self.callback_on_progress(idx, total, ctx, "sent", None)
                except Exception as ex:
                    if self.callback_on_progress:
                        self.callback_on_progress(idx, total, ctx, "error", f"{ex}\n{traceback.format_exc()}")

                time.sleep(1.0 / self.rate_limit_per_sec)

        finally:
            try:
                if smtp:
                    smtp.quit()
            except Exception:
                pass
            if self.callback_on_progress:
                self.callback_on_progress(total, total, {}, "done", None)
