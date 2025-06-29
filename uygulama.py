import tkinter as tk
from tkinter import filedialog, Canvas, Scrollbar, Frame, messagebox
from PIL import Image, ImageTk
import pillow_heif
import os
import cv2

class HeicGalleryViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("HEIC Galeri Görüntüleyici")
        self.root.geometry("900x700")

        pillow_heif.register_heif_opener()

        self.image_paths = []
        self.current_index = 0
        self.thumbnail_images = []

        self.video_cap = None
        self.video_running = False

        # Büyük resim
        self.image_label = tk.Label(self.root)
        self.image_label.pack(pady=10)

        # Sil butonu
        tk.Button(self.root, text="Bu Resmi Sil", command=self.delete_image, fg="red").pack(pady=5)

        # Galeri (küçük resimler)
        gallery_frame = Frame(self.root)
        gallery_frame.pack(fill=tk.X)

        self.canvas = Canvas(gallery_frame, height=120)
        self.scrollbar = Scrollbar(gallery_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.scrollable_frame = Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(xscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="top", fill="x")
        self.scrollbar.pack(side="bottom", fill="x")

        # Klasör seçme butonu
        tk.Button(self.root, text="Klasör Seç", command=self.load_folder).pack(pady=5)

        # Kısayollar
        self.root.bind("<Left>", self.previous_image)
        self.root.bind("<Right>", self.next_image)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        self.fullscreen = False

    def load_folder(self):
        folder_path = filedialog.askdirectory()
        if not folder_path:
            return

        self.image_paths = [
            os.path.join(folder_path, f)
            for f in sorted(os.listdir(folder_path))
            if f.lower().endswith((".heic", ".jpg", ".jpeg", ".png", ".mp4", ".hevc"))
        ]

        if not self.image_paths:
            self.root.title("Bu klasörde resim veya video yok.")
            return

        self.current_index = 0
        self.thumbnail_images.clear()

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        for index, path in enumerate(self.image_paths):
            try:
                ext = os.path.splitext(path)[1].lower()
                if ext in [".mp4", ".hevc"]:
                    thumb = tk.Label(self.scrollable_frame, text="[Video]", bg="gray", width=12, height=6, cursor="hand2")
                else:
                    with Image.open(path) as img:
                        img.thumbnail((100, 100))
                        thumb = ImageTk.PhotoImage(img.copy())
                        thumb_label = tk.Label(self.scrollable_frame, image=thumb, cursor="hand2")
                        thumb_label.image = thumb
                        thumb_label.grid(row=0, column=index, padx=5)
                        thumb_label.bind("<Button-1>", lambda e, idx=index: self.select_image(idx))
                        continue

                thumb.grid(row=0, column=index, padx=5)
                thumb.bind("<Button-1>", lambda e, idx=index: self.select_image(idx))
            except Exception as e:
                print(f"Hata ({path}): {e}")

        self.show_image()

    def show_image(self):
        if not self.image_paths:
            self.image_label.config(image='')
            self.root.title("Resim yok")
            return

        file_path = self.image_paths[self.current_index]
        ext = os.path.splitext(file_path)[1].lower()

        if ext in [".mp4", ".hevc"]:
            self.play_video(file_path)
            return

        if self.video_running and self.video_cap:
            self.video_running = False
            self.video_cap.release()

        try:
            with Image.open(file_path) as img:
                img.thumbnail((800, 600))
                photo = ImageTk.PhotoImage(img.copy())

            self.image_label.config(image=photo)
            self.image_label.image = photo
            self.root.title(f"{self.current_index + 1}/{len(self.image_paths)}: {os.path.basename(file_path)}")
        except Exception as e:
            self.root.title(f"Hata: {e}")

    def play_video(self, path):
        if self.video_running and self.video_cap:
            self.video_running = False
            self.video_cap.release()

        self.video_cap = cv2.VideoCapture(path)
        if not self.video_cap.isOpened():
            self.root.title("Video açılamadı.")
            return

        self.video_running = True
        self.show_next_frame()

    def show_next_frame(self):
        if not self.video_running or not self.video_cap:
            return

        ret, frame = self.video_cap.read()
        if not ret:
            self.video_cap.release()
            self.video_running = False
            return

        frame = cv2.resize(frame, (800, 600))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame)
        photo = ImageTk.PhotoImage(image=img)

        self.image_label.config(image=photo)
        self.image_label.image = photo

        self.root.after(30, self.show_next_frame)

    def select_image(self, index):
        self.current_index = index
        self.show_image()

    def next_image(self, event=None):
        if self.current_index < len(self.image_paths) - 1:
            self.current_index += 1
            self.show_image()

    def previous_image(self, event=None):
        if self.current_index > 0:
            self.current_index -= 1
            self.show_image()

    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def exit_fullscreen(self, event=None):
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)

    def delete_image(self):
        if not self.image_paths:
            return

        file_path = self.image_paths[self.current_index]
        confirm = messagebox.askyesno("Sil", f"{os.path.basename(file_path)} dosyasını silmek istiyor musun?")
        if confirm:
            try:
                os.remove(file_path)
                del self.image_paths[self.current_index]
                if self.current_index >= len(self.image_paths):
                    self.current_index = max(0, len(self.image_paths) - 1)
                self.load_folder()  # Klasörü yeniden yükle
            except Exception as e:
                messagebox.showerror("Hata", f"Silinemedi: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = HeicGalleryViewer(root)
    root.mainloop()
