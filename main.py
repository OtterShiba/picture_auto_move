import tkinter as tk
from tkinter import filedialog, ttk
import json
from pathlib import Path
import shutil
import logging
from datetime import datetime
from util import (
    rename_file_exif,
    resize_jpg,
    build_metadata_cache,
    get_year_from_cache,
    RAW_EXTS,
    JPEG_EXTS,
    UNKNOWN_DT,
    UNKNOWN_DT_dir
)
# =========================
# ロギング設定
# =========================

log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f"transfer_{datetime.now():%Y%m%d_%H%M%S}.log"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler()
    ]
)


# =========================
# 設定読み込み
# =========================

try:
    with open("settings.json", "r", encoding="utf-8") as f:
        settings = json.load(f)
except Exception as e:
    logging.error(f"settings.json 読み込み失敗: {e}")
    settings = {
        "default_source": "",
        "default_raw_dest": "",
        "default_jpg_dest": "",
        "jpg_max_width": 1920,
        "jpg_max_height": 1080
    }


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
        logging.error("転送元フォルダが存在しません")
        return

    status_label.config(text="Exif情報取得中...")

    try:
        metadata_cache = build_metadata_cache(source)
    except RuntimeError as e:
        status_label.config(text=str(e))
        logging.error(str(e))
        return

    files = [
        f for f in source.rglob("*.*")
        if f.suffix.lower() in RAW_EXTS | JPEG_EXTS
    ]
    

    total = len(files)

    if total == 0:
        status_label.config(text="対象ファイルがありません")
        logging.warning("対象ファイルがありません")
        return
    logging.info(f"対象ファイル数: {total}")


    progress["maximum"] = total

    for i, file in enumerate(files, start=1):

        meta = metadata_cache.get(file)
        ext = file.suffix.lower()

        has_datetime = meta and meta.get("DateTimeOriginal")

        # =========================
        # RAW処理
        # =========================
        if ext in RAW_EXTS:

            if not has_datetime:
                skip += 1
                logging.warning(f"RAW Exifなし: {file}")
                update_progress(i, total)
                continue

            new_name = rename_file_exif(file, metadata_cache)
            year = get_year_from_cache(file, metadata_cache)

            dst = raw_dest / year / new_name


        # =========================
        # JPEG処理
        # =========================
        elif ext in JPEG_EXTS:

            try:
                new_name = rename_file_exif(file, metadata_cache)
            except Exception:
                # 念のためのフォールバック（通常ここは来ない）
                new_name = f"{UNKNOWN_DT}_{file.stem}{ext}"

            # Exifなし → Unknownフォルダ
            if not has_datetime:
                year = UNKNOWN_DT_dir
                logging.warning(f"JPEG Exifなし: {file}")
            else:
                year = get_year_from_cache(file, metadata_cache)

            dst = jpg_dest / year / new_name


        # =========================
        # その他
        # =========================
        else:
            skip += 1
            logging.warning(f"対応していない拡張子: {file}")
            update_progress(i, total)
            continue


        # =========================
        # 共通処理
        # =========================
        dst.parent.mkdir(parents=True, exist_ok=True)

        if dst.exists():
            duplicate += 1
        else:
            if ext in RAW_EXTS:
                shutil.copy2(file, dst)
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

    # ログ出力（追加部分）
    logging.info("========== 転送処理完了 ==========")
    logging.info(f"転送元: {source}")
    logging.info(f"RAW保存先: {raw_dest}")
    logging.info(f"JPG保存先: {jpg_dest}")
    logging.info(f"成功: {ok}枚")
    logging.info(f"重複: {duplicate}枚")
    logging.info(f"スキップ: {skip}件")
    logging.info("=================================")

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