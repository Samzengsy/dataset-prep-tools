import os
import json
import argparse
from typing import Dict

def parse_jsonl_file(file_path: str) -> Dict[str, str]:
    """解析JSONL文件，提取图片名称和对应的文本内容"""
    label_data = {}
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
                
            try:
                # 解析JSON行
                data = json.loads(line)
                
                # 提取文件名和文本
                filename = data.get('file_name', '')
                text = data.get('text', '')
                
                if filename and text:
                    label_data[filename] = text
                else:
                    print(f"警告: 第{line_num}行缺少必要字段")
                    
            except json.JSONDecodeError as e:
                print(f"错误: 第{line_num}行JSON解析失败 - {e}")
                continue
    
    print(f"从JSONL文件中解析出 {len(label_data)} 条记录")
    return label_data

# 执行Step 1
def run_step1_jsonl(jsonl_file_path: str, output_dir: str):
    """执行Step 1：解析JSONL标签文件"""
    
    print("开始执行Step 1: 解析JSONL标签文件")
    print(f"输入文件: {jsonl_file_path}")
    
    # 解析JSONL文件
    original_labels = parse_jsonl_file(jsonl_file_path)
    
    # 保存结果供后续步骤使用
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, "original_labels.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(original_labels, f, ensure_ascii=False, indent=2)
    
    print(f"Step 1 完成！原始标签已保存到: {output_file}")
    return original_labels

# 使用示例
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse JSONL labels and export to JSON.")
    parser.add_argument("--input-jsonl", required=True, help="Input JSONL file path")
    parser.add_argument("--output-dir", required=True, help="Output directory for JSON file")
    args = parser.parse_args()

    original_labels = run_step1_jsonl(args.input_jsonl, args.output_dir)
    print(f"成功处理 {len(original_labels)} 条记录")
