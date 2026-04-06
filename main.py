import tkinter as tk
from tkinter import filedialog, ttk
import json
from pathlib import Path
import shutil

from util import (
    rename_file_exif,
    resize_jpg,
    build_datetime_cache,
    get_year_from_cache,
    RAW_EXTS,
    JPEG_EXTS,
    UNKNOWN_DT
)

# =========================
# 設定読み込み
# =========================

with open("settings.json", "r", encoding="utf-8") as f:
    settings = json.load(f)


# =========================
# GUI
# =========================

root = tk.Tk()
root.title("写真転送アプリ")


source_var = tk.StringVar(value=settings["default_source"])
raw_dest_var = tk.StringVar(value=settings["default_raw_dest"])
jpg_dest_var = tk.StringVar(value=settings["default_jpg_dest"])


def select_folder(var):
    folder = filedialog.askdirectory()
    if folder:
        var.set(folder)


def make_selector(row, label, var):
    tk.Label(root, text=label).grid(row=row, column=0)

    tk.Entry(root, textvariable=var, width=50).grid(row=row, column=1)

    tk.Button(
        root,
        text="参照",
        command=lambda: select_folder(var)
    ).grid(row=row, column=2)


make_selector(0, "転送元:", source_var)
make_selector(1, "RAW保存先:", raw_dest_var)
make_selector(2, "JPG保存先:", jpg_dest_var)


progress = ttk.Progressbar(
    root,
    orient="horizontal",
    length=400,
    mode="determinate"
)

progress.grid(row=4, column=0, columnspan=3, pady=10)


status_label = tk.Label(root, text="待機中")
status_label.grid(row=5, column=0, columnspan=3)


# =========================
# 転送処理
# =========================

def transfer_files():

    ok = 0
    skip = 0
    duplicate = 0

    source = Path(source_var.get())
    raw_dest = Path(raw_dest_var.get())
    jpg_dest = Path(jpg_dest_var.get())

    if not source.exists():
        status_label.config(text="転送元フォルダが存在しません")
        return

    status_label.config(text="Exif情報取得中...")

    try:
        datetime_cache = build_datetime_cache(source)
    except RuntimeError as e:
        status_label.config(text=str(e))
        return

    files = [
        f for f in source.rglob("*.*")
        if f.suffix.lower() in RAW_EXTS | JPEG_EXTS
    ]

    total = len(files)

    if total == 0:
        status_label.config(text="対象ファイルがありません")
        return

    progress["maximum"] = total

    for i, file in enumerate(files, start=1):

        dt = datetime_cache.get(file)

        if not dt:
            skip += 1
            update_progress(i, total)
            continue

        try:
            new_name = rename_file_exif(
                file,
                datetime_cache,
                "cam"
            )
        except Exception:
            skip += 1
            update_progress(i, total)
            continue

        ext = file.suffix.lower()

        year = get_year_from_cache(file, datetime_cache)

        if year == UNKNOWN_DT:
            year = UNKNOWN_DT

        if ext in RAW_EXTS:

            dst = raw_dest / year / new_name

            dst.parent.mkdir(parents=True, exist_ok=True)

            if dst.exists():
                duplicate += 1
            else:
                shutil.copy2(file, dst)
                ok += 1

        elif ext in JPEG_EXTS:

            dst = jpg_dest / year / new_name

            dst.parent.mkdir(parents=True, exist_ok=True)

            if dst.exists():
                duplicate += 1
            else:
                resize_jpg(
                    file,
                    dst,
                    settings["jpg_max_width"],
                    settings["jpg_max_height"]
                )
                ok += 1

        update_progress(i, total)

    status_label.config(
        text=(
            f"完了 "
            f"成功:{ok}枚 "
            f"重複:{duplicate}枚 "
            f"Exifなし:{skip}枚"
        )
    )


def update_progress(current, total):

    progress["value"] = current

    status_label.config(
        text=f"{current}/{total}"
    )

    root.update_idletasks()


# =========================
# 実行ボタン
# =========================

tk.Button(
    root,
    text="転送開始",
    command=transfer_files
).grid(row=3, column=1)


# =========================
# 起動
# =========================

root.mainloop()