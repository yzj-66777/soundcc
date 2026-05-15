from __future__ import annotations

from pathlib import Path
from queue import Empty, Queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from soundcc.batch import generate_batch
from soundcc.msc_tts import MSC_VOICES, msc_is_available, msc_voice_label_to_id
from soundcc.spreadsheet import read_records
from soundcc.tts import VoiceInfo, list_voices
from soundcc.voice_presets import MSC_VOICE_PRESETS, msc_preset_label_to_settings


class SoundCCApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("SoundCC 中文 WAV 批量生成")
        self.geometry("820x560")
        self.minsize(720, 500)

        self.spreadsheet_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.voice_label = tk.StringVar()
        self.rate = tk.IntVar(value=0)
        self.volume = tk.IntVar(value=100)
        self.status = tk.StringVar(value="准备就绪")
        self.voices: list[VoiceInfo] = []
        self.worker: threading.Thread | None = None
        self.queue: Queue[tuple[str, object]] = Queue()

        self._build_ui()
        self._load_voices()
        self.after(100, self._drain_queue)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        main = ttk.Frame(self, padding=16)
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(1, weight=1)
        main.rowconfigure(7, weight=1)

        ttk.Label(main, text="表格文件").grid(row=0, column=0, sticky="w", pady=6)
        ttk.Entry(main, textvariable=self.spreadsheet_path).grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Button(main, text="选择", command=self._choose_spreadsheet).grid(row=0, column=2, sticky="ew")

        ttk.Label(main, text="输出文件夹").grid(row=1, column=0, sticky="w", pady=6)
        ttk.Entry(main, textvariable=self.output_dir).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(main, text="选择", command=self._choose_output_dir).grid(row=1, column=2, sticky="ew")

        ttk.Label(main, text="语音").grid(row=2, column=0, sticky="w", pady=6)
        self.voice_combo = ttk.Combobox(main, textvariable=self.voice_label, state="readonly")
        self.voice_combo.grid(row=2, column=1, columnspan=2, sticky="ew", padx=8)

        ttk.Label(main, text="语速").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Scale(main, from_=-10, to=10, variable=self.rate, orient="horizontal").grid(row=3, column=1, sticky="ew", padx=8)
        ttk.Label(main, textvariable=self.rate, width=4).grid(row=3, column=2, sticky="e")

        ttk.Label(main, text="音量").grid(row=4, column=0, sticky="w", pady=6)
        ttk.Scale(main, from_=0, to=100, variable=self.volume, orient="horizontal").grid(row=4, column=1, sticky="ew", padx=8)
        ttk.Label(main, textvariable=self.volume, width=4).grid(row=4, column=2, sticky="e")

        controls = ttk.Frame(main)
        controls.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(12, 8))
        controls.columnconfigure(1, weight=1)

        self.start_button = ttk.Button(controls, text="开始生成", command=self._start_generation)
        self.start_button.grid(row=0, column=0, sticky="w")
        ttk.Label(controls, textvariable=self.status).grid(row=0, column=1, sticky="w", padx=12)

        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        self.log = tk.Text(main, height=12, wrap="word", state="disabled")
        self.log.grid(row=7, column=0, columnspan=3, sticky="nsew")

    def _choose_spreadsheet(self) -> None:
        path = filedialog.askopenfilename(
            title="选择表格文件",
            filetypes=[("表格文件", "*.xlsx *.csv"), ("Excel 文件", "*.xlsx"), ("CSV 文件", "*.csv")],
        )
        if path:
            self.spreadsheet_path.set(path)

    def _choose_output_dir(self) -> None:
        path = filedialog.askdirectory(title="选择输出文件夹")
        if path:
            self.output_dir.set(path)

    def _load_voices(self) -> None:
        try:
            self.voices = list_voices()
        except Exception as exc:
            self._append_log(f"无法读取系统语音：{exc}")
            self.voices = []

        msc_labels = []
        if msc_is_available():
            msc_labels = [preset.label for preset in MSC_VOICE_PRESETS] + [voice.label for voice in MSC_VOICES]
        else:
            self._append_log("未检测到小妍/小宇所需组件：F:\\Apps\\Python313-32 或 G:\\语音软件\\msc.dll。")

        labels = [voice.label for voice in self.voices]
        all_labels = msc_labels + labels
        self.voice_combo["values"] = all_labels
        if all_labels:
            self.voice_label.set(all_labels[0])
        else:
            self._append_log("没有找到可用的 Windows SAPI 语音。")

    def _start_generation(self) -> None:
        if self.worker and self.worker.is_alive():
            return

        spreadsheet = Path(self.spreadsheet_path.get().strip())
        output_dir = Path(self.output_dir.get().strip())
        if not spreadsheet.exists():
            messagebox.showerror("缺少表格文件", "请选择存在的 .xlsx 或 .csv 表格文件。")
            return
        if not output_dir.exists():
            messagebox.showerror("缺少输出文件夹", "请选择存在的输出文件夹。")
            return
        if not self.voice_label.get():
            messagebox.showerror("没有可用语音", "没有找到可用语音，请检查 Windows SAPI 或 G盘语音软件组件。")
            return

        self.start_button.configure(state="disabled")
        self.progress.configure(value=0, maximum=1)
        self.status.set("正在生成")
        self._append_log("开始读取表格...")

        engine, selected_voice, rate, volume, pitch, tail_silence_ms = self._selected_voice_choice()
        self.worker = threading.Thread(
            target=self._generate_worker,
            args=(spreadsheet, output_dir, engine, selected_voice, rate, volume, pitch, tail_silence_ms),
            daemon=True,
        )
        self.worker.start()

    def _selected_voice_choice(self) -> tuple[str, str | int, int, int, int, int]:
        label = self.voice_label.get()
        preset = msc_preset_label_to_settings(label)
        if preset:
            return (
                "msc",
                preset.voice_id,
                max(-10, min(10, preset.rate + int(self.rate.get()))),
                preset.volume,
                preset.pitch,
                preset.tail_silence_ms,
            )

        msc_voice_id = msc_voice_label_to_id(label)
        if msc_voice_id:
            return "msc", msc_voice_id, int(self.rate.get()), int(self.volume.get()), 50, 500

        for voice in self.voices:
            if voice.label == label:
                return "sapi", voice.index, int(self.rate.get()), int(self.volume.get()), 50, 500
        return "sapi", self.voices[0].index, int(self.rate.get()), int(self.volume.get()), 50, 500

    def _generate_worker(
        self,
        spreadsheet: Path,
        output_dir: Path,
        engine: str,
        selected_voice: str | int,
        rate: int,
        volume: int,
        pitch: int,
        tail_silence_ms: int,
    ) -> None:
        try:
            records = read_records(spreadsheet)
            self.queue.put(("maximum", max(len(records.valid), 1)))

            for invalid in records.invalid:
                self.queue.put(("log", f"第 {invalid.row_number} 行跳过：{invalid.message}"))

            def on_generated(processed, _record, output_path):
                self.queue.put(("progress", processed))
                self.queue.put(("log", f"已生成：{output_path.name}"))

            def on_failed(processed, record, output_path, exc):
                self.queue.put(("progress", processed))
                self.queue.put(("log", f"第 {record.row_number} 行生成失败：{output_path.name}，{exc}"))

            def on_skipped_existing(processed, _record, output_path):
                self.queue.put(("progress", processed))
                self.queue.put(("log", f"已存在，跳过：{output_path.name}"))

            result = generate_batch(
                records.valid,
                output_dir,
                engine,
                selected_voice,
                rate,
                volume,
                msc_pitch=pitch,
                msc_tail_silence_ms=tail_silence_ms,
                on_generated=on_generated,
                on_failed=on_failed,
                on_skipped_existing=on_skipped_existing,
            )

            self.queue.put(
                (
                    "done",
                    f"完成：生成 {result.generated} 个 WAV，已存在跳过 {result.skipped_existing} 个，失败 {result.failed} 行，表格无效跳过 {len(records.invalid)} 行。",
                )
            )
        except Exception as exc:
            self.queue.put(("error", str(exc)))

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "maximum":
                    self.progress.configure(maximum=payload, value=0)
                elif kind == "progress":
                    self.progress.configure(value=payload)
                elif kind == "log":
                    self._append_log(str(payload))
                elif kind == "done":
                    self._append_log(str(payload))
                    self.status.set("完成")
                    self.start_button.configure(state="normal")
                    messagebox.showinfo("生成完成", str(payload))
                elif kind == "error":
                    self._append_log(f"生成失败：{payload}")
                    self.status.set("失败")
                    self.start_button.configure(state="normal")
                    messagebox.showerror("生成失败", str(payload))
        except Empty:
            pass
        finally:
            self.after(100, self._drain_queue)

    def _append_log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", f"{message}\n")
        self.log.see("end")
        self.log.configure(state="disabled")


def main() -> None:
    app = SoundCCApp()
    app.mainloop()
