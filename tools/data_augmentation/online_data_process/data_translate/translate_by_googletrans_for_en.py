import os
import json
import pandas as pd
from googletrans import Translator
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

translator = Translator()


def translate_text(text: str, target_language: str, max_retries: int = 3) -> str:
    """
    翻译文本，带重试机制
    """
    # 添加空值检查
    if not text or text.strip() == "":
        print(f"⚠️ 跳过空文本翻译")
        return text

    for attempt in range(max_retries):
        try:
            result = translator.translate(text, dest=target_language)
            time.sleep(0.1)  # 避免API限制
            print(f"✅ 翻译成功: {text[:30]}... -> {target_language}")
            return result.text
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"⚠️ 翻译失败，正在重试 ({attempt + 1}/{max_retries}): {e}")
                time.sleep(1)
            else:
                print(f"❌ 翻译失败，已达最大重试次数: {e}")
                return text  # 返回原文本


def translate_query(query):
    print(f"🔄 开始翻译query: {query[:50]}...")
    query_ar = translate_text(query, "ar")
    print(f"✅ Query翻译完成")
    return query_ar


def translate_history_content(history):
    print(f"🔄 开始翻译history，共{len(history)}条...")
    history_ar = []
    for i, item in enumerate(history):
        print(f"   📝 翻译history项 {i + 1}/{len(history)}")
        content = item.get("content", "")
        content_ar = translate_query(content)
        output_item = {
            "role": item.get("role"),
            "content": content_ar
        }
        history_ar.append(output_item)
    print(f"✅ History翻译完成")
    return history_ar


def translate_react_final_answer(react_label):
    print(f"🔄 开始翻译react_label，共{len(react_label)}条...")
    output_react_label = []
    for i, item in enumerate(react_label):
        print(f"   🎯 处理react_label项 {i + 1}/{len(react_label)}")
        final_answer = item["content"].get("final_answer_en", "")
        if not final_answer:
            print(f"   ⏭️ final_answer为空，跳过翻译")
            output_react_label.append(item)
        else:
            print(f"   🔄 翻译final_answer: {final_answer[:30]}...")
            final_answer_ar = translate_query(final_answer)
            content = item.get("content", {}).copy()
            content["final_answer_ar"] = final_answer_ar
            output_item = {
                "role": item.get("role"),
                "content": content
            }
            output_react_label.append(output_item)
    print(f"✅ React_label翻译完成")
    return output_react_label


def process_and_write_single_item(item, output_file_handle, item_index, total_items):
    """处理单条数据并立即写入文件"""
    print(f"\n🚀 [{item_index}/{total_items}] 开始处理单条数据...")

    try:
        # 需要翻译的信息
        query_en = item.get("query_en", "")
        history_en = item.get("history_en", [])

        # 翻译
        print(f"1️⃣ 翻译query_en...")
        query_ar = translate_query(query_en)

        history_ar = []
        if history_en:
            print(f"2️⃣ 翻译history...")
            history_ar = translate_history_content(history_en)
        else:
            print(f"2️⃣ History为空，跳过翻译")

        item["query_en"] = query_en
        item["query_ar"] = query_ar
        item["history_en"] = history_en
        item["history_ar"] = history_ar

        # 立即写入文件 (JSONL格式)
        print(f"💾 写入第{item_index}条数据到文件...")
        json_line = json.dumps(item, ensure_ascii=False)
        output_file_handle.write(json_line + '\n')
        output_file_handle.flush()  # 确保立即写入磁盘

        print(f"✅ 第{item_index}条数据处理并写入完成")
        return True

    except Exception as e:
        print(f"❌ 第{item_index}条数据处理失败: {e}")
        return False


def process_single_file(input_file, output_file):
    print(f"\n{'=' * 50}")
    print(f"📁 处理文件: {os.path.basename(input_file)}")
    print(f"{'=' * 50}")

    try:
        # 1. 读取文件要处理的数据
        data = []
        print(f"📖 正在读取文件: {input_file}")

        with open(input_file, 'r', encoding='utf-8-sig') as f:
            content = f.read().strip()

            # 判断文件格式
            if content.startswith('[') and content.endswith(']'):
                # JSON数组格式
                data = json.loads(content)
                print(f"📋 检测到JSON数组格式，共{len(data)}条数据")
            else:
                # JSONL格式（每行一个JSON对象）
                for line_num, line in enumerate(content.split('\n'), 1):
                    line = line.strip()
                    if line:
                        try:
                            data.append(json.loads(line))
                        except json.JSONDecodeError as e:
                            print(f"⚠️ 第{line_num}行JSON解析失败: {e}")
                print(f"📋 检测到JSONL格式，共{len(data)}条有效数据")

        if not data:
            print(f"⚠️ 文件为空或无有效数据: {input_file}")
            return

        # 2. 打开输出文件，逐条处理和写入数据
        print(f"🔄 开始处理{len(data)}条数据，逐条写入文件...")
        success_count = 0

        # 🔧 关键修改：打开文件句柄，逐条写入
        with open(output_file, 'w', encoding='utf-8') as output_f:
            for i, item in enumerate(data, 1):
                print(f"\n📍 处理进度: {i}/{len(data)} ({i / len(data) * 100:.1f}%)")

                success = process_and_write_single_item(item, output_f, i, len(data))
                if success:
                    success_count += 1
                    print(f"📊 当前成功率: {success_count}/{i} ({success_count / i * 100:.1f}%)")

        print(f"\n🎉 文件处理完成: {os.path.basename(input_file)}")
        print(f"📊 最终统计: 成功 {success_count}/{len(data)} 条数据")
        print(f"📁 输出文件: {output_file} (JSONL格式)")

    except Exception as e:
        print(f"❌ 处理文件时发生错误: {input_file}")
        print(f"❌ 错误详情: {e}")
        raise


def process_file_wrapper(args):
    """文件处理包装器，用于多线程处理多个文件"""
    filename, input_dir, output_dir, file_index, total_files = args

    print(f"\n{'=' * 60}")
    print(f"🚀 [{file_index}/{total_files}] 开始处理: {filename}")
    print(f"{'=' * 60}")

    input_file = os.path.join(input_dir, filename)
    # 🔧 输出文件名添加 .jsonl 后缀以明确格式
    output_filename = os.path.splitext(filename)[0] + '.jsonl'
    output_file = os.path.join(output_dir, output_filename)

    try:
        process_single_file(input_file, output_file)
        success_msg = f"✅ 成功: {filename} -> {output_filename}"
        print(f"\n🎉 {success_msg}")
        return success_msg
    except Exception as e:
        error_msg = f"❌ 失败: {filename} - {str(e)}"
        print(f"\n💥 {error_msg}")
        return error_msg


def process_batch_files():
    """批量处理文件（多线程处理多个文件）"""
    print(f"🚀 开始批量处理...")

    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\新增2\新增QA类场景_query泛化"
    output_dir = os.path.join(os.path.dirname(input_dir), "translate")
    os.makedirs(output_dir, exist_ok=True)

    # 获取所有需要处理的文件
    input_files = [f for f in os.listdir(input_dir) if
                   f.endswith(".json") and os.path.isfile(os.path.join(input_dir, f))]

    if not input_files:
        print("⚠️ 没有找到需要处理的JSON文件")
        return

    print(f"🎯 准备处理 {len(input_files)} 个文件")
    print(f"📂 输入目录: {input_dir}")
    print(f"📂 输出目录: {output_dir}")
    print(f"📝 输出格式: JSONL (每行一个JSON对象，支持逐条写入)")

    start_time = time.time()

    # 准备参数
    file_args = [
        (filename, input_dir, output_dir, i + 1, len(input_files))
        for i, filename in enumerate(input_files)
    ]

    # 多线程处理文件
    max_workers = min(2, len(input_files))
    results = []

    print(f"🔧 使用{max_workers}个线程处理")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_file = {executor.submit(process_file_wrapper, args): args[0] for args in file_args}

        completed_count = 0
        for future in as_completed(future_to_file):
            filename = future_to_file[future]
            completed_count += 1

            try:
                result = future.result()
                results.append(result)
                print(
                    f"📊 整体进度: {completed_count}/{len(input_files)} ({completed_count / len(input_files) * 100:.1f}%)")
            except Exception as e:
                error_result = f"❌ {filename} - 处理异常: {str(e)}"
                results.append(error_result)
                print(f"💥 {error_result}")

    # 最终统计
    total_time = time.time() - start_time
    success_count = sum(1 for r in results if r.startswith("✅"))

    print(f"\n{'=' * 80}")
    print(f"🎉 批量处理完成!")
    print(f"📊 处理统计:")
    print(f"   - 总文件数: {len(input_files)}")
    print(f"   - 成功数: {success_count}")
    print(f"   - 失败数: {len(input_files) - success_count}")
    print(f"   - 总耗时: {total_time:.2f}秒")
    print(f"   - 平均每文件: {total_time / len(input_files):.2f}秒")
    print(f"   - 输出格式: JSONL")
    print(f"{'=' * 80}")


if __name__ == '__main__':
    process_batch_files()
