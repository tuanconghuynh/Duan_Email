# core/io_utils.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import pandas as pd
from pathlib import Path
try:
    from tkinter import messagebox
except Exception:
    messagebox = None


def read_recipients(path: str):
    """
    Đọc file Excel/CSV -> list[dict]
    Mỗi dòng là một dict {cột: giá trị}
    """
    if not path:
        return []

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {path}")

    # đọc Excel hoặc CSV
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str).fillna("")
    elif path.suffix.lower() == ".csv":
        df = pd.read_csv(path, dtype=str).fillna("")
    else:
        raise ValueError("Chỉ hỗ trợ Excel (.xlsx/.xls) hoặc CSV (.csv)")

    return df.to_dict(orient="records")


def export_excel_template_by_tab(tab_name: str, out_path: str = None):
    """
    Tạo file Excel mẫu cho từng Tab.
    Lưu mặc định tại '<project>/Template_Excel/template_{tab}.xlsx'
    """
    # ===== dữ liệu mẫu =====
    if tab_name == "f1":
        data = {
            "Email": ["sv1@example.com", "sv2@example.com"],
            "Name": ["Nguyễn Văn A", "Trần Thị B"],
        }
    elif tab_name == "f2":
        data = {
            "Email": ["gv1@example.com"],
            "LecturerName": ["PGS. TS. Nguyễn Văn C"],
        }
    elif tab_name == "f3":
            # Tạo 2 dòng mẫu. Nếu muốn 1 dòng thì đổi N=1 và rút gọn AttachFiles tương ứng.
            N = 2
            def rep(x):  # lặp giá trị x cho đủ N phần tử
                return [x] * N

            data = {
                # Người nhận (mỗi người 1 dòng)
                "Email": ["gv1@example.com", "gv2@example.com"],
                "NameTeacher": ["Nguyễn Văn A", "Trần Văn B"],

                # Thông tin chung (dùng rep để có đúng N phần tử)
                "Semester": rep(1),
                "SchoolYear": rep("2025-2026"),
                "Department": rep("Viện Hợp tác & Phát triển Đào tạo"),
                "abbreviation": rep("V.HT-PTĐT"),
                "SchoolName": rep("Trường Đại học Công nghệ TP.HCM (HUTECH)"),

                "FormReport": rep("https://forms.gle/YfVm9coC9hBDWCqDA"),

                # Họp đầu kỳ
                "MeetingDate": rep("16/06/2025"),
                "MeetingTime": rep("19g00, Thứ 2"),
                "MeetLink": rep("https://meet.google.com/skv-xdsp-mzm"),

                "FormConfirm": rep("https://forms.gle/YfVm9coC9hBDWCqDA"),

                # Nhiều file PDF cách nhau dấu ';' — mỗi người 1 chuỗi riêng
                "AttachFiles": [
                    "Template_Excel/pdfs/giangvien1.pdf;Template_Excel/pdfs/lich1.pdf",
                    "Template_Excel/pdfs/giangvien2.pdf",
                ],
            }

    elif tab_name == "f4":
        data = {
            "Email": ["sv3@example.com"],
            "name": ["Họ và tên Học Viên"],
            "student_id": ["MSSV"],
            "is_graduated": ["điều kiện (1=đủ ĐK; 0= k đủ ĐK)"],
            "tuition_due": ["Điều kiện học phí (1= Thiếu HP; 0=đủ học phí)"],
            "exam_month": ["Tháng tốt nghiệp"],
            "exam_year": ["Năm tốt nghiệp"],
            "total_credits": ["Số TC hiện tại"],
            "required_credits": ["Tín chỉ cần thiết"],
            "gpa4": ["Điểm GPA 4.0 hiện tại"],
            "gpa4_max": ["Điểm GPA 4.0 tối đa"],
            "grad_rank": ["Xếp loại tốt nghiệp"],
            "dob": ["Ngày tháng năm sinh HV"],
            "birthplace": ["Nơi sinh HV"],
            "gender": ["Giới tính"],
            "pickup_place": ["phòng/ban, số phòng liên hệ nhận bằng TNTT"],
            "pickup_time": ["Thời gian nhận bằng TNTT/Bảng điểm"],
            "ceremony_month_year": ["Tháng/Năm tổ chức lễ tốt nghiệp"],
            "missing_reasons": ["Lý do thiếu hồ sơ"],
            "missing_docs": ["Danh sách hồ sơ thiếu"],
            "failed_courses": ["Danh sách môn học trượt"],
            "tuition_deadline": ["Thời gian bổ sung học phí"],
            "tuition_portal": ["Trang học viên theo dõi học phí"],
            "contact_dept": ["đơn vị tiếp nhận phản hồi"],
            "contact_email": ["Email phản hồi"],
            "contact_form": ["Link form Phản hồi"],
            "AttachFiles": ["Template_Excel/pdfs/sinhvien1.pdf; "
                            "Template_Excel/pdfs/sinhvien2.pdf"],
        }
    else:
        raise ValueError(f"Chưa có template cho tab {tab_name}")

    # ===== thư mục Template_Excel =====
    base_dir = Path(__file__).resolve().parent.parent
    folder = base_dir / "Template_Excel"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pdfs").mkdir(parents=True, exist_ok=True)  # gợi ý cho AttachFiles

    if not out_path:
        out_path = folder / f"template_{tab_name}.xlsx"
    else:
        out_path = Path(out_path)

    # ===== ghi file =====
    df = pd.DataFrame(data)
    df.to_excel(out_path, index=False)

    # ===== thông báo =====
    if messagebox is not None:
        try:
            messagebox.showinfo("Xuất template",
                                f"Đã tạo file mẫu cho {tab_name.upper()}:\n{out_path}")
        except Exception:
            pass

    return str(out_path)
