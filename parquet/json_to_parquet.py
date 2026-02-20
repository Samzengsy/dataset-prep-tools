import json
import duckdb
from pathlib import Path
from typing import List, Dict, Any
import os
import glob

def process_json_to_parquet(
    json_path: str,
    output_parquet: str,
    image_dir: str = None,
    data_type: str = "train",
    batch_mode: bool = False
) -> None:
    """
    将JSON文件转换为Parquet格式
    
    参数:
        json_path: 输入JSON文件路径
        output_parquet: 输出Parquet文件路径
        image_dir: 图片目录路径(可选)
        data_type: 数据类型(train/test)
    """
    # 处理输入路径
    json_files = []
    if os.path.isdir(json_path):
        # 如果是目录，获取所有JSON文件
        json_files = glob.glob(os.path.join(json_path, '*.json'))
        if not json_files:
            raise FileNotFoundError(f"目录中没有找到JSON文件: {json_path}")
    elif json_path.endswith('.json') and os.path.exists(json_path):
        # 单个JSON文件
        json_files = [json_path]
    else:
        # 尝试通配符匹配
        json_files = glob.glob(json_path)
        if not json_files:
            raise FileNotFoundError(f"没有找到匹配的文件: {json_path}")

    # 读取所有JSON文件数据
    data = []
    for file in json_files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                file_data = json.load(f)
                if isinstance(file_data, list):
                    data.extend(file_data)
                else:
                    data.append(file_data)
            print(f"成功加载JSON文件: {file}")
        except Exception as e:
            print(f"加载JSON文件失败 {file}: {str(e)}")
            continue
    
    # 初始化DuckDB连接
    conn = duckdb.connect()
    
    # 创建内存表结构
    conn.execute("""
    CREATE TABLE IF NOT EXISTS image_qa (
        id INTEGER,
        conversation_id INTEGER,
        images BLOB[],
        image_paths VARCHAR[],
        question VARCHAR,
        answer VARCHAR,
        task_types VARCHAR[],
        data_type VARCHAR
    )
    """)
    
    # 处理数据
    rows = []
    conversation_id = 1
    current_id = 1
    
    # 假设每个JSON文件代表一轮对话
    for item in data if isinstance(data, list) else [data]:
        # 提取问题和答案
        questions = []
        answers = []
        
        for conv in item.get('conversations', []):
            if conv['from'] == 'human':
                questions.append(conv['value'])
            elif conv['from'] == 'gpt':
                answers.append(conv['value'])
        
        # 确保问题和答案数量匹配
        min_len = min(len(questions), len(answers))
        questions = questions[:min_len]
        answers = answers[:min_len]
        # 处理多图片逻辑 - 添加详细调试
        image_paths = []
        image_binaries = []
        
        image_files = item.get('image', [])
        if not isinstance(image_files, list):
            image_files = [image_files] if image_files else []
        
        print(f"找到 {len(image_files)} 个图片文件需要处理")
            
        for img_file in image_files:
            if not img_file:
                print("跳过空图片文件名")
                continue
                
            img_path = os.path.join(image_dir, img_file) if image_dir else img_file
            print(f"尝试加载图片: {img_path}")
            
            if not os.path.exists(img_path):
                print(f"图片不存在: {img_path}")
                continue
                
            try:
                with open(img_path, 'rb') as img_f:
                    img_data = img_f.read()
                    if img_data:
                        image_paths.append(img_path)
                        image_binaries.append(img_data)
                        print(f"成功加载图片: {img_path} (大小: {len(img_data)}字节)")
                    else:
                        print(f"图片数据为空: {img_path}")
            except Exception as e:
                print(f"图片加载错误: {img_path} - {str(e)}")
        
        # 为每个问答对创建一行
        for q, a in zip(questions, answers):
            # 确保所有数组类型字段正确处理
            row_data = {
                'id': current_id,
                'conversation_id': conversation_id,
                'images': image_binaries if image_binaries else [],
                'image_paths': image_paths if image_paths else [],
                'question': q,
                'answer': a,
                'task_types': ['图表识别'],  # 数组形式
                'data_type': data_type    # 数组形式
            }
            print(f"准备插入数据: { {k: type(v) for k, v in row_data.items()} }")
            rows.append(row_data)
            current_id += 1
        
        conversation_id += 1
    
    # 插入数据到DuckDB
    for row in rows:
        # 使用参数化查询插入数据
        conn.execute("""
        INSERT INTO image_qa VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?
        )
        """, (
            row['id'],
            row['conversation_id'],
            row['images'] if row['images'] else None,  # 处理空二进制数据
            row['image_paths'] if row['image_paths'] else None,
            row['question'],
            row['answer'],
            row['task_types'],
            row['data_type']
        ))
    
    # 写入Parquet文件
    conn.execute(f"""
    COPY (SELECT * FROM image_qa) TO '{output_parquet}' (FORMAT PARQUET)
    """)
    
    conn.close()
    print(f"成功生成Parquet文件: {output_parquet}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='将JSON转换为Parquet格式')
    parser.add_argument('--json', type=str, required=True, help='输入JSON文件路径')
    parser.add_argument('--output', type=str, required=True, help='输出Parquet文件路径')
    parser.add_argument('--image-dir', type=str, help='图片目录路径')
    parser.add_argument('--data-type', type=str, choices=['train', 'test'], default='train', help='数据类型(train/test)')
    
    args = parser.parse_args()
    
    process_json_to_parquet(
        json_path=args.json,
        output_parquet=args.output,
        image_dir=args.image_dir,
        data_type=args.data_type
    )