import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk, ImageOps
import pillow_heif
import cv2


class HeicStudioApp:
    # Modern Koyu Tema Renk Paleti
    BG_MAIN = "#0f172a"
    BG_PANEL = "#1e293b"
    BG_HOVER = "#334155"
    TEXT_PRIMARY = "#f8fafc"
    TEXT_MUTED = "#94a3b8"
    ACCENT = "#2563eb"
    ACCENT_HOVER = "#1d4ed8"
    DANGER = "#dc2626"
    DANGER_HOVER = "#b91c1c"
    BORDER = "#334155"

    IMAGE_EXTS = (".heic", ".jpg", ".jpeg", ".png", ".webp")
    VIDEO_EXTS = (".mp4", ".hevc", ".mov")

    def __init__(self, root):
        self.root = root
        self.root.title("HEIC Studio — Görüntüleyici & Dönüştürücü")
        self.root.geometry("1080x760")
        self.root.minsize(800, 600)
        self.root.configure(bg=self.BG_MAIN)

        pillow_heif.register_heif_opener()

        self.current_folder = None
        self.media_paths = []
        self.current_index = 0
        self.thumb_widgets = []
        self.current_rotation = 0
        self.fullscreen = False

        self.video_cap = None
        self.video_running = False
        self.video_paused = False
        self.load_token = 0  # Arka plan iş parçacıklarını iptal etmek için

        self._build_ui()
        self._bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        # 1. Üst Araç Çubuğu
        toolbar = tk.Frame(self.root, bg=self.BG_PANEL, height=56, padx=16, pady=10)
        toolbar.pack(fill=tk.X, side=tk.TOP)

        self._make_btn(toolbar, "📁 Klasör Aç", self.load_folder, bg=self.ACCENT, hover=self.ACCENT_HOVER).pack(side=tk.LEFT, padx=(0, 8))
        self._make_btn(toolbar, "🔄 Bu Resmi JPG Yap", self.convert_current_to_jpg).pack(side=tk.LEFT, padx=4)
        self._make_btn(toolbar, "📦 Tüm HEIC'leri Dönüştür", self.batch_convert_heic).pack(side=tk.LEFT, padx=4)

        # Sağ taraf kontrolleri
        self._make_btn(toolbar, "🗑 Sil", self.delete_current, bg=self.DANGER, hover=self.DANGER_HOVER).pack(side=tk.RIGHT, padx=(8, 0))
        self._make_btn(toolbar, "↻ 90°", self.rotate_current).pack(side=tk.RIGHT, padx=4)
        self._make_btn(toolbar, "⛶ Tam Ekran", self.toggle_fullscreen).pack(side=tk.RIGHT, padx=4)

        # 2. Ana Önizleme Alanı
        self.stage_frame = tk.Frame(self.root, bg=self.BG_MAIN)
        self.stage_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        self.image_label = tk.Label(
            self.stage_frame,
            text="Başlamak için 'Klasör Aç' butonuna tıklayın\n(Desteklenenler: HEIC, JPG, PNG, MP4, HEVC)",
            bg=self.BG_MAIN,
            fg=self.TEXT_MUTED,
            font=("Segoe UI", 12),
            justify=tk.CENTER
        )
        self.image_label.pack(fill=tk.BOTH, expand=True)

        # 3. Bilgi Çubuğu
        info_bar = tk.Frame(self.root, bg=self.BG_PANEL, height=32, padx=16)
        info_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.info_label = tk.Label(
            info_bar,
            text="Hazır",
            bg=self.BG_PANEL,
            fg=self.TEXT_MUTED,
            font=("Segoe UI", 9),
            anchor="w"
        )
        self.info_label.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=6)

        self.status_label = tk.Label(
            info_bar,
            text="Kısayollar: ← → Gezin | Space: Video Duraklat | Del: Sil | F11: Tam Ekran",
            bg=self.BG_PANEL,
            fg=self.TEXT_MUTED,
            font=("Segoe UI", 9),
            anchor="e"
        )
        self.status_label.pack(side=tk.RIGHT, pady=6)

        # 4. Alt Galeri Şeridi (Thumbnails)
        gallery_container = tk.Frame(self.root, bg=self.BG_PANEL, height=118)
        gallery_container.pack(fill=tk.X, side=tk.BOTTOM, pady=(0, 1))
        gallery_container.pack_propagate(False)

        self.canvas = tk.Canvas(gallery_container, bg=self.BG_PANEL, height=96, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(gallery_container, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=self.BG_PANEL)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(xscrollcommand=self.scrollbar.set)

        self.canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=(6, 0))
        self.scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        # Fare tekerleği ile yatay kaydırma
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _make_btn(self, parent, text, command, bg=None, hover=None):
        bg = bg or self.BG_HOVER
        hover = hover or "#475569"
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=self.TEXT_PRIMARY,
            activebackground=hover,
            activeforeground=self.TEXT_PRIMARY,
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2"
        )
        btn.bind("<Enter>", lambda e: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
        return btn

    def _bind_shortcuts(self):
        self.root.bind("<Left>", self.previous_image)
        self.root.bind("<Right>", self.next_image)
        self.root.bind("<Delete>", lambda e: self.delete_current())
        self.root.bind("<space>", self.toggle_video_pause)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

    def _on_mousewheel(self, event):
        self.canvas.xview_scroll(int(-1 * (event.delta / 120)), "units")

    # ---------------- KLASÖR & GALERİ YÜKLEME ---------------- #
    def load_folder(self):
        folder_path = filedialog.askdirectory(title="Medya Klasörü Seç")
        if not folder_path:
            return

        self.current_folder = folder_path
        all_exts = self.IMAGE_EXTS + self.VIDEO_EXTS
        self.media_paths = [
            os.path.join(folder_path, f)
            for f in sorted(os.listdir(folder_path))
            if f.lower().endswith(all_exts)
        ]

        self._stop_video()
        self.current_index = 0
        self.current_rotation = 0
        self.load_token += 1
        current_token = self.load_token

        for w in self.scrollable_frame.winfo_children():
            w.destroy()
        self.thumb_widgets.clear()

        if not self.media_paths:
            self.image_label.config(image="", text="Bu klasörde desteklenen resim veya video bulunamadı.")
            self.info_label.config(text="0 dosya")
            return

        # Önce boş yer tutucular oluştur (arayüz donmaz)
        for idx, path in enumerate(self.media_paths):
            lbl = tk.Label(
                self.scrollable_frame,
                text="...",
                bg=self.BG_MAIN,
                fg=self.TEXT_MUTED,
                width=11,
                height=5,
                cursor="hand2",
                bd=2,
                relief=tk.SOLID,
                highlightthickness=0
            )
            lbl.grid(row=0, column=idx, padx=4, pady=4)
            lbl.bind("<Button-1>", lambda e, i=idx: self.select_image(i))
            self.thumb_widgets.append(lbl)

        self.show_current()

        # Küçük resimleri arka planda yükle
        threading.Thread(
            target=self._load_thumbnails_async,
            args=(list(self.media_paths), current_token),
            daemon=True
        ).start()

    def _load_thumbnails_async(self, paths, token):
        for idx, path in enumerate(paths):
            if token != self.load_token:
                return
            ext = os.path.splitext(path)[1].lower()
            try:
                if ext in self.VIDEO_EXTS:
                    self.root.after(0, self._set_video_thumb, idx, token)
                else:
                    with Image.open(path) as img:
                        img = ImageOps.exif_transpose(img)
                        img.thumbnail((84, 84))
                        thumb_img = img.copy()
                    self.root.after(0, self._set_image_thumb, idx, thumb_img, token)
            except Exception:
                self.root.after(0, self._set_error_thumb, idx, token)

    def _set_image_thumb(self, idx, pil_img, token):
        if token != self.load_token or idx >= len(self.thumb_widgets):
            return
        photo = ImageTk.PhotoImage(pil_img)
        lbl = self.thumb_widgets[idx]
        lbl.config(image=photo, text="", width=84, height=84)
        lbl.image = photo

    def _set_video_thumb(self, idx, token):
        if token != self.load_token or idx >= len(self.thumb_widgets):
            return
        self.thumb_widgets[idx].config(text="🎬\nVideo", fg=self.TEXT_PRIMARY)

    def _set_error_thumb(self, idx, token):
        if token != self.load_token or idx >= len(self.thumb_widgets):
            return
        self.thumb_widgets[idx].config(text="Hata", fg=self.DANGER)

    def _highlight_active_thumb(self):
        for idx, lbl in enumerate(self.thumb_widgets):
            if idx == self.current_index:
                lbl.config(bg=self.ACCENT)
            else:
                lbl.config(bg=self.BG_MAIN)

    # ---------------- GÖRÜNTÜLEME & VİDEO ---------------- #
    def show_current(self):
        self._stop_video()

        if not self.media_paths:
            self.image_label.config(image="", text="Gösterilecek medya kalmadı.")
            self.info_label.config(text="0 dosya")
            self.root.title("HEIC Studio")
            return

        file_path = self.media_paths[self.current_index]
        ext = os.path.splitext(file_path)[1].lower()
        file_name = os.path.basename(file_path)
        size_mb = os.path.getsize(file_path) / (1024 * 1024)

        self._highlight_active_thumb()
        self.root.title(f"{self.current_index + 1}/{len(self.media_paths)} — {file_name} | HEIC Studio")

        if ext in self.VIDEO_EXTS:
            self.info_label.config(text=f"{self.current_index + 1}/{len(self.media_paths)} • {file_name} • Video • {size_mb:.2f} MB")
            self._play_video(file_path)
            return

        try:
            with Image.open(file_path) as img:
                img = ImageOps.exif_transpose(img)
                orig_w, orig_h = img.size
                if self.current_rotation != 0:
                    img = img.rotate(-self.current_rotation, expand=True)

                max_w = max(self.stage_frame.winfo_width() - 20, 700)
                max_h = max(self.stage_frame.winfo_height() - 20, 500)
                img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img.copy())

            self.image_label.config(image=photo, text="")
            self.image_label.image = photo
            self.info_label.config(
                text=f"{self.current_index + 1}/{len(self.media_paths)} • {file_name} • {orig_w}x{orig_h} • {size_mb:.2f} MB"
            )
        except Exception as e:
            self.image_label.config(image="", text=f"Dosya açılamadı:\n{e}")

    def _play_video(self, path):
        self.video_cap = cv2.VideoCapture(path)
        if not self.video_cap.isOpened():
            self.image_label.config(image="", text="Video açılamadı.")
            return
        self.video_running = True
        self.video_paused = False
        self._show_next_frame()

    def _show_next_frame(self):
        if not self.video_running or not self.video_cap:
            return
        if self.video_paused:
            self.root.after(100, self._show_next_frame)
            return

        ret, frame = self.video_cap.read()
        if not ret:
            # Videoyu başa sar
            self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.root.after(30, self._show_next_frame)
            return

        # En-boy oranını koruyarak yeniden boyutlandır
        max_w = max(self.stage_frame.winfo_width() - 20, 700)
        max_h = max(self.stage_frame.winfo_height() - 20, 500)
        h, w = frame.shape[:2]
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w * scale), int(h * scale)

        frame = cv2.resize(frame, (new_w, new_h))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        photo = ImageTk.PhotoImage(image=Image.fromarray(frame))

        self.image_label.config(image=photo, text="")
        self.image_label.image = photo
        self.root.after(30, self._show_next_frame)

    def _stop_video(self):
        self.video_running = False
        self.video_paused = False
        if self.video_cap:
            self.video_cap.release()
            self.video_cap = None

    def toggle_video_pause(self, event=None):
        if self.video_running:
            self.video_paused = not self.video_paused

    # ---------------- DÖNÜŞTÜRME (HEIC -> JPG) ---------------- #
    def convert_current_to_jpg(self):
        if not self.media_paths:
            return
        file_path = self.media_paths[self.current_index]
        ext = os.path.splitext(file_path)[1].lower()
        if ext in self.VIDEO_EXTS:
            messagebox.showinfo("Bilgi", "Video dosyaları JPG'ye dönüştürülemez.")
            return

        default_name = os.path.splitext(os.path.basename(file_path))[0] + ".jpg"
        save_path = filedialog.asksaveasfilename(
            defaultextension=".jpg",
            initialfile=default_name,
            filetypes=[("JPEG Resmi", "*.jpg"), ("PNG Resmi", "*.png")]
        )
        if not save_path:
            return

        try:
            with Image.open(file_path) as img:
                img = ImageOps.exif_transpose(img)
                if self.current_rotation != 0:
                    img = img.rotate(-self.current_rotation, expand=True)
                if save_path.lower().endswith(".jpg"):
                    img.convert("RGB").save(save_path, "JPEG", quality=92)
                else:
                    img.save(save_path, "PNG")
            messagebox.showinfo("Başarılı", f"Kaydedildi:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Hata", f"Dönüştürme başarısız:\n{e}")

    def batch_convert_heic(self):
        heic_files = [p for p in self.media_paths if p.lower().endswith(".heic")]
        if not heic_files:
            messagebox.showinfo("Bilgi", "Açık klasörde .HEIC dosyası bulunamadı.")
            return

        out_dir = filedialog.askdirectory(title="Dönüştürülen JPG Dosyaları Nereye Kaydedilsin?")
        if not out_dir:
            return

        self.info_label.config(text=f"Toplu dönüştürme başlatıldı ({len(heic_files)} dosya)...")

        def worker():
            converted = 0
            for idx, path in enumerate(heic_files, start=1):
                try:
                    name = os.path.splitext(os.path.basename(path))[0] + ".jpg"
                    out_path = os.path.join(out_dir, name)
                    with Image.open(path) as img:
                        img = ImageOps.exif_transpose(img)
                        img.convert("RGB").save(out_path, "JPEG", quality=92)
                    converted += 1
                    self.root.after(0, lambda i=idx: self.info_label.config(
                        text=f"Dönüştürülüyor: {i}/{len(heic_files)}..."
                    ))
                except Exception:
                    pass
            self.root.after(0, lambda: self._on_batch_done(converted, len(heic_files), out_dir))

        threading.Thread(target=worker, daemon=True).start()

    def _on_batch_done(self, converted, total, out_dir):
        self.show_current()
        messagebox.showinfo("Tamamlandı", f"{converted}/{total} HEIC dosyası JPG olarak kaydedildi.\nKlasör: {out_dir}")

    # ---------------- GEZİNME, DÖNDÜRME, SİLME ---------------- #
    def select_image(self, index):
        self.current_index = index
        self.current_rotation = 0
        self.show_current()

    def next_image(self, event=None):
        if self.media_paths and self.current_index < len(self.media_paths) - 1:
            self.current_index += 1
            self.current_rotation = 0
            self.show_current()

    def previous_image(self, event=None):
        if self.media_paths and self.current_index > 0:
            self.current_index -= 1
            self.current_rotation = 0
            self.show_current()

    def rotate_current(self):
        if not self.media_paths:
            return
        self.current_rotation = (self.current_rotation + 90) % 360
        self.show_current()

    def delete_current(self):
        if not self.media_paths:
            return

        file_path = self.media_paths[self.current_index]
        confirm = messagebox.askyesno(
            "Kalıcı Silme Onayı",
            f"'{os.path.basename(file_path)}' dosyası kalıcı olarak silinecek.\nDevam etmek istiyor musun?"
        )
        if not confirm:
            return

        self._stop_video()
        try:
            os.remove(file_path)
            del self.media_paths[self.current_index]

            # İlgili thumbnail'i kaldır ve kalanların indekslerini güncelle
            removed_lbl = self.thumb_widgets.pop(self.current_index)
            removed_lbl.destroy()
            for new_idx, lbl in enumerate(self.thumb_widgets):
                lbl.grid(row=0, column=new_idx, padx=4, pady=4)
                lbl.bind("<Button-1>", lambda e, i=new_idx: self.select_image(i))

            if self.current_index >= len(self.media_paths):
                self.current_index = max(0, len(self.media_paths) - 1)

            self.current_rotation = 0
            self.show_current()
        except Exception as e:
            messagebox.showerror("Hata", f"Dosya silinemedi:\n{e}")

    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def exit_fullscreen(self, event=None):
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)

    def on_close(self):
        self.load_token += 1
        self._stop_video()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = HeicStudioApp(root)
    root.mainloop()
