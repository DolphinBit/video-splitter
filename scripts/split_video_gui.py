#!/usr/bin/env python3
"""
Video Splitter GUI — 视频分段可视化工具
中英文可切换，基于 ffmpeg segment muxer
python scripts/split_video_gui.py
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import os
import re
import locale

# ============================================================
# i18n 字典
# ============================================================
ZH = {
    "title": "视频分段工具",
    "lang_btn": "EN",
    "input_label": "输入视频：",
    "input_browse": "浏览...",
    "segment_label": "分段时长（秒）：",
    "output_label": "输出目录：",
    "output_browse": "浏览...",
    "run": "开始切割",
    "running": "处理中…",
    "info_title": "视频信息",
    "duration": "时长",
    "segments": "预计分段数",
    "no_video": "请先选择视频文件",
    "no_output": "请先选择输出目录",
    "error_duration": "无法获取视频时长",
    "no_split": "视频时长 ≤ 分段时长，无需切割",
    "complete": "切割完成！共输出 {} 个片段",
    "error": "切割失败",
    "error_ffmpeg": "未找到 ffmpeg/ffprobe，请先安装 ffmpeg",
    "file_filter": ("视频文件", "*.mp4 *.avi *.mov *.mkv *.webm *.flv *.wmv"),
    "all_files": "所有文件",
    "browse_title_input": "选择输入视频",
    "browse_title_output": "选择输出目录",
    "select_video": "选择视频文件",
    "select_dir": "选择文件夹",
    "file": "文件",
    "size": "大小",
    "segment_unit": "秒",
    "result_title": "输出结果",
    "open_folder": "打开文件夹",
}

EN = {
    "title": "Video Splitter",
    "lang_btn": "中文",
    "input_label": "Input Video:",
    "input_browse": "Browse...",
    "segment_label": "Segment Duration (s):",
    "output_label": "Output Dir:",
    "output_browse": "Browse...",
    "run": "Start Split",
    "running": "Processing…",
    "info_title": "Video Info",
    "duration": "Duration",
    "segments": "Estimated Segments",
    "no_video": "Please select a video file first",
    "no_output": "Please select an output directory first",
    "error_duration": "Cannot get video duration",
    "no_split": "Duration ≤ segment length, no split needed",
    "complete": "Done! {} segment(s) created",
    "error": "Split failed",
    "error_ffmpeg": "ffmpeg/ffprobe not found. Please install ffmpeg first.",
    "file_filter": ("Video Files", "*.mp4 *.avi *.mov *.mkv *.webm *.flv *.wmv"),
    "all_files": "All Files",
    "browse_title_input": "Select Input Video",
    "browse_title_output": "Select Output Directory",
    "select_video": "Select a video file",
    "select_dir": "Select a folder",
    "file": "File",
    "size": "Size",
    "segment_unit": "s",
    "result_title": "Output",
    "open_folder": "Open Folder",
}


# ============================================================
# 主应用
# ============================================================
class VideoSplitterApp:
    def __init__(self, root):
        self.root = root
        self.lang = ZH  # 默认中文
        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.segment_time = tk.StringVar(value="180")
        self.video_duration = 0
        self.status_text = tk.StringVar()

        self._build_ui()
        self._apply_language()
        self._check_ffmpeg()

    # ---------- UI 构建 ----------
    def _build_ui(self):
        self.root.minsize(680, 520)
        self.root.resizable(True, True)

        # 主容器
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        # 顶部：标题 + 语言切换
        top_bar = ttk.Frame(main)
        top_bar.pack(fill=tk.X, pady=(0, 12))
        self.title_label = ttk.Label(top_bar, font=("Microsoft YaHei", 16, "bold"))
        self.title_label.pack(side=tk.LEFT)
        self.lang_btn = ttk.Button(top_bar, width=5, command=self._toggle_language)
        self.lang_btn.pack(side=tk.RIGHT)

        # 分割线
        ttk.Separator(main, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(0, 12))

        # --- 输入视频 ---
        row1 = ttk.Frame(main)
        row1.pack(fill=tk.X, pady=4)
        self.input_label_w = ttk.Label(row1, width=14)
        self.input_label_w.pack(side=tk.LEFT)
        self.input_entry = ttk.Entry(row1, textvariable=self.input_path)
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.input_btn = ttk.Button(row1, width=8, command=self._browse_input)
        self.input_btn.pack(side=tk.RIGHT)

        # --- 分段时长 ---
        row2 = ttk.Frame(main)
        row2.pack(fill=tk.X, pady=4)
        self.segment_label_w = ttk.Label(row2, width=14)
        self.segment_label_w.pack(side=tk.LEFT)
        vcmd = (self.root.register(self._validate_int), "%P")
        self.segment_spin = ttk.Spinbox(
            row2, from_=10, to=9999, increment=10,
            textvariable=self.segment_time, width=10, validate="key", validatecommand=vcmd,
        )
        self.segment_spin.pack(side=tk.LEFT)
        self.segment_unit_w = ttk.Label(row2)
        self.segment_unit_w.pack(side=tk.LEFT, padx=6)

        # --- 输出目录 ---
        row3 = ttk.Frame(main)
        row3.pack(fill=tk.X, pady=4)
        self.output_label_w = ttk.Label(row3, width=14)
        self.output_label_w.pack(side=tk.LEFT)
        self.output_entry = ttk.Entry(row3, textvariable=self.output_dir)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.output_btn = ttk.Button(row3, width=8, command=self._browse_output)
        self.output_btn.pack(side=tk.RIGHT)

        # --- 视频信息 ---
        info_frame = ttk.LabelFrame(main, padding=8)
        info_frame.pack(fill=tk.X, pady=(12, 4))
        self.info_title_w = ttk.Label(info_frame, font=("Microsoft YaHei", 10, "bold"))
        self.info_title_w.pack(anchor=tk.W)
        self.info_content = ttk.Label(info_frame)
        self.info_content.pack(anchor=tk.W, pady=(4, 0))

        # --- 操作按钮 ---
        self.run_btn = ttk.Button(main, command=self._start_split)
        self.run_btn.pack(pady=12)

        # --- 进度 ---
        self.progress = ttk.Progressbar(main, mode="indeterminate")
        self.status_bar = ttk.Label(main, textvariable=self.status_text, foreground="gray")

        # --- 结果列表 ---
        result_frame = ttk.LabelFrame(main, padding=8)
        result_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.result_title_w = ttk.Label(result_frame, font=("Microsoft YaHei", 10, "bold"))
        self.result_title_w.pack(anchor=tk.W)

        columns = ("file", "size")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=6)
        self.tree.heading("file", text="")
        self.tree.heading("size", text="")
        self.tree.column("file", width=400)
        self.tree.column("size", width=100, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        scrollbar = ttk.Scrollbar(self.tree, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=(4, 0))

        # 打开文件夹按钮
        self.open_btn = ttk.Button(result_frame, width=14, command=self._open_output_dir)
        self.open_btn.pack(pady=(6, 0))

    # ---------- 依赖检查 ----------
    def _check_ffmpeg(self):
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            subprocess.run(["ffprobe", "-version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            messagebox.showerror("Error", self.lang["error_ffmpeg"])
            self.root.after(200, self.root.destroy)

    # ---------- 输入验证 ----------
    @staticmethod
    def _validate_int(value):
        return value == "" or value.isdigit()

    # ---------- 语言切换 ----------
    def _toggle_language(self):
        self.lang = EN if self.lang == ZH else ZH
        self._apply_language()
        self._update_info()

    def _apply_language(self):
        L = self.lang
        self.root.title(L["title"])
        self.title_label.config(text=L["title"])
        self.lang_btn.config(text=L["lang_btn"])
        self.input_label_w.config(text=L["input_label"])
        self.input_btn.config(text=L["input_browse"])
        self.segment_label_w.config(text=L["segment_label"])
        self.segment_unit_w.config(text=L["segment_unit"])
        self.output_label_w.config(text=L["output_label"])
        self.output_btn.config(text=L["output_browse"])
        self.run_btn.config(text=L["run"])
        self.info_title_w.config(text=L["info_title"])
        self.result_title_w.config(text=L["result_title"])
        self.open_btn.config(text=L["open_folder"])
        self.tree.heading("file", text=L["file"])
        self.tree.heading("size", text=L["size"])

    # ---------- 浏览文件 ----------
    def _browse_input(self):
        L = self.lang
        path = filedialog.askopenfilename(
            title=L["browse_title_input"],
            filetypes=[
                (L["file_filter"][0], L["file_filter"][1]),
                (L["all_files"], "*.*"),
            ],
        )
        if path:
            self.input_path.set(path)
            # 默认输出到同目录
            if not self.output_dir.get():
                self.output_dir.set(os.path.dirname(path))
            self._update_info()

    def _browse_output(self):
        L = self.lang
        path = filedialog.askdirectory(title=L["browse_title_output"])
        if path:
            self.output_dir.set(path)

    # ---------- 视频信息 ----------
    def _update_info(self):
        path = self.input_path.get()
        if not path or not os.path.isfile(path):
            return

        try:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", path],
                capture_output=True, text=True, check=True,
            )
            self.video_duration = float(result.stdout.strip())
        except Exception:
            self.info_content.config(text=self.lang["error_duration"])
            return

        L = self.lang
        dur_min = int(self.video_duration // 60)
        dur_sec = int(self.video_duration % 60)
        seg = max(1, int(self.segment_time.get() or 180))
        seg_count = max(1, -(-int(self.video_duration) // seg))  # 向上取整
        need_split = self.video_duration > seg

        lines = [
            f"{L['duration']}: {dur_min}分{dur_sec}秒 ({int(self.video_duration)}s)",
            f"{L['segments']}: {seg_count} 段" + ("" if need_split else f"  ({L['no_split']})"),
        ]
        self.info_content.config(text="\n".join(lines))

    # ---------- 切割执行 ----------
    def _start_split(self):
        input_path = self.input_path.get()
        output_dir = self.output_dir.get()
        L = self.lang

        if not input_path or not os.path.isfile(input_path):
            messagebox.showwarning("Warning", L["no_video"])
            return
        if not output_dir:
            messagebox.showwarning("Warning", L["no_output"])
            return

        seg = int(self.segment_time.get() or 180)
        self.run_btn.config(state=tk.DISABLED, text=L["running"])
        self.progress.pack(pady=(0, 4))
        self.progress.start(8)
        self.status_text.set("")
        self.status_bar.pack()

        # 清空旧结果
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 后台线程执行 ffmpeg
        t = threading.Thread(target=self._run_ffmpeg, args=(input_path, output_dir, seg, L), daemon=True)
        t.start()

    def _run_ffmpeg(self, input_path, output_dir, seg, L):
        from pathlib import Path
        import math

        in_path = Path(input_path)
        out_dir = Path(output_dir)
        name_no_ext = in_path.stem
        ext = in_path.suffix
        out_pattern = str(out_dir / f"{name_no_ext}_%02d{ext}")

        ffmpeg_stderr = ""
        try:
            # 1. 获取视频时长，计算预期分段数
            dur_result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", str(in_path)],
                capture_output=True, text=True,
            )
            duration = float(dur_result.stdout.strip()) if dur_result.stdout.strip() else 0
            expected_segments = max(1, math.ceil(duration / seg)) if duration > 0 else 1

            # 2. 执行 ffmpeg 切割
            result = subprocess.run(
                [
                    "ffmpeg", "-i", str(in_path),
                    "-c", "copy", "-map", "0",
                    "-f", "segment", "-segment_time", str(seg),
                    "-segment_start_number", "1",
                    "-reset_timestamps", "1",
                    "-y", out_pattern,
                ],
                capture_output=True, text=True,
            )
            ffmpeg_stderr = result.stderr

            # 3. 确定性文件检查 — 不依赖 glob
            # ffmpeg segment 在关键帧切割，实际分段数可能 ±1
            output_files = []
            for i in range(1, expected_segments + 3):  # +2 容错
                candidate = out_dir / f"{name_no_ext}_{i:02d}{ext}"
                if candidate.exists():
                    output_files.append((str(candidate), candidate.stat().st_size))
                elif i > expected_segments + 1:
                    break  # 连续两个不存在则停止

            self.root.after(0, self._on_complete,
                            output_files, result.returncode, ffmpeg_stderr, L)
        except Exception as e:
            self.root.after(0, self._on_error, str(e), L)

    def _on_complete(self, output_files, returncode, ffmpeg_stderr, L):
        self.progress.stop()
        self.progress.pack_forget()
        self.status_bar.pack_forget()
        self.run_btn.config(state=tk.NORMAL, text=L["run"])

        if returncode != 0:
            # 提取 ffmpeg 最后几行错误信息
            err_tail = ffmpeg_stderr.strip().split("\n")[-3:]
            err_msg = "\n".join(err_tail) if err_tail else f"exit code {returncode}"
            self.status_text.set(f"{L['error']}: {err_msg}")
            self.status_bar.pack()
            return

        # 填充结果列表
        from pathlib import Path
        for f, size in output_files:
            fname = Path(f).name
            if size >= 1024 * 1024:
                size_str = f"{size / (1024 * 1024):.1f} MB"
            else:
                size_str = f"{size / 1024:.0f} KB"
            self.tree.insert("", tk.END, values=(fname, size_str))

        self.status_text.set(L["complete"].format(len(output_files)))
        self.status_bar.pack()

    def _on_error(self, msg, L):
        self.progress.stop()
        self.progress.pack_forget()
        self.run_btn.config(state=tk.NORMAL, text=L["run"])
        self.status_text.set(f"{L['error']}: {msg}")
        self.status_bar.pack()

    def _open_output_dir(self):
        d = self.output_dir.get()
        if d and os.path.isdir(d):
            os.startfile(d)


# ============================================================
# 入口
# ============================================================
def main():
    root = tk.Tk()
    app = VideoSplitterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
