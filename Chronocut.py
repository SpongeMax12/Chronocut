import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import re
import threading
import json
import subprocess

# --- 1. 配置管理 ---
class ConfigManager:
    """处理配置的加载和保存"""
    def __init__(self, config_file="config.json"):
        self.config_file = config_file
        self.default_config = {
            "last_video_dir": "",
            "output_dir": "",
            "output_format": "mp4",
            "video_quality": "23",
            "audio_quality": "192k",
            "filename_prefix": "cut_",
            "window_geometry": "700x650"
        }

    def load(self):
        config = self.default_config.copy()
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config.update(json.load(f))
            except (json.JSONDecodeError, TypeError):
                print("配置文件损坏，使用默认配置。")
        return config

    def save(self, config_data):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=4)
        except Exception as e:
            print(f"无法保存配置: {e}")

# --- 2. 核心工具函数 ---
def time_str_to_seconds(time_str):
    """将多种格式的时间字符串 (HH:MM:SS.ms, MM:SS.ms, SS.ms) 转换为秒"""
    time_str = time_str.strip().replace(',', '.')
    parts = time_str.split(':')
    seconds = 0.0
    try:
        if len(parts) == 3:  # HH:MM:SS.ms
            seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:  # MM:SS.ms
            seconds = int(parts[0]) * 60 + float(parts[1])
        elif len(parts) == 1:  # SS.ms
            seconds = float(parts[0])
        else:
            raise ValueError("时间格式部分过多")
        return seconds
    except (ValueError, IndexError):
        raise ValueError(f"无效的时间格式: '{time_str}'")

def parse_timestamps_robustly(text_content):
    """
    健壮地解析时间轴文本。
    - 忽略空行和以'#'开头的行。
    - 忽略任何不包含'-->'的行。
    - 只处理格式正确的行，并报告错误。
    """
    segments = []
    errors = []
    for i, line in enumerate(text_content.strip().split('\n'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue

        if '-->' not in line:
            continue # 静默忽略无关内容

        try:
            parts = line.split('-->')
            if len(parts) != 2:
                raise ValueError("必须使用 '-->' 分隔")
            
            start_str, end_str = parts[0], parts[1]
            start_sec = time_str_to_seconds(start_str)
            end_sec = time_str_to_seconds(end_str)

            if start_sec >= end_sec:
                raise ValueError(f"开始时间 ({start_sec:.3f}s) 必须早于结束时间 ({end_sec:.3f}s)")
            
            segments.append({'start': start_sec, 'end': end_sec, 'line_num': i})

        except ValueError as e:
            errors.append(f"第 {i} 行错误: '{line}' -> {e}")

    if errors:
        messagebox.showerror("时间轴解析错误", "\n".join(errors))
        return None
        
    return segments

# --- 3. 主应用界面 ---
class VideoCutterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.config = self.config_manager.load()

        self.title("ChronoCut V2 - FFMPEG Video/Audio Cutter")
        self.geometry(self.config["window_geometry"])
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 定义支持的格式
        self.VIDEO_FORMATS = {"mp4", "mkv", "mov", "webm", "avi"}
        self.AUDIO_FORMATS = {"mp3", "aac", "wav", "flac", "ogg"}

        # UI 变量
        self.video_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=self.config["output_dir"])
        self.output_format = tk.StringVar(value=self.config["output_format"])
        self.quality = tk.StringVar() # 动态设置
        self.prefix = tk.StringVar(value=self.config["filename_prefix"])

        self._create_widgets()
        self._on_format_change() # 初始化质量标签和值

    def _create_widgets(self):
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill="both", expand=True)

        # --- 输入文件 ---
        input_frame = ttk.LabelFrame(main_frame, text="1. 选择源文件 (视频或音频)", padding="5")
        input_frame.pack(fill="x", pady=5)
        ttk.Entry(input_frame, textvariable=self.video_path, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 5))
        ttk.Button(input_frame, text="浏览...", command=self.browse_video).pack(side="left")

        # --- 时间轴 ---
        ts_frame = ttk.LabelFrame(main_frame, text="2. 粘贴时间轴 (格式: HH:MM:SS.ms --> HH:MM:SS.ms)", padding="5")
        ts_frame.pack(fill="both", expand=True, pady=5)
        self.ts_text = tk.Text(ts_frame, height=10, width=60, relief=tk.SUNKEN, borderwidth=1)
        self.ts_text.pack(fill="both", expand=True)
        # 提示: 无关内容和注释行将被自动忽略。

        # --- 输出设置 ---
        out_frame = ttk.LabelFrame(main_frame, text="3. 输出设置", padding="5")
        out_frame.pack(fill="x", pady=5)
        
        # 目录
        dir_row = ttk.Frame(out_frame)
        dir_row.pack(fill="x", pady=2)
        ttk.Label(dir_row, text="输出目录:").pack(side="left", padx=(0,10))
        ttk.Entry(dir_row, textvariable=self.output_dir, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 5))
        ttk.Button(dir_row, text="浏览...", command=self.browse_output_dir).pack(side="left")

        # 格式、质量、前缀
        settings_row = ttk.Frame(out_frame)
        settings_row.pack(fill="x", pady=5)

        ttk.Label(settings_row, text="格式:").pack(side="left", padx=(0, 5))
        format_options = sorted(list(self.VIDEO_FORMATS | self.AUDIO_FORMATS))
        self.format_combo = ttk.Combobox(settings_row, textvariable=self.output_format, values=format_options, width=8, state="readonly")
        self.format_combo.pack(side="left", padx=(0, 15))
        self.format_combo.bind("<<ComboboxSelected>>", self._on_format_change)

        self.quality_label = ttk.Label(settings_row, text="质量 (CRF):")
        self.quality_label.pack(side="left", padx=(0, 5))
        ttk.Entry(settings_row, textvariable=self.quality, width=10).pack(side="left", padx=(0, 15))

        ttk.Label(settings_row, text="文件名前缀:").pack(side="left", padx=(0, 5))
        ttk.Entry(settings_row, textvariable=self.prefix, width=15).pack(side="left")

        # --- 状态和操作 ---
        action_frame = ttk.Frame(main_frame, padding="5")
        action_frame.pack(fill="x", pady=5)
        self.process_button = ttk.Button(action_frame, text="▶ 开始裁剪", command=self.start_processing)
        self.process_button.pack(side="left", ipady=5)
        self.status_label = ttk.Label(action_frame, text="状态: 空闲", foreground="blue")
        self.status_label.pack(side="left", padx=10)
        
        # --- 进度列表 ---
        progress_frame = ttk.LabelFrame(main_frame, text="处理队列", padding="5")
        progress_frame.pack(fill="both", expand=True, pady=5)
        cols = ('#', 'Time Range', 'Status', 'Output File')
        self.tree = ttk.Treeview(progress_frame, columns=cols, show='headings', height=6)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.column('#', width=50, anchor='center')
        self.tree.column('Time Range', width=200, anchor='center')
        self.tree.column('Status', width=100, anchor='center')
        self.tree.column('Output File', width=250)
        
        scrollbar = ttk.Scrollbar(progress_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def _on_format_change(self, event=None):
        """当格式下拉框变化时，更新质量标签和默认值"""
        fmt = self.output_format.get()
        if fmt in self.VIDEO_FORMATS:
            self.quality_label.config(text="视频质量 (CRF, 推荐18-28):")
            self.quality.set(self.config["video_quality"])
        elif fmt in self.AUDIO_FORMATS:
            self.quality_label.config(text="音频质量 (比特率, e.g., 192k):")
            self.quality.set(self.config["audio_quality"])
    
    def browse_video(self):
        path = filedialog.askopenfilename(initialdir=self.config.get("last_video_dir", ""))
        if path:
            self.video_path.set(path)
            self.config["last_video_dir"] = os.path.dirname(path)

    def browse_output_dir(self):
        path = filedialog.askdirectory(initialdir=self.output_dir.get())
        if path:
            self.output_dir.set(path)

    def start_processing(self):
        # 1. 验证输入
        if not os.path.isfile(self.video_path.get()):
            messagebox.showerror("错误", "请选择一个有效的源文件。")
            return
        if not os.path.isdir(self.output_dir.get()):
            messagebox.showerror("错误", "请选择一个有效的输出目录。")
            return
        
        segments = parse_timestamps_robustly(self.ts_text.get("1.0", tk.END))
        if not segments:
            if segments is not None: # 是空列表，而不是解析错误
                messagebox.showerror("错误", "未在文本框中找到有效的时间轴片段。")
            return

        # 2. 准备UI
        self.process_button.config(state="disabled", text="处理中...")
        self.tree.delete(*self.tree.get_children()) # 清空上次结果
        for i, seg in enumerate(segments):
            time_range = f"{seg['start']:.3f}s --> {seg['end']:.3f}s"
            self.tree.insert("", "end", iid=i, values=(i + 1, time_range, "排队中", ""))

        # 3. 启动后台线程
        thread = threading.Thread(target=self._process_worker, args=(segments,), daemon=True)
        thread.start()

    def _update_status_threadsafe(self, index, status, message=""):
        """线程安全地更新Treeview"""
        def update():
            values = list(self.tree.item(index, "values"))
            values[2] = status
            values[3] = message
            self.tree.item(index, values=values)
        self.after(0, update) # 安排在主线程中执行

    def _process_worker(self, segments):
        """后台处理线程"""
        input_file = self.video_path.get()
        output_dir = self.output_dir.get()
        prefix = self.prefix.get()
        output_fmt = self.output_format.get()
        quality_val = self.quality.get()

        base_filename = os.path.splitext(os.path.basename(input_file))[0]
        safe_base = re.sub(r'[\\/*?:"<>|]', '_', base_filename) # 清理文件名

        total = len(segments)
        success_count = 0

        for i, seg in enumerate(segments):
            self._update_status_threadsafe(i, "处理中...")
            self.status_label.config(text=f"状态: 正在处理 {i+1}/{total}...")
            
            start_time = seg['start']
            duration = seg['end'] - seg['start']

            output_name = f"{prefix}{safe_base}_seg{i+1:03d}.{output_fmt}"
            output_path = os.path.join(output_dir, output_name)
            
            # --- 构建 FFMPEG 命令 ---
            command = [
                'ffmpeg',
                '-y',  # 覆盖已存在的文件
                '-ss', str(start_time),
                '-i', input_file,
                '-t', str(duration),
                '-map_metadata', '-1', # 移除元数据
            ]

            if output_fmt in self.VIDEO_FORMATS:
                command.extend(['-c:v', 'libx264', '-crf', quality_val, '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k'])
            elif output_fmt in self.AUDIO_FORMATS:
                command.extend(['-vn']) # 无视频
                if output_fmt == 'mp3':
                    command.extend(['-c:a', 'libmp3lame', '-b:a', quality_val])
                elif output_fmt == 'aac':
                     command.extend(['-c:a', 'aac', '-b:a', quality_val])
                else: # wav, flac等无损或通用格式
                    command.extend(['-c:a', f'pcm_s16le' if output_fmt == 'wav' else output_fmt])
            
            command.append(output_path)
            
            # --- 执行命令 ---
            try:
                # 使用 DEVNULL 来隐藏 ffmpeg 的大量输出，避免阻塞
                result = subprocess.run(command, check=True, capture_output=True, text=True, encoding='utf-8')
                self._update_status_threadsafe(i, "✅ 成功", output_name)
                success_count += 1
            except subprocess.CalledProcessError as e:
                # 获取错误信息
                error_message = e.stderr.strip().split('\n')[-1] # 只取最后一行关键错误
                self._update_status_threadsafe(i, "❌ 失败", error_message)
            except FileNotFoundError:
                self.after(0, lambda: messagebox.showerror("错误", "找不到 'ffmpeg' 命令。\n请确保已安装 FFMPEG 并将其添加至系统 PATH。"))
                break # 中止整个过程
            except Exception as e:
                self._update_status_threadsafe(i, "❌ 失败", str(e))
        
        # --- 结束后更新UI ---
        def finalize_ui():
            self.process_button.config(state="normal", text="▶ 开始裁剪")
            final_msg = f"处理完成！成功 {success_count} / {total} 个。"
            self.status_label.config(text=f"状态: {final_msg}", foreground="green" if success_count == total else "orange")
            messagebox.showinfo("完成", final_msg)
        self.after(0, finalize_ui)

    def on_closing(self):
        """关闭窗口时保存配置"""
        self.config["output_dir"] = self.output_dir.get()
        self.config["output_format"] = self.output_format.get()
        self.config["filename_prefix"] = self.prefix.get()
        self.config["window_geometry"] = self.geometry()
        
        # 保存最后使用的质量设置
        fmt = self.output_format.get()
        if fmt in self.VIDEO_FORMATS:
            self.config["video_quality"] = self.quality.get()
        elif fmt in self.AUDIO_FORMATS:
            self.config["audio_quality"] = self.quality.get()

        self.config_manager.save(self.config)
        self.destroy()

if __name__ == "__main__":
    app = VideoCutterApp()
    app.mainloop()