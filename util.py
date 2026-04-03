import subprocess
import json
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL import ImageOps

RAW_EXTS = {".raf", ".arw", ".cr2", ".cr3", ".nef", ".orf", ".rw2"}
JPEG_EXTS = {".jpg", ".jpeg", ".tif", ".tiff"}

UNKNOWN_DT = "Unknown"


# =========================
# ExifTool バッチ取得
# =========================
def get_datetimes_batch(files: list[Path]) -> dict[Path, str]:
    """
    ExifToolを1回だけ起動して、
    DateTimeOriginalをまとめて取得。
    EXIFが無い場合は Unknown。
    """
    if not files:
        return {}

    cmd = [
        "exiftool",
        "-DateTimeOriginal",
        "-json",
    ] + [str(f) for f in files]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        data = json.loads(result.stdout)
    except Exception as e:
        raise RuntimeError("Exiftool 実行失敗") from e

    out: dict[Path, str | None] = {}

    for item in data:
        src = Path(item["SourceFile"])
        out[src] = item.get("DateTimeOriginal")
    # ExifToolに出てこないファイル対策
    for f in files:
        if f not in out:
            out[f] = None

    return out

def get_year_from_cache(file_path: Path, datetime_cache: dict[Path, str]) -> str:
    dt_str = datetime_cache.get(file_path, UNKNOWN_DT)

    if dt_str == UNKNOWN_DT: 
        return UNKNOWN_DT
    else:
        try:
            dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
            return dt.strftime("%Y")
        except Exception:
            return UNKNOWN_DT

# =========================
# キャッシュ生成
# =========================
def build_datetime_cache(source_dir: Path) -> dict[Path, str]:
    files = [
        f for f in list(source_dir.rglob("*.*"))
        if f.suffix.lower() in RAW_EXTS | JPEG_EXTS
    ]
    return get_datetimes_batch(files)


# =========================
# リネーム
# =========================
def rename_file_exif(
    file_path: Path,
    datetime_cache: dict[Path, str],
    cam_name="cam"
) -> str:

    dt_str = datetime_cache.get(file_path)

    if dt_str is None:
        raise ValueError("Exifなし")
    
    dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
    dt_part = dt.strftime("%Y%m%d_%H%M%S")

    original_file_name = file_path.stem
        
    return (
        f"{dt_part}_"
        f"{cam_name}_"
        f"{original_file_name}"
        f"{file_path.suffix.lower()}"
    )


# =========================
# JPGリサイズ
# =========================
def resize_jpg(
    src: Path,
    dst: Path,
    max_width=1920,
    max_height=1080
):
    with Image.open(src) as img:
        exif = img.info.get("exif")
        img = ImageOps.exif_transpose(img)
        img.thumbnail((max_width, max_height))
        img.save(
            dst,
            exif=exif,
            quality=85,
            subsampling=2,
            optimize=True
        )