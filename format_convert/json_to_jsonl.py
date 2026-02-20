import json
import os
from glob import glob

def convert_json_to_jsonl(input_path, output_jsonl, merge=False):
    """将图片标注JSON文件转换为JSONL格式
    Args:
        input_path: 输入路径(文件或目录)
        output_jsonl: 输出JSONL文件路径
        merge: 是否合并多个JSON文件
    """
    all_data = []
    
    if os.path.isdir(input_path):
        json_files = glob(os.path.join(input_path, '*.json'))
        print(f"找到 {len(json_files)} 个JSON文件")
        
        for json_file in json_files:
            print(f"处理文件: {json_file}")
            with open(json_file, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_data.extend(data)
                else:
                    all_data.append(data)
    else:
        with open(input_path, 'r') as f:
            data = json.load(f)
            if isinstance(data, list):
                all_data.extend(data)
            else:
                all_data.append(data)
    
    # 写入JSONL文件
    with open(output_jsonl, 'w') as f:
        for item in all_data:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    
    print(f"成功写入 {len(all_data)} 条数据到 {output_jsonl}")

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, help='/your_input_dir/')
    parser.add_argument('--output', required=True, help='/your_output_dir/')
    args = parser.parse_args()
    
    convert_json_to_jsonl(args.input, args.output, merge=True)