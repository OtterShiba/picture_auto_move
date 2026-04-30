import subprocess
import json
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL import ImageOps

RAW_EXTS = {".raf", ".arw", ".cr2", ".cr3", ".nef", ".orf", ".rw2"}
JPEG_EXTS = {".jpg", ".jpeg"}

UNKNOWN_DT = "Unknown_Date"
UNKNOWN_DT_dir = "Unknown"  # Exifなしのときのフォルダ名"   
UNKNOWN_CAMERA = "Unknown_Camera"


# =========================
# ExifTool バッチ取得
# =========================
def get_metadata_batch(files: list[Path]) -> dict[Path, dict]:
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
        "-Make",
        "-Model",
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

    out: dict[Path, dict[str, str | None]] = {}

    for item in data:
        src = Path(item["SourceFile"])
        out[src] ={
                "DateTimeOriginal": item.get("DateTimeOriginal"),
                "Make": item.get("Make"),
                "Model": item.get("Model")
        }
    # ExifToolに出てこないファイル対策
    for f in files:
        if f not in out:
            out[f] = {}

    return out


def get_year_from_cache(
    file_path: Path,
    metadata_cache: dict[Path, dict]
) -> str:

    meta = metadata_cache.get(file_path)

    if not meta:
        return UNKNOWN_DT

    dt_str = meta.get("DateTimeOriginal")

    if not dt_str:
        return UNKNOWN_DT

    try:
        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
        return dt.strftime("%Y")
    except Exception:
        return UNKNOWN_DT

# =========================
# キャッシュ生成
# =========================
def build_metadata_cache(source_dir: Path) -> dict[Path, dict]:
    files = [
        f for f in list(source_dir.rglob("*.*"))
        if f.suffix.lower() in RAW_EXTS | JPEG_EXTS
    ]
    return get_metadata_batch(files)

# =========================
# カメラ名取得
# =========================
def get_camera_name(file_path, metadata_cache):
    meta = metadata_cache.get(file_path)

    if not meta:
        return UNKNOWN_CAMERA

    model = meta.get("Model")
    
    if not model:
        return UNKNOWN_CAMERA

    return model.replace(" ", "")

# =========================
# リネーム
# =========================
def rename_file_exif(
    file_path: Path,
    metadata_cache: dict[Path, dict]
) -> str:
    
    suffix = file_path.suffix.lower()
    original_file_name = file_path.stem

    meta = metadata_cache.get(file_path)

    # ExifなしのときはUnknown_Date
    if not meta:
        dt_str = None
    else:
        dt_str = meta.get("DateTimeOriginal")

    if not dt_str:
        dt_part = UNKNOWN_DT
    else:
        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
        dt_part = dt.strftime("%Y%m%d_%H%M%S")

    cam_name = get_camera_name(file_path, metadata_cache)

    return f"{dt_part}_{cam_name}_{original_file_name}{suffix}"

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