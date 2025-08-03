import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import ImageTk, Image
import requests
from io import BytesIO
import threading
import yt_dlp


class YouTubeDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader")
        self.root.geometry("600x500")
        self.url = tk.StringVar()
        self.video_info = None

        self.create_widgets()

    def create_widgets(self):
        tk.Label(self.root, text="YouTube URL:").pack(pady=10)
        tk.Entry(self.root, textvariable=self.url, width=60).pack()

        tk.Button(self.root, text="Fetch Video Info", command=self.fetch_video_info).pack(pady=10)

        self.thumbnail_label = tk.Label(self.root)
        self.thumbnail_label.pack()

        self.title_label = tk.Label(self.root, text="", wraplength=550)
        self.title_label.pack(pady=5)

        tk.Label(self.root, text="Choose Format:").pack()
        self.format_combo = ttk.Combobox(self.root, state="readonly")
        self.format_combo.pack()

        tk.Button(self.root, text="Download", command=self.start_download).pack(pady=10)

        self.progress = ttk.Progressbar(self.root, orient="horizontal", length=400, mode="determinate")
        self.progress.pack(pady=10)

        self.status_label = tk.Label(self.root, text="")
        self.status_label.pack()

    def fetch_video_info(self):
        url = self.url.get()
        if not url:
            messagebox.showerror("Error", "Please enter a URL.")
            return

        self.status_label.config(text="Fetching info...")

        def run():
            try:
                ydl_opts = {'quiet': True, 'skip_download': True}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    self.video_info = ydl.extract_info(url, download=False)

                self.display_video_info()
                self.status_label.config(text="Video info loaded.")
            except Exception as e:
                self.status_label.config(text="Failed to fetch video info.")
                messagebox.showerror("Error", str(e))

        threading.Thread(target=run).start()

    def display_video_info(self):
        # Thumbnail
        thumb_url = self.video_info.get("thumbnail", "")
        response = requests.get(thumb_url)
        image = Image.open(BytesIO(response.content)).resize((320, 180))
        photo = ImageTk.PhotoImage(image)
        self.thumbnail_label.config(image=photo)
        self.thumbnail_label.image = photo  # Keep reference

        # Title
        self.title_label.config(text=self.video_info.get("title", "No title"))

        # Format options
        formats = self.video_info.get("formats", [])
        self.format_map = {}
        display_formats = []
        for f in formats:
            if f.get("vcodec") != "none":  # Ignore audio-only
                resolution = f.get("format_note") or f.get("height")
                ext = f.get("ext")
                label = f"{resolution} ({ext})"
                display_formats.append(label)
                self.format_map[label] = f["format_id"]

        self.format_combo["values"] = display_formats
        if display_formats:
            self.format_combo.set(display_formats[0])

    def start_download(self):
        url = self.url.get()
        format_label = self.format_combo.get()
        if not url or not format_label:
            messagebox.showerror("Error", "Missing URL or format.")
            return

        folder = filedialog.askdirectory()
        if not folder:
            return

        format_id = self.format_map.get(format_label)

        ydl_opts = {
            'format': format_id,
            'outtmpl': f'{folder}/%(title)s.%(ext)s',
            'progress_hooks': [self.hook],
            'quiet': True,
            'noprogress': True,
        }

        def run():
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                self.status_label.config(text="Download complete.")
            except Exception as e:
                self.status_label.config(text="Download failed.")
                messagebox.showerror("Download Error", str(e))

        threading.Thread(target=run).start()

    def hook(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            downloaded = d.get('downloaded_bytes', 0)
            if total:
                percent = int(downloaded / total * 100)
                self.progress['value'] = percent
                self.status_label.config(text=f"Downloading... {percent}%")
            else:
                self.status_label.config(text="Downloading...")

        elif d['status'] == 'finished':
            self.progress['value'] = 100
            self.status_label.config(text="Finalizing...")


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()
