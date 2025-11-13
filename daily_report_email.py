# daily_report_email.py
import os
import sys
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from pathlib import Path
import argparse

SENDER = "vuquockhanhdz@gmail.com"
APP_PASSWORD = "vexw cqyn tfqw zbma"
RECEIVER = "khanhvq22416c@st.uel.edu.vn "   
CC = "" 

def today_str():
    return datetime.now().strftime("%d/%m/%Y")

def is_today(path: Path) -> bool:
    """Kiểm tra folder/file có mtime thuộc 'hôm nay' theo local date."""
    try:
        mtime = datetime.fromtimestamp(path.stat().st_mtime)
        return mtime.date() == datetime.now().date()
    except Exception:
        return False

def list_students_today(base_dir: Path, bucket: str) -> list[str]:
    """
    base_dir/
      ├─ profiled/
      │   └─ <Tên học sinh>/  (mtime ~ thời điểm lưu)
      └─ double_check/
          └─ <Tên học sinh>/
    Trả về danh sách tên HS được cập nhật 'hôm nay' trong bucket chỉ định.
    """
    folder = base_dir / bucket
    if not folder.exists():
        return []
    names = []
    for child in folder.iterdir():
        if child.is_dir() and is_today(child):
            names.append(child.name)
        elif child.is_dir():
            stxt = child / "scores.txt"
            if stxt.exists() and is_today(stxt):
                names.append(child.name)
    names = sorted(set(names))
    return names

def build_mail_body_valid(names: list[str]) -> tuple[str, str]:
    subject = "Xác Nhận Hồ Sơ Học Bạ Đã Chính Xác"
    d = today_str()
    body = f"""Kính gửi Phòng Tuyển Sinh Công Tác Sinh Viên,

Dưới đây là danh sách các thí sinh có hồ sơ học bạ đã được xác nhận là chính xác trong ngày {d}:

""" + "\n".join(f"{name}" for name in names) + """

Chúng tôi đã kiểm tra và xác nhận rằng hồ sơ của các thí sinh trên là chính xác và không cần thêm bất kỳ bước xác minh nào khác. Vui lòng tiếp tục xử lý hồ sơ theo quy trình tuyển sinh thông thường.

Trân trọng,
"""
    return subject, body

def build_mail_body_invalid(names: list[str]) -> tuple[str, str]:
    subject = "Yêu Cầu Xác Minh Bổ Sung Hồ Sơ Học Bạ"
    d = today_str()
    body = f"""Kính gửi Phòng Tuyển Sinh Công Tác Sinh Viên,

Dưới đây là danh sách các thí sinh có hồ sơ học bạ cần xác minh thêm trong ngày {d}:

""" + "\n".join(f"{name}" for name in names) + """

Chúng tôi đã phát hiện một số thông tin không chính xác trong hồ sơ của các thí sinh trên. Để đảm bảo tính chính xác và đầy đủ của hồ sơ, xin vui lòng liên hệ với thí sinh để yêu cầu cung cấp thêm tài liệu hoặc thông tin cần thiết.

Trân trọng,
"""
    return subject, body

def send_mail(subject: str, body: str, sender: str, app_password: str, to_addr: str, cc_addr: str = ""):
    if not sender or not app_password or not to_addr:
        raise RuntimeError("Thiếu cấu hình SENDER_EMAIL / GMAIL_APP_PASSWORD / CTSV_EMAIL (biến môi trường).")

    recipients = [to_addr]
    if cc_addr:
        recipients.append(cc_addr)

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_addr
    if cc_addr:
        msg["Cc"] = cc_addr

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, app_password)
        server.sendmail(sender, recipients, msg.as_string())

def main():
    parser = argparse.ArgumentParser(description="Gửi báo cáo CTSV theo 2 luồng (profiled/double_check) trong ngày.")
    parser.add_argument("--base", default=".", help="Thư mục gốc dự án (mặc định là thư mục hiện tại).")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ in danh sách, không gửi mail.")
    args = parser.parse_args()

    base_dir = Path(args.base).resolve()
    profiled_names = list_students_today(base_dir, "profiled")
    invalid_names = list_students_today(base_dir, "double_check")

    print(f"[INFO] Hôm nay - profiled: {profiled_names}")
    print(f"[INFO] Hôm nay - double_check: {invalid_names}")

    # Gửi email luồng chính xác
    if profiled_names:
        subject, body = build_mail_body_valid(profiled_names)
        if args.dry_run:
            print("\n--- MAIL (CHÍNH XÁC) ---")
            print("Subject:", subject)
            print(body)
        else:
            send_mail(subject, body, SENDER, APP_PASSWORD, RECEIVER, CC)
            print("[OK] Đã gửi email luồng CHÍNH XÁC.")

    if invalid_names:
        subject, body = build_mail_body_invalid(invalid_names)
        if args.dry_run:
            print("\n--- MAIL (KHÔNG CHÍNH XÁC) ---")
            print("Subject:", subject)
            print(body)
        else:
            send_mail(subject, body, SENDER, APP_PASSWORD, RECEIVER, CC)
            print("[OK] Đã gửi email luồng KHÔNG CHÍNH XÁC.")

    if not profiled_names and not invalid_names:
        print("[INFO] Không có hồ sơ mới hôm nay. Không gửi email.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("[ERROR]", e)
        sys.exit(1)
