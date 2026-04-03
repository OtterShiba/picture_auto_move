import tkinter as tk
from tkinter import filedialog, ttk
import json
from pathlib import Path
import shutil
from util import rename_file_exif, resize_jpg, build_datetime_cache, get_year_from_cache

JPEG_EXTS = {".jpg", ".jpeg"}
RAW_EXTS = {".raf", ".arw", ".cr2", ".cr3", ".nef", ".orf", ".rw2"}

# 設定読み込み
with open("settings.json", "r", encoding="utf-8") as f:
    settings = json.load(f)

root = tk.Tk()
root.title("写真転送アプリ")

# フォルダ選択
source_var = tk.StringVar(value=settings["default_source"])
raw_dest_var = tk.StringVar(value=settings["default_raw_dest"])
jpg_dest_var = tk.StringVar(value=settings["default_jpg_dest"])

def select_folder(var):
    folder = filedialog.askdirectory()
    if folder:
        var.set(folder)

tk.Label(root, text="転送元:").grid(row=0, column=0)
tk.Entry(root, textvariable=source_var, width=50).grid(row=0, column=1)
tk.Button(root, text="参照", command=lambda: select_folder(source_var)).grid(row=0, column=2)

tk.Label(root, text="RAW保存先:").grid(row=1, column=0)
tk.Entry(root, textvariable=raw_dest_var, width=50).grid(row=1, column=1)
tk.Button(root, text="参照", command=lambda: select_folder(raw_dest_var)).grid(row=1, column=2)

tk.Label(root, text="JPG保存先:").grid(row=2, column=0)
tk.Entry(root, textvariable=jpg_dest_var, width=50).grid(row=2, column=1)
tk.Button(root, text="参照", command=lambda: select_folder(jpg_dest_var)).grid(row=2, column=2)

progress = ttk.Progressbar(root, orient="horizontal", length=400, mode="determinate")
progress.grid(row=4, column=0, columnspan=3, pady=10)

status_label = tk.Label(root, text="待機中")
status_label.grid(row=5, column=0, columnspan=3)

ok = 0
skip = 0

def transfer_files():
    source = Path(source_var.get())
    raw_dest = Path(raw_dest_var.get())
    jpg_dest = Path(jpg_dest_var.get())

    files = list(source.rglob("*.*"))
    files = [f for f in files if f.suffix.lower() in RAW_EXTS | JPEG_EXTS]

    datetime_cache = build_datetime_cache(source)

    try:
        datetime_cache = build_datetime_cache(source)
    except RuntimeError as e:
        status_label.config(text=str(e))
        return

    total = len(files)
    progress["maximum"] = total

    
    for i, file in enumerate(files, start=1):
        dt = datetime_cache.get(file)

        if not dt:
            skip += 1
            progress["value"] = i
            status_label.config(text=f"{i}/{total}")
            root.update_idletasks()
            continue

        try:
            new_name = rename_file_exif(file, datetime_cache, "cam")
        except Exception:
            skip += 1
            continue

        ext = file.suffix.lower()

        if ext in RAW_EXTS:
            dst = raw_dest / new_name
            if not dst.exists():
                shutil.copy2(file, dst)
                ok += 1

        elif ext in JPEG_EXTS:
            year = get_year_from_cache(file, datetime_cache)
            dst = jpg_dest / year / new_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                resize_jpg(file, dst,
                           settings["jpg_max_width"],
                           settings["jpg_max_height"])
                ok += 1

        progress["value"] = i
        status_label.config(text=f"{i}/{total}")
        root.update_idletasks()

    status_label.config(
        text=f"完了  成功:{ok}枚  スキップ(Exifなし):{skip}枚"
    )

tk.Button(root, text="転送開始", command=transfer_files).grid(row=3, column=1)

root.mainloop()