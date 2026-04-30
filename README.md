# 写真転送用スクリプト 
デジタルカメラで撮影した写真をPCへ取り込み、RAW / JPG を自動振り分け・リネーム・リサイズしてクラウド同期フォルダへ転送するGUIツール。

## 目的 

デジカメで撮った写真は、スマホで撮ったものに比べて、 クラウドへのオートアップロードがないので、保存と管理が面倒。スマホ写真のように「挿すだけで整理される状態」を実現する。

##　本アプリは以下を自動化する：

・RAWファイル転送
・JPGファイル転送
・Exif撮影日時によるリネーム
・JPG画像サイズ縮小
・既存ファイルの重複スキップ
・GUI操作対応
・進捗表示


## 要件 
- guiで転送先1(RAW保存先)、転送先2(jpg保存先)と転送元フォルダを指定してから実行できる。 
- 転送元と転送先フォルダは都度任意指定するが、初期値はセッティングファイルで定義できる。 
- 転送開始前に、転送元と転送先のファイルチェック、同じものがある場合はスキップ 
- 進捗状況はGUIで表示される。
- 実行の度に、ログファイルが出力される。
- Exifの無いjpegファイルはUnknown_Date　Unknown_Cameraでリネーム
- Exifの無いRawファイルはスキップする。

## プロジェクトフォルダの構成
- picture_auto_move
    - env
    - main.py
    - util.py
    - README.md
    - settings.json
    - logs

## ログ出力
```
logs/transfer_YYYYMMDD.log
```
- 成功枚数
- 重複枚数
- Exifなし
- 保存先

## setting.jsonの仕様
```
{
  "default_source": "D:/DCIM",
  "default_raw_dest": "C:/Users/ユーザー名/AmazonPhoto/RAW",
  "default_jpg_dest": "C:/Users/ユーザー名/pCloud/JPG",
  "jpg_max_width": 1920,
  "jpg_max_height": 1080
}
```

## アプリの動き、使用感 
1. SDカードをPCに接続、
2. アプリ起動する。 
3. 転送元、転送先フォルダ指定(GUI)
4. RAW → リネーム、amazonphotoの同期フォルダへ  jpg → リネーム、解像度調整、pcloudの同期フォルダへ 


## リネーム規則
⁻ YYYYMMDD_HHMMSS_{CameraModel}_{OriginalName}.jpg(raf)

 
## フォルダ分け
- 2025
  - 20250628_151915_XT30_DSCF1146.jpg
  - 20250628_160117_XT30_DSCF1147.jpg
- 2026
  - 20260428_160117_XT30_DSCF1148.jpg
  - 20260428_160117_XT30_DSCF1149.jpg
- unknown
  - Unknown_Date_Unknown_Camera_DSCF1150.jpg

## 動作条件
- 動作にはExiftoolsが必須、
インストール確認
```
exiftool -ver
```
## 使用ライブラリ
- tkinter
- json
- subprocess
- os
- shutil
- datetime
- Pillow

# 対応ファイル形式

RAW：
```
.raf
.cr2
.nef
.arw
.cr3
.orf
.rw2
```

JPG：
```
.jpg
.jpeg
```