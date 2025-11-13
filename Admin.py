import os, shutil
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

BASE_PENDING = "double_check"
BASE_OK = "profiled"

class Reviewer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Duyệt hồ sơ OCR")
        self.geometry("1000x700")
        self._setup_style()
        self._build_ui()
        self._load_folders()

    def _setup_style(self):
        style = ttk.Style(self)
        try: style.theme_use("clam")
        except: pass
        style.configure("TFrame", padding=8)
        style.configure("TButton", font=("Segoe UI",10))
        style.configure("TLabel", font=("Segoe UI",10))
        style.configure("Hdr.TLabel", font=("Segoe UI Semibold",11))

    def _build_ui(self):
        root = ttk.Frame(self); root.pack(fill="both", expand=True)
        left = ttk.Frame(root); left.pack(side="left", fill="y")
        right = ttk.Frame(root); right.pack(side="left", fill="both", expand=True, padx=(8,0))

        ttk.Label(left, text="Hồ sơ cần duyệt", style="Hdr.TLabel").pack(anchor="w")
        self.listbox_folders = tk.Listbox(left, width=28, height=25)
        self.listbox_folders.pack(fill="y", pady=(4,8))
        self.listbox_folders.bind("<<ListboxSelect>>", self._on_folder_select)

        btns = ttk.Frame(left); btns.pack(fill="x")
        ttk.Button(btns, text="Chấp nhận", command=self._accept).pack(fill="x", pady=2)
        ttk.Button(btns, text="Không chấp nhận (xoá)", command=self._reject).pack(fill="x", pady=2)

        self.info = ttk.Label(right, text="— Chọn hồ sơ để xem chi tiết —", style="Hdr.TLabel")
        self.info.pack(anchor="w")

        self.files_list = tk.Listbox(right, height=6); self.files_list.pack(fill="x", pady=(4,8))
        self.files_list.bind("<<ListboxSelect>>", self._on_file_select)

        self.text_content = tk.Text(right, height=8); self.text_content.pack(fill="x")
        self.img_frame = ttk.Frame(right); self.img_frame.pack(fill="both", expand=True, pady=(8,0))

    def _load_folders(self):
        self.listbox_folders.delete(0, tk.END)
        os.makedirs(BASE_PENDING, exist_ok=True)
        os.makedirs(BASE_OK, exist_ok=True)
        for folder in sorted(os.listdir(BASE_PENDING)):
            if os.path.isdir(os.path.join(BASE_PENDING, folder)):
                self.listbox_folders.insert(tk.END, folder)

    def _on_folder_select(self, _=None):
        sel = self.listbox_folders.get(tk.ANCHOR)
        if not sel: return
        folder_path = os.path.join(BASE_PENDING, sel)
        self.files_list.delete(0, tk.END)
        for f in sorted(os.listdir(folder_path)):
            self.files_list.insert(tk.END, f)
        self.text_content.delete("1.0", tk.END)
        for w in self.img_frame.winfo_children(): w.destroy()
        self.info.config(text=f"Hồ sơ: {sel}")

    def _on_file_select(self, _=None):
        folder = self.listbox_folders.get(tk.ANCHOR)
        file = self.files_list.get(tk.ANCHOR)
        if not (folder and file): return
        path = os.path.join(BASE_PENDING, folder, file)
        for w in self.img_frame.winfo_children(): w.destroy()
        if path.lower().endswith((".png",".jpg",".jpeg",".gif",".bmp")):
            try:
                img = Image.open(path); img.thumbnail((500,600))
                tkimg = ImageTk.PhotoImage(img)
                lbl = ttk.Label(self.img_frame, image=tkimg); lbl.image = tkimg; lbl.pack()
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không xem được ảnh: {e}")
        elif path.lower().endswith(".txt"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.text_content.delete("1.0", tk.END)
                    self.text_content.insert("1.0", f.read())
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không đọc được file: {e}")

    def _accept(self):
        sel = self.listbox_folders.get(tk.ANCHOR)
        if not sel: return
        src = os.path.join(BASE_PENDING, sel)
        dst = os.path.join(BASE_OK, sel)
        try:
            if os.path.exists(dst): shutil.rmtree(dst)
            shutil.move(src, dst)
            self._load_folders()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể chuyển thư mục: {e}")

    def _reject(self):
        sel = self.listbox_folders.get(tk.ANCHOR)
        if not sel: return
        try:
            shutil.rmtree(os.path.join(BASE_PENDING, sel))
            self._load_folders()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xoá: {e}")

if __name__ == "__main__":
    Reviewer().mainloop()
