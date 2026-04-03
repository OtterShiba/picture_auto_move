from pathlib import Path

def build_for_ai_chat():
    base_dir = Path(__file__).parent
    project_dir = base_dir.parent
    include_file = base_dir / "chat_include"
    output_file = base_dir / "for_AI_chat"

    if not include_file.exists():
        raise FileNotFoundError("chat_include が見つかりません")

    # chat_include を読み込む（空行は無視）
    with include_file.open("r", encoding="utf-8") as f:
        target_files = [line.strip() for line in f if line.strip()]

    success_count = 0
    fail_count = 0

    with output_file.open("w", encoding="utf-8") as out:
        for filename in target_files:
            file_path = project_dir / filename

            if not file_path.exists():
                print(f"[失敗] {filename} が見つかりません")
                print("DEBUG:", file_path)
                fail_count += 1
                continue

            try:
                with file_path.open("r", encoding="utf-8") as src:
                    content = src.read()

                # ファイル区切り
                out.write("\n" + "=" * 14 + "\n")
                out.write("File Name:")
                out.write(f"{filename}\n\n")
                out.write(content)

                print(f"[成功] {filename} を読み込みました")
                success_count += 1

            except Exception as e:
                print(f"[失敗] {filename} の読み込み中にエラー: {e}")
                fail_count += 1

    print("\n===== 処理結果 =====")
    print(f"成功: {success_count} 件")
    print(f"失敗: {fail_count} 件")


if __name__ == "__main__":
    build_for_ai_chat()