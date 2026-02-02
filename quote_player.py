import os
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pygame

AUDIO_EXTS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")

class QuotePlayerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("语录随机播放器")
        self.root.geometry("720x460")
        self.root.minsize(680, 420)

        self.state = "STOPPED"   # STOPPED / PLAYING / PAUSED
        self.current_file = None
        self.playlist: list[str] = []
        self.shuffle_queue: list[str] = []

        pygame.init()
        pygame.mixer.init()

        self._build_ui()

        self.root.bind("<F1>", lambda e: self.play_next_random())
        self.root.bind("<F2>", lambda e: self.stop())
        self.root.bind("<space>", lambda e: self.pause_resume())

        self._poll_playback()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="语录随机播放器", font=("Arial", 16, "bold")).pack(anchor="w")
        self.now_label = ttk.Label(top, text="当前：未播放")
        self.now_label.pack(anchor="w", pady=(6, 0))

        mid = ttk.Frame(self.root, padding=10)
        mid.pack(fill="both", expand=True)

        left = ttk.Frame(mid)
        left.pack(side="left", fill="both", expand=True)

        ttk.Label(left, text="已导入音频：").pack(anchor="w")

        self.listbox = tk.Listbox(left, height=14)
        self.listbox.pack(fill="both", expand=True, pady=(6, 0))

        ttk.Label(left, text="提示：点击“导入音频/导入文件夹”。F1 播放，F2 停止，空格暂停/继续。").pack(anchor="w", pady=(6, 0))

        right = ttk.Frame(mid)
        right.pack(side="right", fill="y", padx=(12, 0))

        ttk.Button(right, text="导入音频", command=self.add_files).pack(fill="x", pady=(0, 8))
        ttk.Button(right, text="导入文件夹", command=self.add_folder).pack(fill="x", pady=(0, 8))

        ttk.Button(right, text="随机播放(不重复) (F1)", command=self.play_next_random).pack(fill="x", pady=(0, 8))
        ttk.Button(right, text="暂停/继续 (Space)", command=self.pause_resume).pack(fill="x", pady=(0, 8))
        ttk.Button(right, text="停止播放 (F2)", command=self.stop).pack(fill="x", pady=(0, 8))

        self.auto_next_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            right, text="播完自动下一条", variable=self.auto_next_var,
            command=self._on_toggle_auto_next
        ).pack(anchor="w", pady=(6, 10))

        ttk.Separator(right).pack(fill="x", pady=10)

        ttk.Button(right, text="移除选中", command=self.remove_selected).pack(fill="x", pady=(0, 8))
        ttk.Button(right, text="清空列表", command=self.clear_all).pack(fill="x")

        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.pack(fill="x")
        self.status = ttk.Label(bottom, text="状态：STOPPED")
        self.status.pack(anchor="w")

    def _on_toggle_auto_next(self):
        if self.auto_next_var.get():
            self._set_status("已开启：播完自动下一条。")
        else:
            self._set_status("已关闭：播完停止。")

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择音频文件（可多选）",
            filetypes=[("Audio Files", "*.mp3 *.wav *.ogg *.flac *.m4a"), ("All Files", "*.*")]
        )
        if paths:
            self._add_paths(paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title="选择要导入的文件夹（会扫描子文件夹）")
        if not folder:
            return
        found = []
        for root_dir, _, files in os.walk(folder):
            for fn in files:
                p = os.path.join(root_dir, fn)
                if p.lower().endswith(AUDIO_EXTS):
                    found.append(p)
        if not found:
            messagebox.showinfo("提示", "该文件夹（含子文件夹）未找到支持的音频文件。")
            return
        self._add_paths(found)

    def _add_paths(self, paths):
        added = 0
        for p in paths:
            p = os.path.abspath(p)
            if not os.path.isfile(p):
                continue
            if not p.lower().endswith(AUDIO_EXTS):
                continue
            if p in self.playlist:
                continue
            self.playlist.append(p)
            self.listbox.insert("end", os.path.basename(p))
            added += 1

        if added == 0:
            messagebox.showinfo("提示", "没有添加任何文件（可能重复/格式不支持/不是文件）。")
            return

        self._rebuild_shuffle_queue()
        self._set_status(f"已添加 {added} 个文件。当前：{len(self.playlist)} 个。")

    def _rebuild_shuffle_queue(self):
        self.shuffle_queue = self.playlist.copy()
        random.shuffle(self.shuffle_queue)

    def _get_next_from_shuffle_queue(self):
        if not self.shuffle_queue:
            self._rebuild_shuffle_queue()
        if not self.shuffle_queue:
            return None
        return self.shuffle_queue.pop()

    def play_next_random(self):
        if not self.playlist:
            messagebox.showwarning("提示", "请先导入音频文件。")
            return

        next_file = self._get_next_from_shuffle_queue()
        if not next_file:
            messagebox.showwarning("提示", "没有可播放的文件。")
            return

        self.stop(silent=True)

        self.current_file = next_file
        try:
            pygame.mixer.music.load(self.current_file)
            pygame.mixer.music.play()
            self.state = "PLAYING"
            self._update_now_playing()
            self._set_status("开始播放（不重复随机）。")
        except Exception as e:
            self.state = "STOPPED"
            messagebox.showerror("播放失败", f"无法播放该文件：\n{self.current_file}\n\n错误：{e}")

    def pause_resume(self):
        if self.state == "PLAYING":
            pygame.mixer.music.pause()
            self.state = "PAUSED"
            self._set_status("已暂停。")
        elif self.state == "PAUSED":
            pygame.mixer.music.unpause()
            self.state = "PLAYING"
            self._set_status("继续播放。")
        else:
            self._set_status("当前未播放。按 F1 播放。")
        self._update_now_playing()

    def stop(self, silent=False):
        pygame.mixer.music.stop()
        self.state = "STOPPED"
        if not silent:
            self._set_status("已停止。")
        self._update_now_playing()

    def remove_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            self._set_status("未选择任何条目。")
            return
        idx = sel[0]
        to_remove = self.playlist[idx]

        if self.current_file == to_remove and self.state in ("PLAYING", "PAUSED"):
            self.stop(silent=True)
            self.current_file = None

        del self.playlist[idx]
        self.listbox.delete(idx)
        self._rebuild_shuffle_queue()
        self._set_status(f"已移除 1 个文件。剩余：{len(self.playlist)} 个。")
        self._update_now_playing()

    def clear_all(self):
        if self.state in ("PLAYING", "PAUSED"):
            self.stop(silent=True)
        self.playlist.clear()
        self.shuffle_queue.clear()
        self.listbox.delete(0, "end")
        self.current_file = None
        self._set_status("已清空列表。")
        self._update_now_playing()

    def _update_now_playing(self):
        if self.state == "STOPPED":
            self.now_label.config(text="当前：未播放")
        elif self.state == "PAUSED":
            name = os.path.basename(self.current_file) if self.current_file else "未知"
            self.now_label.config(text=f"当前：{name}（暂停）")
        else:
            name = os.path.basename(self.current_file) if self.current_file else "未知"
            self.now_label.config(text=f"当前：{name}（播放中）")

    def _set_status(self, msg):
        self.status.config(text=f"状态：{self.state} | {msg}")

    def _poll_playback(self):
        try:
            busy = pygame.mixer.music.get_busy()
            if self.state == "PLAYING" and not busy:
                self.state = "STOPPED"
                self._update_now_playing()
                if self.auto_next_var.get() and self.playlist:
                    self._set_status("播放结束，准备自动下一条…")
                    self.root.after(150, self.play_next_random)
                else:
                    self._set_status("播放结束。按 F1 播放下一条。")
        except Exception:
            pass
        self.root.after(600, self._poll_playback)  # 600ms 更省 CPU

def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except Exception:
        pass
    QuotePlayerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
