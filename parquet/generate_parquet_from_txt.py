import json
import duckdb
import os
import random
import argparse
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
from pathlib import Path

class DatasetProcessor(ABC):
    """数据集处理基类"""
    
    def __init__(self, output_parquet: str):
        self.output_parquet = output_parquet
        self.data = []
        self.current_id = 1
    
    @abstractmethod
    def get_task_type(self) -> str:
        """返回任务类型"""
        pass
    
    @abstractmethod
    def get_question_templates(self) -> List[str]:
        """返回问题模板列表"""
        pass
    
    @abstractmethod
    def process_text(self, text: str) -> str:
        """处理文本内容"""
        pass
    
    @abstractmethod
    def parse_label_line(self, line: str) -> Optional[tuple]:
        """解析标签文件行，返回(image_name, text)或None"""
        pass

class EnglishHandwritingProcessor(DatasetProcessor):
    """英文手写体处理器"""
    
    def get_task_type(self) -> str:
        return "英文手写体识别"
    
    def get_question_templates(self) -> List[str]:
        return [
            "Please recognize the text in this image",
            "Extract all text content from the picture",
            "Identify the text shown in this image", 
            "Convert the text in this image to readable format",
            "What does this image say?",
            "Read the handwritten text in this image",
            "Transcribe the text shown in the picture",
            "What is written in this image?",
            "请识别图片中的手写文本",
            "提取图像中的所有文字内容"
        ]
    
    def process_text(self, text: str) -> str:
        """英文手写体文本处理"""
        text = ' '.join(text.split())  # 规范化空格
        return text.strip()
    
    def parse_label_line(self, line: str) -> Optional[tuple]:
        """解析标签行：图片名\t文本内容"""
        line = line.strip()
        if not line:
            return None
        
        # 使用tab分隔符分割，最多分割1次
        parts = line.split('\t', 1)
        if len(parts) != 2:
            print(f"警告: 标签行格式不正确: {line[:50]}...")
            return None
        
        image_name, text = parts
        return image_name.strip(), text.strip()

class MathFormulaProcessor(DatasetProcessor):
    """数学公式处理器"""
    
    def get_task_type(self) -> str:
        return "手写体数学公式识别"
    
    def get_question_templates(self) -> List[str]:
        return [
            "请识别图片中的数学公式",
            "提取图像中的数学表达式",
            "读取这张图片里的数学公式",
            "请将图中的数学公式转换为文本",
            "这张图片上的数学公式是什么？",
            "识别图片中的算术表达式",
            "请读出图中的数学计算式",
            "请用LaTeX格式输出图片中的数学公式",
            "Please extract the mathematical formula from this image",
            "Convert the math expression in this image to LaTeX format"
        ]
    
    def process_text(self, text: str) -> str:
        """数学公式文本处理 - LaTeX清理"""
        import re
        cleaned = re.sub(r'\{\s+', '{', text)
        cleaned = re.sub(r'\s+\}', '}', cleaned)
        cleaned = re.sub(r'\s+([+\-=])\s+', r'\1', cleaned)
        cleaned = re.sub(r'(\d)\s+(\d)', r'\1\2', cleaned)
        cleaned = re.sub(r'(?<!\\[a-zA-Z])\s+', '', cleaned)
        cleaned = re.sub(r'\s{2,}', ' ', cleaned)
        return cleaned.strip()
    
    def parse_label_line(self, line: str) -> Optional[tuple]:
        """解析标签行：图片名\t数学公式"""
        line = line.strip()
        if not line:
            return None
        
        # 使用tab分隔符分割，最多分割1次
        parts = line.split('\t', 1)
        if len(parts) != 2:
            print(f"警告: 标签行格式不正确: {line[:50]}...")
            return None
        
        image_name, formula = parts
        return image_name.strip(), formula.strip()
def load_step3_cleaned_data(cleaned_json_file: str) -> Dict[str, str]:
    """
    加载Step3清洗后的JSON数据
    """
    labels = {}
    
    if not os.path.exists(cleaned_json_file):
        print(f"Step3清洗文件不存在: {cleaned_json_file}")
        return labels
    
    try:
        with open(cleaned_json_file, 'r', encoding='utf-8') as f:
            cleaned_data = json.load(f)
            
        for item in cleaned_data:
            filename = item['filename']
            ocr_result = item.get('ocr_result', '') or item.get('selected_text', '')
            labels[filename] = ocr_result
            
        print(f"从Step3加载了 {len(labels)} 个清洗后的标签")
        
    except Exception as e:
        print(f"加载Step3结果失败: {e}")
    
    return labels

def process_dataset_to_parquet(
    processor: DatasetProcessor,
    datasets: List[Dict[str, str]],
    use_step3_data: bool = False
) -> None:
    """
    通用的数据集处理函数
    """
    
    for dataset_config in datasets:
        images_dir = dataset_config['images_dir']
        labels_file = dataset_config['labels_file']
        data_type = dataset_config['data_type']
        
        print(f"处理{data_type}数据集: {images_dir}")
        print(f"标签文件: {labels_file}")
        
        if not os.path.exists(images_dir):
            print(f"图片目录不存在: {images_dir}")
            continue
        
        # 加载标签数据
        labels_dict = {}
        
        if use_step3_data and labels_file.endswith('.json'):
            # 使用Step3清洗后的JSON数据
            labels_dict = load_step3_cleaned_data(labels_file)
        else:
            # 使用传统的txt标签文件
            if not os.path.exists(labels_file):
                print(f"标签文件不存在: {labels_file}")
                continue
                
            print(f"正在读取标签文件: {labels_file}")
            with open(labels_file, 'r', encoding='utf-8') as f:
                line_count = 0
                for line in f:
                    line_count += 1
                    parsed = processor.parse_label_line(line)
                    if parsed:
                        image_name, text = parsed
                        labels_dict[image_name] = text
                    elif line.strip():  # 只对非空行显示警告
                        print(f"第{line_count}行解析失败: {line[:50]}...")
        
        print(f"成功加载了 {len(labels_dict)} 个标签")
        
        # 处理图片和标签
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.JPG', '.JPEG', '.PNG'}
        processed_count = 0
        missing_labels = 0
        missing_images = 0
        
        # 获取所有图片文件
        image_files = [f for f in os.listdir(images_dir) 
                      if any(f.endswith(ext) for ext in image_extensions)]
        
        print(f"找到 {len(image_files)} 个图片文件")
        
        for image_file in image_files:
            if image_file not in labels_dict:
                missing_labels += 1
                if missing_labels <= 5:  # 只显示前5个缺失的标签
                    print(f"图片缺少标签: {image_file}")
                continue
            
            img_path = os.path.join(images_dir, image_file)
            if not os.path.exists(img_path):
                missing_images += 1
                print(f"图片文件不存在: {img_path}")
                continue
            
            text = labels_dict[image_file]
            
            # 处理文本
            processed_text = processor.process_text(text)
            
            # 创建对话数据
            item = {
                "id": str(processor.current_id),
                "image": img_path,
                "data_type": data_type,
                "conversations": [
                    {
                        "from": "human",
                        "value": random.choice(processor.get_question_templates())
                    },
                    {
                        "from": "smolVLM2",
                        "value": processed_text
                    }
                ]
            }
            processor.data.append(item)
            processor.current_id += 1
            processed_count += 1
        
        print(f"{data_type}数据集处理完成:")
        print(f"  成功处理: {processed_count} 条记录")
        print(f"  缺少标签: {missing_labels} 个图片")
        print(f"  缺少图片: {missing_images} 个文件")
    
    # 生成Parquet
    generate_parquet(processor.data, processor.output_parquet, processor.get_task_type())
def generate_parquet(data: List[Dict], output_path: str, task_type: str):
    """生成Parquet文件"""
    
    if not data:
        print("没有数据可处理!")
        return
    
    print(f"开始生成Parquet文件，共 {len(data)} 条记录")
    
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    # 初始化DuckDB
    conn = duckdb.connect()
    
    conn.execute("""
    CREATE TABLE IF NOT EXISTS image_qa (
        id VARCHAR,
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
    conversation_id = 1
    successful_rows = 0
    
    for item in data:
        # 加载图片二进制数据
        img_path = item['image']
        image_binaries = []
        image_paths = []
        
        if os.path.exists(img_path):
            try:
                with open(img_path, 'rb') as f:
                    img_data = f.read()
                    if img_data:
                        image_binaries.append(img_data)
                        image_paths.append(img_path)
            except Exception as e:
                print(f"图片加载失败 {img_path}: {e}")
                continue
        else:
            print(f"图片不存在: {img_path}")
            continue
        
        # 插入数据
        try:
            conn.execute("""
            INSERT INTO image_qa VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item['id'],
                conversation_id,
                image_binaries,
                image_paths,
                item['conversations'][0]['value'],  # question
                item['conversations'][1]['value'],  # answer
                [task_type],
                item['data_type']
            ))
            successful_rows += 1
            conversation_id += 1
            
            # 每处理1000条记录显示进度
            if successful_rows % 1000 == 0:
                print(f"已处理 {successful_rows} 条记录...")
                
        except Exception as e:
            print(f"数据插入失败 {item['id']}: {e}")
    
    # 导出到Parquet文件
    try:
        conn.execute(f"COPY (SELECT * FROM image_qa) TO '{output_path}' (FORMAT PARQUET)")
        print(f"✅ Parquet文件生成完成: {output_path}")
        print(f"成功处理 {successful_rows} 条记录")
    except Exception as e:
        print(f"导出Parquet文件失败: {e}")
        return
    
    conn.close()
    
    # 生成统计报告
    generate_statistics_report(data, output_path)
def generate_statistics_report(data: List[Dict], output_path: str):
    """生成数据统计报告"""
    
    stats = {
        "total_samples": len(data),
        "train_samples": len([d for d in data if d.get('data_type') == 'train']),
        "test_samples": len([d for d in data if d.get('data_type') == 'test']),
        "avg_text_length": 0,
        "min_text_length": 0,
        "max_text_length": 0,
        "question_templates": {},
        "file_info": {
            "output_path": output_path,
            "file_size_mb": 0
        }
    }
    
    # 计算文本长度统计
    text_lengths = []
    question_counts = {}
    
    for item in data:
        if 'conversations' in item and len(item['conversations']) >= 2:
            answer = item['conversations'][1]['value']
            question = item['conversations'][0]['value']
            
            text_lengths.append(len(answer))
            question_counts[question] = question_counts.get(question, 0) + 1
    
    if text_lengths:
        stats["avg_text_length"] = sum(text_lengths) / len(text_lengths)
        stats["min_text_length"] = min(text_lengths)
        stats["max_text_length"] = max(text_lengths)
    
    stats["question_templates"] = question_counts
    
    # 获取文件大小
    if os.path.exists(output_path):
        stats["file_info"]["file_size_mb"] = os.path.getsize(output_path) / (1024 * 1024)
    
    # 保存统计报告
    report_path = output_path.replace('.parquet', '_statistics.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    print(f"📊 统计报告已保存: {report_path}")
    print(f"   总样本数: {stats['total_samples']}")
    print(f"   训练集: {stats['train_samples']}, 测试集: {stats['test_samples']}")
    if stats['total_samples'] > 0:
        train_ratio = stats['train_samples'] / stats['total_samples'] * 100
        test_ratio = stats['test_samples'] / stats['total_samples'] * 100
        print(f"   训练/测试比例: {train_ratio:.1f}% : {test_ratio:.1f}%")
    print(f"   平均文本长度: {stats.get('avg_text_length', 0):.1f} 字符")
    print(f"   文件大小: {stats['file_info']['file_size_mb']:.2f} MB")
def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='将清洗后的数据集转换为Parquet格式')
    
    parser.add_argument('--task-type', type=str, choices=['english', 'math'], required=True,
                       help='任务类型: english(英文手写体) 或 math(数学公式)')
    
    parser.add_argument('--train-images-dir', type=str, required=True,
                       help='训练集图片目录路径')
    parser.add_argument('--train-labels-file', type=str, required=True,
                       help='训练集标签文件路径(.txt或.json)')
    
    parser.add_argument('--test-images-dir', type=str, required=True,
                       help='测试集图片目录路径')
    parser.add_argument('--test-labels-file', type=str, required=True,
                       help='测试集标签文件路径(.txt或.json)')
    
    parser.add_argument('--output', type=str, required=True,
                       help='输出Parquet文件路径')
    
    parser.add_argument('--use-step3', action='store_true',
                       help='使用Step3清洗后的JSON数据(默认使用原始标签文件)')
    
    parser.add_argument('--random-seed', type=int, default=42,
                       help='随机种子(默认42)')
    
    parser.add_argument('--model-name', type=str, default='smolVLM2',
                       help='模型名称(默认smolVLM2)')
    
    args = parser.parse_args()
    
    # 设置随机种子
    random.seed(args.random_seed)
    
    # 验证输入路径
    if not os.path.exists(args.train_images_dir):
        print(f"错误: 训练集图片目录不存在: {args.train_images_dir}")
        return
    
    if not os.path.exists(args.test_images_dir):
        print(f"错误: 测试集图片目录不存在: {args.test_images_dir}")
        return
    
    if not os.path.exists(args.train_labels_file):
        print(f"错误: 训练集标签文件不存在: {args.train_labels_file}")
        return
    
    if not os.path.exists(args.test_labels_file):
        print(f"错误: 测试集标签文件不存在: {args.test_labels_file}")
        return
    
    # 选择处理器
    if args.task_type == 'english':
        processor = EnglishHandwritingProcessor(args.output)
    elif args.task_type == 'math':
        processor = MathFormulaProcessor(args.output)
    else:
        raise ValueError(f"不支持的任务类型: {args.task_type}")
    
    # 数据集配置
    datasets = [
        {
            'images_dir': args.train_images_dir,
            'labels_file': args.train_labels_file,
            'data_type': 'train'
        },
        {
            'images_dir': args.test_images_dir,
            'labels_file': args.test_labels_file,
            'data_type': 'test'
        }
    ]
    
    print(f"开始处理{args.task_type}数据集...")
    print(f"使用Step3数据: {args.use_step3}")
    print(f"随机种子: {args.random_seed}")
    print(f"模型名称: {args.model_name}")
    print(f"输出文件: {args.output}")
    print("-" * 50)
    
    # 处理数据集
    try:
        process_dataset_to_parquet(
            processor=processor,
            datasets=datasets,
            use_step3_data=args.use_step3
        )
        print("\n✅ 数据处理完成!")
    except Exception as e:
        print(f"\n❌ 数据处理失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()