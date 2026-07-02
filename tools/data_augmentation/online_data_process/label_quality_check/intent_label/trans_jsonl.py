import glob
import json
import logging
import os


def jsonl_to_json(input_path, output_path):
    """将单个 JSONL 文件转换为 JSON 文件（支持 BOM 处理）"""
    try:
        # 使用 'utf-8-sig' 解码以处理 BOM
        with open(input_path, 'r', encoding='utf-8-sig') as f:
            data = [json.loads(line.strip()) for line in f]

        # 写入 JSON 文件（不添加 BOM）
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    except Exception as e:
        logging.error(f"❌ 处理 {input_path} 时出错: {str(e)}")


def batch_convert():
    """批量处理当前目录下的所有 .jsonl 文件"""
    jsonl_files = glob.glob('*.jsonl')

    if not jsonl_files:
        return

    for file in jsonl_files:
        base_name = os.path.splitext(file)[0]
        output_file = f"{base_name}.json"
        jsonl_to_json(file, output_file)


if __name__ == "__main__":
    batch_convert()
