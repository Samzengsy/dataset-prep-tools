import os
import shutil
import random
import json
import argparse
from pathlib import Path

def reorganize_dataset(args):
    # 原始路径
    original_test_images = args.original_test_images
    original_train_images = args.original_train_images
    original_test_labels = args.original_test_labels
    original_train_labels = args.original_train_labels

    # 新的路径
    new_base_path = args.output_base
    new_train_images = os.path.join(new_base_path, "new_train_images")
    new_test_images = os.path.join(new_base_path, "new_test_images")
    new_train_labels = os.path.join(new_base_path, "train.txt")
    new_test_labels = os.path.join(new_base_path, "test.txt")
    
    # 创建新目录
    os.makedirs(new_train_images, exist_ok=True)
    os.makedirs(new_test_images, exist_ok=True)
    
    # 收集所有数据
    all_data = []
    
    # 读取原始test数据 (JSON格式)
    if os.path.exists(original_test_labels):
        try:
            with open(original_test_labels, 'r', encoding='utf-8') as f:
                test_labels_dict = json.load(f)
                
            for img_name, label in test_labels_dict.items():
                img_path = os.path.join(original_test_images, img_name)
                
                # 检查图片是否存在
                if os.path.exists(img_path):
                    all_data.append((img_path, label))
                else:
                    print(f"警告: 图片 {img_path} 不存在")
                    
        except json.JSONDecodeError as e:
            print(f"读取测试标签JSON文件失败: {e}")
        except Exception as e:
            print(f"处理测试数据时出错: {e}")
    
    # 读取原始train数据 (JSON格式)
    if os.path.exists(original_train_labels):
        try:
            with open(original_train_labels, 'r', encoding='utf-8') as f:
                train_labels_dict = json.load(f)
                
            for img_name, label in train_labels_dict.items():
                img_path = os.path.join(original_train_images, img_name)
                
                # 检查图片是否存在
                if os.path.exists(img_path):
                    all_data.append((img_path, label))
                else:
                    print(f"警告: 图片 {img_path} 不存在")
                    
        except json.JSONDecodeError as e:
            print(f"读取训练标签JSON文件失败: {e}")
        except Exception as e:
            print(f"处理训练数据时出错: {e}")
    
    print(f"总共找到 {len(all_data)} 个有效的图片-标签对")
    
    # 随机打乱数据
    random.shuffle(all_data)
    
    # 计算分割点
    total_samples = len(all_data)
    train_size = int(total_samples * args.train_ratio)
    
    train_data = all_data[:train_size]
    test_data = all_data[train_size:]
    
    print(f"训练集大小: {len(train_data)}")
    print(f"测试集大小: {len(test_data)}")
    # 处理训练集
    train_labels_content = []
    for idx, (img_path, label) in enumerate(train_data, 1):
        # 获取图片扩展名
        _, ext = os.path.splitext(img_path)
        
        # 新的图片名称
        new_img_name = f"train_{idx}{ext}"
        new_img_path = os.path.join(new_train_images, new_img_name)
        
        # 复制图片
        try:
            shutil.copy2(img_path, new_img_path)
            train_labels_content.append(f"{new_img_name}\t{label}")
        except Exception as e:
            print(f"复制训练图片失败 {img_path}: {e}")
    
    # 处理测试集
    test_labels_content = []
    for idx, (img_path, label) in enumerate(test_data, 1):
        # 获取图片扩展名
        _, ext = os.path.splitext(img_path)
        
        # 新的图片名称
        new_img_name = f"test_{idx}{ext}"
        new_img_path = os.path.join(new_test_images, new_img_name)
        
        # 复制图片
        try:
            shutil.copy2(img_path, new_img_path)
            test_labels_content.append(f"{new_img_name}\t{label}")
        except Exception as e:
            print(f"复制测试图片失败 {img_path}: {e}")
    
    # 写入新的标签文件
    with open(new_train_labels, 'w', encoding='utf-8') as f:
        f.write('\n'.join(train_labels_content))
    
    with open(new_test_labels, 'w', encoding='utf-8') as f:
        f.write('\n'.join(test_labels_content))
    
    print(f"数据重组完成!")
    print(f"新训练集图片目录: {new_train_images}")
    print(f"新测试集图片目录: {new_test_images}")
    print(f"新训练集标签文件: {new_train_labels}")
    print(f"新测试集标签文件: {new_test_labels}")
    
    # 统计信息
    train_img_count = len([f for f in os.listdir(new_train_images) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.gif'))])
    test_img_count = len([f for f in os.listdir(new_test_images) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.gif'))])
    
    print(f"\n最终统计:")
    print(f"训练集图片数量: {train_img_count}")
    print(f"测试集图片数量: {test_img_count}")
    print(f"训练集/测试集比例: {train_img_count/(train_img_count+test_img_count):.1%} : {test_img_count/(train_img_count+test_img_count):.1%}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Re-split dataset and export train/test images + labels.")
    parser.add_argument("--original-test-images", required=True, help="Original test images directory")
    parser.add_argument("--original-train-images", required=True, help="Original train images directory")
    parser.add_argument("--original-test-labels", required=True, help="Original test labels JSON")
    parser.add_argument("--original-train-labels", required=True, help="Original train labels JSON")
    parser.add_argument("--output-base", required=True, help="Output base directory for new splits")
    parser.add_argument("--train-ratio", type=float, default=0.9, help="Train ratio (default: 0.9)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    args = parser.parse_args()

    random.seed(args.seed)
    reorganize_dataset(args)
