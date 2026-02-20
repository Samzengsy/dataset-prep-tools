import os
import json
import argparse
from typing import Dict

def parse_label_file(file_path: str) -> Dict[str, str]:
    """解析label文件，提取图片名称和对应的OCR内容"""
    label_data = {}
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
                
            # 找到.jpg后的空格位置
            jpg_pos = line.find('.jpg ')
            if jpg_pos == -1:
                continue
                
            filename = line[:jpg_pos + 4]  # 包含.jpg
            ocr_content = line[jpg_pos + 5:]  # .jpg后面的内容
            
            label_data[filename] = ocr_content
    
    print(f"从label文件中解析出 {len(label_data)} 条记录")
    return label_data

def main():
    parser = argparse.ArgumentParser(description="Parse text labels and export to JSON.")
    parser.add_argument("--input-txt", required=True, help="Input label txt file")
    parser.add_argument("--output-dir", required=True, help="Output directory for JSON file")
    args = parser.parse_args()

    original_labels = parse_label_file(args.input_txt)
    os.makedirs(args.output_dir, exist_ok=True)

    with open(os.path.join(args.output_dir, "original_labels_1.json"), 'w', encoding='utf-8') as f:
        json.dump(original_labels, f, ensure_ascii=False, indent=2)

    print("Step 1 完成！原始标签已保存")


if __name__ == "__main__":
    main()
