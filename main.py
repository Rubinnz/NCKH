import os, shutil, tkinter as tk
from tkinter import messagebox, filedialog
from tkinter import ttk
from PIL import Image, ImageTk, ImageDraw
from post_processing import ImageTextExtractor
from crop_table import ImageProcessor

APP_BG = "#f7f9fc"

class StudentInfoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hệ thống trích xuất & đối soát điểm học bạ")
        self.geometry("980x760")
        self.configure(bg=APP_BG)
        self._setup_style()

        self.preview_index = 0
        self._preview_photo = None

        self._build_ui()
        self.ocr_scores = None
        self.has_diff = False
        self.diff_rows = []

    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except:
            pass
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Hdr.TLabel", font=("Segoe UI Semibold", 12))
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("TEntry", font=("Segoe UI", 10))
        style.configure("TFrame", background=APP_BG)
        style.configure("Card.TLabelframe", background=APP_BG, padding=16)
        style.configure("Card.TLabelframe.Label", font=("Segoe UI Semibold", 11))

    def _build_ui(self):
        container = ttk.Frame(self); container.pack(fill="both", expand=True, padx=16, pady=16)

        left = ttk.Frame(container); left.pack(side="left", fill="y", padx=(0,12))
        left.configure(width=380)
        left.pack_propagate(False)

        info = ttk.Labelframe(left, text="Thông tin học sinh", style="Card.TLabelframe")
        info.pack(fill="x", pady=(0,12))
        self.full_name = tk.StringVar()
        self.email = tk.StringVar()
        ttk.Label(info, text="Họ và tên:", style="Hdr.TLabel").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        ttk.Entry(info, textvariable=self.full_name, width=32).grid(row=0, column=1, sticky="w", padx=6, pady=6)

        ttk.Label(info, text="Gmail:", style="Hdr.TLabel").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        ttk.Entry(info, textvariable=self.email, width=32).grid(row=1, column=1, sticky="w", padx=6, pady=6)

        scores_box = ttk.Labelframe(left, text="Nhập điểm", style="Card.TLabelframe")
        scores_box.pack(fill="x", pady=(0,12))
        subjects = ['Toán', 'Vật lý', 'Hóa học', 'Ngữ văn', 'Ngoại ngữ']
        classes = ['Lớp 10', 'Lớp 11', 'Lớp 12']
        self.scores = [tk.StringVar() for _ in range(15)]
        ttk.Label(scores_box, text="Môn/Khối").grid(row=0, column=0, padx=6, pady=6)
        for j, cl in enumerate(classes):
            ttk.Label(scores_box, text=cl).grid(row=0, column=j+1, padx=6, pady=6)
        for i, sub in enumerate(subjects):
            ttk.Label(scores_box, text=sub).grid(row=i+1, column=0, sticky="e", padx=6, pady=4)
            for j in range(3):
                ttk.Entry(scores_box, textvariable=self.scores[i*3+j], width=8)\
                   .grid(row=i+1, column=j+1, padx=4, pady=4)

        files_box = ttk.Labelframe(left, text="Ảnh học bạ", style="Card.TLabelframe")
        files_box.pack(fill="x")
        self.img_vars = [tk.StringVar() for _ in range(3)]
        files_box.columnconfigure(0, weight=0)
        files_box.columnconfigure(1, weight=1)
        files_box.columnconfigure(2, weight=0)
        for i, cl in enumerate(classes):
            ttk.Label(files_box, text=f"{cl}:").grid(row=i, column=0, sticky="e", padx=6, pady=6)
            ttk.Entry(files_box, textvariable=self.img_vars[i])\
               .grid(row=i, column=1, padx=6, pady=6, sticky="we")
            ttk.Button(files_box, text="Chọn ảnh",
                       command=lambda idx=i: self.browse_image(idx))\
               .grid(row=i, column=2, padx=6, pady=6, sticky="e")

        action = ttk.Frame(left); action.pack(fill="x", pady=12)
        ttk.Button(action, text="Kiểm tra & OCR", command=self.submit).pack(side="left", padx=(0,8))
        self.send_button = ttk.Button(action, text="Gửi kết quả", command=self.save_results, state="disabled")
        self.send_button.pack(side="left")

        self.progress = ttk.Progressbar(left, mode="determinate", length=260)
        self.progress.pack(fill="x", pady=(8,0))

        diff_box = ttk.Labelframe(left, text="Môn có điểm số khác biệt", style="Card.TLabelframe")
        diff_box.pack(fill="both", pady=(12,0), expand=True)
        self.diff_text = tk.Text(diff_box, height=10, wrap="word")
        self.diff_text.pack(fill="both", expand=True)
        self.diff_text.insert("1.0", "Chưa có dữ liệu. Hãy bấm 'Kiểm tra & OCR'.")
        self.diff_text.config(state="disabled")

        right = ttk.Labelframe(container, text="Xem trước ảnh", style="Card.TLabelframe")
        right.pack(side="left", fill="both", expand=True)

        nav = ttk.Frame(right); nav.pack(side="top", fill="x")
        self.btn_prev = ttk.Button(nav, text="◀", width=3, command=self.prev_image); self.btn_prev.pack(side="left", padx=(0,8))
        self.page_label = ttk.Label(nav, text="1 / 3", style="Hdr.TLabel"); self.page_label.pack(side="left")
        self.btn_next = ttk.Button(nav, text="▶", width=3, command=self.next_image); self.btn_next.pack(side="left", padx=8)

        self.preview_canvas = ttk.Label(right)
        self.preview_canvas.pack(fill="both", expand=True, pady=(8,0))
        right.bind("<Configure>", lambda e: self._on_preview_resize())
        self.preview_canvas.bind("<Configure>", lambda e: self._on_preview_resize())

        self.status = ttk.Label(self, text="Sẵn sàng.", anchor="w")
        self.status.pack(fill="x", padx=16, pady=(0,8))

        self.show_preview(self.preview_index)

    def _get_unique_path(self, folder, file_name):
        name, ext = os.path.splitext(file_name)
        i = 1
        candidate = os.path.join(folder, file_name)
        while os.path.exists(candidate):
            candidate = os.path.join(folder, f"{name}_{i}{ext}"); i += 1
        return candidate

    def _on_preview_resize(self):
        self.show_preview(self.preview_index)

    def prev_image(self):
        self.preview_index = (self.preview_index - 1) % 3
        self.show_preview(self.preview_index)

    def next_image(self):
        self.preview_index = (self.preview_index + 1) % 3
        self.show_preview(self.preview_index)

    def show_preview(self, index: int):
        self.page_label.config(text=f"{index+1} / 3")
        w = max(200, self.preview_canvas.winfo_width() - 12)
        h = max(160, self.preview_canvas.winfo_height() - 12)
        path = self.img_vars[index].get().strip()

        if not path or not os.path.exists(path):
            img = Image.new("RGB", (w, h), (245, 245, 245))
            msg = "Chưa chọn ảnh"
            draw = ImageDraw.Draw(img)
            tw = draw.textlength(msg)
            draw.text(((w - tw)//2, h//2 - 10), msg, fill=(120,120,120))
        else:
            raw = Image.open(path); rw, rh = raw.size
            ratio = min(w/max(1, rw), h/max(1, rh))
            nw, nh = int(rw*ratio), int(rh*ratio)
            scaled = raw.resize((nw, nh), Image.Resampling.LANCZOS)
            img = Image.new("RGB", (w, h), (255,255,255))
            img.paste(scaled, ((w - nw)//2, (h - nh)//2))

        self._preview_photo = ImageTk.PhotoImage(img)
        self.preview_canvas.config(image=self._preview_photo)

    def browse_image(self, idx):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files","*.jpg;*.jpeg;*.png")])
        if not file_path: return
        os.makedirs("Images", exist_ok=True)
        file_name = os.path.basename(file_path)
        dest = os.path.join("Images", file_name)

        try:
            if os.path.exists(dest):
                try:
                    if os.path.samefile(file_path, dest):
                        self.img_vars[idx].set(dest); self.preview_index = idx; self.show_preview(idx); return
                except Exception:
                    pass
                dest = self._get_unique_path("Images", file_name)

            shutil.copy2(file_path, dest)
            self.img_vars[idx].set(dest)
            self.preview_index = idx
            self.show_preview(idx)
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể sao chép ảnh: {e}")

    def submit(self):
        if not self.full_name.get().strip():
            messagebox.showerror("Lỗi", "Chưa nhập Họ và tên"); return
        if not self.email.get().strip():
            messagebox.showerror("Lỗi", "Chưa nhập Gmail"); return
        if any(img.get().strip()=="" for img in self.img_vars):
            messagebox.showerror("Lỗi", "Vui lòng chọn đủ 3 ảnh học bạ"); return

        scores_10 = [self.scores[i].get() for i in range(0,15,3)]
        scores_11 = [self.scores[i].get() for i in range(1,15,3)]
        scores_12 = [self.scores[i].get() for i in range(2,15,3)]
        if not all(self.is_number(s) for s in (scores_10+scores_11+scores_12)):
            messagebox.showerror("Lỗi", "Điểm số không hợp lệ (chỉ số)"); return

        img_paths = [v.get() for v in self.img_vars]
        self.progress.configure(value=0, maximum=3)
        ocr_scores = [[] for _ in range(3)]
        for i, path in enumerate(img_paths):
            try:
                self.status.config(text=f"Đang xử lý {path} ..."); self.update_idletasks()
                processor = ImageProcessor(path); processor.process_image()
                cropped_pil = processor.get_processed_image_pil()

                extractor = ImageTextExtractor(cropped_pil)     
                scores = extractor.extract_scores()
                ocr_scores[i].extend(scores)
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể xử lý ảnh {path}:\n{e}")
                self.status.config(text="Lỗi OCR."); return
            finally:
                self.progress.step(1); self.update_idletasks()

        self.ocr_scores = ocr_scores

        diff_msg, self.has_diff, self.diff_rows = self._calc_differences(scores_10, scores_11, scores_12, ocr_scores)
        messagebox.showinfo("Khác biệt (CN)", diff_msg)
        self.diff_text.config(state="normal"); self.diff_text.delete("1.0","end"); self.diff_text.insert("1.0", diff_msg); self.diff_text.config(state="disabled")

        self.send_button.config(state="normal")
        self.status.config(text="Hoàn tất OCR & so sánh.")

    def _calc_differences(self, s10, s11, s12, ocr):
        """Trả về (text, has_diff, rows). rows: [(class, subject, typed, ocr), ...] chỉ các dòng khác biệt."""
        subs = ['Toán','Vật lý','Hóa học','Ngữ văn','Ngoại ngữ']
        classes = ["Lớp 10","Lớp 11","Lớp 12"]
        cn_idx = [2,5,8,11,14]

        lines = []
        rows = []

        for i, sub in enumerate(subs):
            # Lớp 10
            o10 = ocr[0][cn_idx[i]] if len(ocr[0]) > cn_idx[i] else ""
            if str(s10[i]) != str(o10):
                lines.append(f"- {classes[0]} / {sub}: Nhập={s10[i]} | OCR={o10}")
                rows.append((classes[0], sub, str(s10[i]), str(o10)))
            # Lớp 11
            o11 = ocr[1][cn_idx[i]] if len(ocr[1]) > cn_idx[i] else ""
            if str(s11[i]) != str(o11):
                lines.append(f"- {classes[1]} / {sub}: Nhập={s11[i]} | OCR={o11}")
                rows.append((classes[1], sub, str(s11[i]), str(o11)))
            # Lớp 12
            o12 = ocr[2][cn_idx[i]] if len(ocr[2]) > cn_idx[i] else ""
            if str(s12[i]) != str(o12):
                lines.append(f"- {classes[2]} / {sub}: Nhập={s12[i]} | OCR={o12}")
                rows.append((classes[2], sub, str(s12[i]), str(o12)))

        text = "\n".join(lines) if lines else "Không có khác biệt — tất cả điểm nhập khớp với OCR."
        return text, bool(lines), rows

    def save_results(self):
        if not self.ocr_scores:
            messagebox.showwarning("Chưa có OCR", "Hãy chạy Kiểm tra & OCR trước."); return

        student_name = self.full_name.get().strip()
        email = self.email.get().strip()
        try:
            scores = [float(s.get()) for s in self.scores]
        except Exception:
            messagebox.showerror("Lỗi", "Điểm nhập chứa giá trị không hợp lệ."); return

        img_paths = [v.get() for v in self.img_vars]

        dest_folder = "double_check" if self.has_diff else "profiled"
        question = (
            "Có khác biệt. Bạn có chắc muốn gửi kết quả không?"
            if dest_folder == "double_check"
            else "Điểm khớp. Bạn có muốn gửi kết quả không?"
        )
        if not messagebox.askyesno("Xác nhận", question):
            return

        try:
            self.save_student_info(dest_folder, student_name, scores, img_paths)

            if self.has_diff and self.diff_rows:
                try:
                    self._append_diffs_to_excel(
                        excel_path="double_check.xlsx",
                        student_name=student_name,
                        email=email,
                        rows=self.diff_rows
                    )
                except Exception as e:
                    messagebox.showwarning("Excel", f"Không thể ghi Excel: {e}")

            self.status.config(text=f"Đã lưu vào {dest_folder}/")
            messagebox.showinfo("Hoàn tất", "Đã lưu kết quả.")
            self._clear_form() 
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lưu kết quả: {e}")

    def _append_diffs_to_excel(self, excel_path: str, student_name: str, email: str, rows):
        try:
            from openpyxl import Workbook, load_workbook
        except Exception:
            csv_path = os.path.splitext(excel_path)[0] + ".csv"
            with open(csv_path, "a", encoding="utf-8", newline="") as f:
                import csv
                writer = csv.writer(f)
                if os.path.getsize(csv_path) == 0:
                    writer.writerow(["Tên", "Gmail", "Khối", "Môn học", "Điểm nhập", "Điểm OCR"])
                for cl, subj, typed, ocr in rows:
                    writer.writerow([student_name, email, cl, subj, typed, ocr])
            return

        if os.path.exists(excel_path):
            wb = load_workbook(excel_path)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "double_check"
            ws.append(["Tên", "Gmail", "Khối", "Môn học", "Điểm nhập", "Điểm OCR"])

        for cl, subj, typed, ocr in rows:
            ws.append([student_name, email, cl, subj, typed, ocr])

        wb.save(excel_path)

    def save_student_info(self, folder, student_name, scores, img_paths):
        os.makedirs(folder, exist_ok=True)
        student_folder = os.path.join(folder, student_name); os.makedirs(student_folder, exist_ok=True)

        for p in img_paths:
            shutil.copy(p, os.path.join(student_folder, os.path.basename(p)))

        with open(os.path.join(student_folder, "scores.txt"), "w", encoding="utf-8") as f:
            f.write("Điểm nhập:\n")
            f.write("Lớp 10: " + ", ".join(str(scores[i]) for i in [0,3,6,9,12]) + "\n")
            f.write("Lớp 11: " + ", ".join(str(scores[i]) for i in [1,4,7,10,13]) + "\n")
            f.write("Lớp 12: " + ", ".join(str(scores[i]) for i in [2,5,8,11,14]) + "\n\n")
            f.write("Điểm hệ thống nhận diện:\n")
            f.write("Lớp 10: " + ", ".join(str(x) for x in self.ocr_scores[0][2::3]) + "\n")
            f.write("Lớp 11: " + ", ".join(str(x) for x in self.ocr_scores[1][2::3]) + "\n")
            f.write("Lớp 12: " + ", ".join(str(x) for x in self.ocr_scores[2][2::3]) + "\n")

    def _clear_form(self):
        self.full_name.set("")
        self.email.set("")
        for s in self.scores: s.set("")
        for v in self.img_vars: v.set("")
        self.send_button.config(state="disabled")
        self.preview_index = 0
        self._preview_photo = None
        self.ocr_scores = None 
        self.has_diff = False
        self.diff_rows = []

        self.show_preview(0)
        self.progress.configure(value=0)
        self.diff_text.config(state="normal")
        self.diff_text.delete("1.0", "end")
        self.diff_text.insert("1.0", "Chưa có dữ liệu. Hãy bấm 'Kiểm tra & OCR'.")
        self.diff_text.config(state="disabled")
        self.status.config(text="Sẵn sàng.")

    @staticmethod
    def is_number(v):
        try:
            float(v); return True
        except:
            return False

if __name__ == "__main__":
    StudentInfoApp().mainloop()
