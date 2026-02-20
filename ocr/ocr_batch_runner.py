import os
import json
import requests
import base64
import time
import argparse
from typing import List, Tuple, Dict

class OCRProcessor:
    def __init__(self, model_url: str):
        self.model_url = model_url
        self.session = requests.Session()
        
    def encode_image_to_base64(self, image_path: str) -> str:
        try:
            with open(image_path, 'rb') as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            print(f"编码图片失败 {image_path}: {e}")
            return None
    
    def ocr_single_image(self, image_path: str, filename: str, data_type: str) -> Dict:
        try:
            base64_image = self.encode_image_to_base64(image_path)
            if not base64_image:
                return None
                
            payload = {
                "model": "qwen2-5-vl-72b",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                #"text": "Please extract all the handwritten English text content from this image. Only return the text content without any additional explanation." ,
                                "text": "Please extract all mathematical formulas and equations from this image. Return the results in LaTeX format. Only return the LaTeX code without any additional explanation." 
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 1000,
                "temperature": 0.1
            }
            
            response = self.session.post(
                f"{self.model_url}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                ocr_text = result['choices'][0]['message']['content'].strip()
                return {
                    "filename": filename,
                    "data_type": data_type,
                    "ocr_result": ocr_text,
                    "image_path": image_path
                }
            else:
                print(f"API调用失败 {filename}: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"处理图片失败 {filename}: {e}")
            return None

def collect_image_files(base_path: str, original_labels: Dict[str, str]) -> List[Tuple[str, str, str]]:
    """收集需要处理的图片文件信息"""
    image_info_list = []
    
    for data_type in ['test', 'train']:
        data_dir = os.path.join(base_path, data_type)
        if not os.path.exists(data_dir):
            print(f"目录不存在: {data_dir}")
            continue
            
        for filename in os.listdir(data_dir):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                if filename in original_labels:
                    image_path = os.path.join(data_dir, filename)
                    image_info_list.append((image_path, filename, data_type))
    
    return image_info_list
def load_existing_results(output_dir: str) -> Tuple[List[Dict], set]:
    """加载已有的OCR结果"""
    import glob
    
    all_existing_results = []
    processed_files = set()
    
    # 查找所有临时结果文件
    temp_files = glob.glob(os.path.join(output_dir, "temp_results_*.json"))
    temp_files.sort(key=lambda x: int(x.split('_')[-1].split('.')[0]))  # 按数字排序
    
    print(f"找到 {len(temp_files)} 个临时结果文件")
    
    for temp_file in temp_files:
        try:
            with open(temp_file, 'r', encoding='utf-8') as f:
                temp_results = json.load(f)
                all_existing_results.extend(temp_results)
                processed_files.update(result['filename'] for result in temp_results)
            print(f"加载: {os.path.basename(temp_file)} - {len(temp_results)} 条记录")
        except Exception as e:
            print(f"加载临时文件失败 {temp_file}: {e}")
    
    print(f"总共加载了 {len(all_existing_results)} 条已处理的记录")
    print(f"已处理的文件数: {len(processed_files)}")
    
    if all_existing_results:
        last_processed = all_existing_results[-1]['filename']
        print(f"最后处理的文件: {last_processed}")
    
    return all_existing_results, processed_files

def resume_ocr_processing(
    labels_json_path: str,
    base_image_path: str,
    model_url: str,
    output_dir: str,
    sleep_seconds: float,
    save_every: int,
):
    """从断点继续OCR处理"""

    # 加载Step 1的结果
    with open(labels_json_path, 'r', encoding='utf-8') as f:
        original_labels = json.load(f)
    
    # 加载已有结果
    existing_results, processed_files = load_existing_results(output_dir)
    
    # 收集所有图片文件
    all_image_info = collect_image_files(base_image_path, original_labels)
    print(f"总共需要处理 {len(all_image_info)} 张图片")
    
    # 过滤出未处理的图片
    remaining_images = [
        (image_path, filename, data_type) 
        for image_path, filename, data_type in all_image_info 
        if filename not in processed_files
    ]
    
    print(f"还需要处理 {len(remaining_images)} 张图片")
    print(f"已完成进度: {len(processed_files)}/{len(all_image_info)} ({len(processed_files)/len(all_image_info)*100:.1f}%)")
    
    if not remaining_images:
        print("所有图片都已处理完成！")
        # 直接生成最终文件
        final_file = os.path.join(output_dir, "all_ocr_results_qw2.json")
        with open(final_file, 'w', encoding='utf-8') as f:
            json.dump(existing_results, f, ensure_ascii=False, indent=2)
        print(f"最终结果已保存: {final_file}")
        return existing_results
    
    # 继续处理剩余图片
    ocr_processor = OCRProcessor(model_url)
    all_results = existing_results.copy()  # 从已有结果开始
    
    start_count = len(existing_results)
    
    for i, (image_path, filename, data_type) in enumerate(remaining_images):
        current_total = start_count + i + 1
        print(f"处理进度: {current_total}/{len(all_image_info)} ({current_total/len(all_image_info)*100:.1f}%) - {filename}")
        
        result = ocr_processor.ocr_single_image(image_path, filename, data_type)
        if result:
            all_results.append(result)
            print(f"✅ 完成: {filename}")
        else:
            print(f"❌ 失败: {filename}")
        
        # 控制请求频率
        time.sleep(sleep_seconds)

        # 每处理一定数量保存一次中间结果
        if save_every > 0 and (i + 1) % save_every == 0:
            temp_count = start_count + i + 1
            temp_file = os.path.join(output_dir, f"temp_results_{temp_count}.json")
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(all_results, f, ensure_ascii=False, indent=2)
            print(f"中间结果已保存: {temp_file}")
    
    # 保存最终结果
    final_file = os.path.join(output_dir, "all_ocr_results.json")
    with open(final_file, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    
    print(f"\n🎉 Step 2 完成！")
    print(f"总共处理了 {len(all_results)} 张图片")
    print(f"本次新处理了 {len(remaining_images)} 张图片")
    print(f"结果保存在: {final_file}")
    
    return all_results


def main():
    parser = argparse.ArgumentParser(description="Resume OCR processing with checkpoint support.")
    parser.add_argument("--labels-json", required=True, help="Step1 output JSON file")
    parser.add_argument("--image-dir", required=True, help="Base image directory containing train/test folders")
    parser.add_argument("--model-url", default=os.environ.get("OCR_MODEL_URL", "http://localhost:8000"), help="OCR model base URL")
    parser.add_argument("--output-dir", required=True, help="Output directory for results")
    parser.add_argument("--sleep", type=float, default=1.0, help="Sleep seconds between requests")
    parser.add_argument("--save-every", type=int, default=100, help="Save temp results every N images (0 to disable)")
    args = parser.parse_args()

    resume_ocr_processing(
        labels_json_path=args.labels_json,
        base_image_path=args.image_dir,
        model_url=args.model_url,
        output_dir=args.output_dir,
        sleep_seconds=args.sleep,
        save_every=args.save_every,
    )


if __name__ == "__main__":
    main()

# 执行断点续传
if __name__ == "__main__":
    resume_ocr_processing()
