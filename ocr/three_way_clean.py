import os
import json
import difflib
import argparse
from typing import Dict, List, Tuple

def clean_text_for_comparison(text: str) -> str:
    """清理文本用于比对：去除$符号和所有空格"""
    if not text:
        return ""
    # 去除$符号
    text = text.replace('$', '')
    # 去除所有空格
    text = ''.join(text.split())
    return text.lower()  # 转为小写进行比较

def load_all_results(base_dir: str):
    """加载所有结果文件"""
    
    files = {
        "original_labels": os.path.join(base_dir, "original_labels.json"),
        "qw_results": os.path.join(base_dir, "all_ocr_results_qw.json"),
        "deps_results": os.path.join(base_dir, "all_ocr_results_deps.json")
    }
    
    data = {}
    
    # 加载原始标签
    with open(files["original_labels"], 'r', encoding='utf-8') as f:
        data["original_labels"] = json.load(f)
    print(f"加载原始标签: {len(data['original_labels'])} 条")
    
    # 加载QW服务结果
    with open(files["qw_results"], 'r', encoding='utf-8') as f:
        qw_list = json.load(f)
        data["qw_results"] = {item['filename']: item for item in qw_list}
    print(f"加载QW服务结果: {len(data['qw_results'])} 条")
    
    # 加载DEPS服务结果
    with open(files["deps_results"], 'r', encoding='utf-8') as f:
        deps_list = json.load(f)
        data["deps_results"] = {item['filename']: item for item in deps_list}
    print(f"加载DEPS服务结果: {len(data['deps_results'])} 条")
    
    return data

def compare_three_sources(filename: str, original_text: str, qw_result: Dict, deps_result: Dict) -> Dict:
    """比较三个来源的结果，按优先级选择最佳结果"""
    
    # 获取三个文本
    original_text = original_text or ""
    qw_text = qw_result.get('ocr_result', '') if qw_result else ""
    deps_text = deps_result.get('ocr_result', '') if deps_result else ""
    
    # 清理文本用于比较
    original_cleaned = clean_text_for_comparison(original_text)
    qw_cleaned = clean_text_for_comparison(qw_text)
    deps_cleaned = clean_text_for_comparison(deps_text)
    
    # 比较结果
    qw_vs_deps = qw_cleaned == deps_cleaned if qw_cleaned and deps_cleaned else False
    qw_vs_original = qw_cleaned == original_cleaned if qw_cleaned and original_cleaned else False
    deps_vs_original = deps_cleaned == original_cleaned if deps_cleaned and original_cleaned else False
    
    result = {
        "filename": filename,
        "original_text": original_text,
        "qw_text": qw_text,
        "deps_text": deps_text,
        "original_cleaned": original_cleaned,
        "qw_cleaned": qw_cleaned,
        "deps_cleaned": deps_cleaned,
        "qw_vs_deps": qw_vs_deps,
        "qw_vs_original": qw_vs_original,
        "deps_vs_original": deps_vs_original,
        "data_type": qw_result.get('data_type') if qw_result else (deps_result.get('data_type') if deps_result else 'unknown')
    }
    
    # 按优先级规则选择最佳结果
    if qw_vs_deps:
        # QW和DEPS一致，优先选择QW（优先级最高）
        result.update({
            "status": "matched",
            "selected_source": "qw",
            "selected_text": qw_text,
            "match_reason": "qw_deps_match_prefer_qw",
            "agreement_count": 2
        })
    elif qw_vs_original:
        # QW和原始标签一致，选择QW
        result.update({
            "status": "matched", 
            "selected_source": "qw",
            "selected_text": qw_text,
            "match_reason": "qw_original_match",
            "agreement_count": 2
        })
    elif deps_vs_original:
        # DEPS和原始标签一致，选择DEPS
        result.update({
            "status": "matched",
            "selected_source": "deps", 
            "selected_text": deps_text,
            "match_reason": "deps_original_match",
            "agreement_count": 2
        })
    else:
        # 三者完全不一致
        result.update({
            "status": "mismatched",
            "selected_source": None,
            "selected_text": None,
            "match_reason": "no_agreement",
            "agreement_count": 0,
            "similarity_qw_original": difflib.SequenceMatcher(None, qw_cleaned, original_cleaned).ratio() if qw_cleaned and original_cleaned else 0,
            "similarity_deps_original": difflib.SequenceMatcher(None, deps_cleaned, original_cleaned).ratio() if deps_cleaned and original_cleaned else 0,
            "similarity_qw_deps": difflib.SequenceMatcher(None, qw_cleaned, deps_cleaned).ratio() if qw_cleaned and deps_cleaned else 0
        })
    
    return result
def run_three_way_comparison(base_dir: str):
    """执行三方比较"""
    
    print("开始执行三方比较...")
    
    # 加载所有数据
    data = load_all_results(base_dir)
    
    # 找到所有需要比较的文件名（取交集）
    all_filenames = set(data["original_labels"].keys())
    qw_filenames = set(data["qw_results"].keys())
    deps_filenames = set(data["deps_results"].keys())
    
    # 统计文件覆盖情况
    print(f"\n文件覆盖统计:")
    print(f"原始标签: {len(all_filenames)} 个文件")
    print(f"QW服务: {len(qw_filenames)} 个文件")
    print(f"DEPS服务: {len(deps_filenames)} 个文件")
    print(f"三者交集: {len(all_filenames & qw_filenames & deps_filenames)} 个文件")
    
    # 对所有原始标签中的文件进行比较
    comparison_results = []
    
    for filename in all_filenames:
        original_text = data["original_labels"].get(filename, "")
        qw_result = data["qw_results"].get(filename)
        deps_result = data["deps_results"].get(filename)
        
        if not qw_result and not deps_result:
            print(f"警告: {filename} 在两个服务中都没有结果")
            continue
            
        result = compare_three_sources(filename, original_text, qw_result, deps_result)
        comparison_results.append(result)
    
    return comparison_results

def analyze_results(comparison_results: List[Dict]):
    """分析比较结果"""
    
    # 统计各种情况
    stats = {
        "total": len(comparison_results),
        "matched": 0,
        "mismatched": 0,
        "match_reasons": {},
        "selected_sources": {"qw": 0, "deps": 0, "none": 0},
        "data_types": {}
    }
    
    matched_results = []
    mismatched_results = []
    
    for result in comparison_results:
        if result["status"] == "matched":
            stats["matched"] += 1
            matched_results.append(result)
            
            # 统计匹配原因
            reason = result["match_reason"]
            stats["match_reasons"][reason] = stats["match_reasons"].get(reason, 0) + 1
            
            # 统计选择的来源
            source = result["selected_source"]
            stats["selected_sources"][source] += 1
            
        else:
            stats["mismatched"] += 1
            mismatched_results.append(result)
            stats["selected_sources"]["none"] += 1
        
        # 统计数据类型
        data_type = result["data_type"]
        if data_type not in stats["data_types"]:
            stats["data_types"][data_type] = {"matched": 0, "mismatched": 0}
        stats["data_types"][data_type][result["status"]] += 1
    
    # 计算准确率
    accuracy = (stats["matched"] / stats["total"] * 100) if stats["total"] > 0 else 0
    stats["accuracy_percentage"] = round(accuracy, 2)
    
    return matched_results, mismatched_results, stats
def save_comparison_results(matched_results: List[Dict], mismatched_results: List[Dict], stats: Dict, output_dir: str, analysis_dir: str):
    """保存比较结果"""
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(analysis_dir, exist_ok=True)
    
    # 保存匹配的结果（清洗后的数据）
    cleaned_data = []
    for result in matched_results:
        cleaned_item = {
            "filename": result["filename"],
            "data_type": result["data_type"],
            "ocr_result": result["selected_text"],  # 保持原始格式
            "selected_source": result["selected_source"],
            "match_reason": result["match_reason"],
            "status": "matched"
        }
        cleaned_data.append(cleaned_item)
    
    # 按数据类型分组保存
    train_data = [item for item in cleaned_data if item['data_type'] == 'train']
    test_data = [item for item in cleaned_data if item['data_type'] == 'test']
    
    # 保存清洗后的数据
    with open(os.path.join(output_dir, "three_way_cleaned_results.json"), 'w', encoding='utf-8') as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
    
    with open(os.path.join(output_dir, "train_cleaned.json"), 'w', encoding='utf-8') as f:
        json.dump(train_data, f, ensure_ascii=False, indent=2)
    
    with open(os.path.join(output_dir, "test_cleaned.json"), 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    # 保存不匹配的结果用于分析
    with open(os.path.join(analysis_dir, "three_way_mismatched_results.json"), 'w', encoding='utf-8') as f:
        json.dump(mismatched_results, f, ensure_ascii=False, indent=2)
    
    # 保存详细统计报告
    detailed_stats = {
        **stats,
        "file_breakdown": {
            "train_matched": len(train_data),
            "test_matched": len(test_data),
            "train_mismatched": len([r for r in mismatched_results if r['data_type'] == 'train']),
            "test_mismatched": len([r for r in mismatched_results if r['data_type'] == 'test'])
        },
        "source_preference_analysis": {
            "qw_preferred_cases": len([r for r in matched_results if r['selected_source'] == 'qw']),
            "deps_preferred_cases": len([r for r in matched_results if r['selected_source'] == 'deps']),
            "qw_vs_deps_agreements": len([r for r in matched_results if r['match_reason'] == 'qw_deps_match_prefer_qw']),
            "qw_vs_original_agreements": len([r for r in matched_results if r['match_reason'] == 'qw_original_match']),
            "deps_vs_original_agreements": len([r for r in matched_results if r['match_reason'] == 'deps_original_match'])
        }
    }
    
    with open(os.path.join(analysis_dir, "three_way_comparison_report.json"), 'w', encoding='utf-8') as f:
        json.dump(detailed_stats, f, ensure_ascii=False, indent=2)
    
    # 创建标准格式的标签文件
    with open(os.path.join(output_dir, "train_labels.txt"), 'w', encoding='utf-8') as f:
        for item in train_data:
            f.write(f"{item['filename']} {item['ocr_result']}\n")
    
    with open(os.path.join(output_dir, "test_labels.txt"), 'w', encoding='utf-8') as f:
        for item in test_data:
            f.write(f"{item['filename']} {item['ocr_result']}\n")
    
    return detailed_stats
def print_detailed_analysis(stats: Dict, matched_results: List[Dict], mismatched_results: List[Dict]):
    """打印详细分析结果"""
    
    print("\n" + "="*60)
    print("三方比较详细分析报告")
    print("="*60)
    
    print(f"\n📊 总体统计:")
    print(f"  总样本数: {stats['total']}")
    print(f"  匹配样本数: {stats['matched']}")
    print(f"  不匹配样本数: {stats['mismatched']}")
    print(f"  整体准确率: {stats['accuracy_percentage']}%")
    
    print(f"\n🎯 匹配原因分布:")
    for reason, count in stats['match_reasons'].items():
        percentage = (count / stats['matched'] * 100) if stats['matched'] > 0 else 0
        reason_desc = {
            "qw_deps_match_prefer_qw": "QW与DEPS一致(选择QW)",
            "qw_original_match": "QW与原始标签一致", 
            "deps_original_match": "DEPS与原始标签一致"
        }
        print(f"  {reason_desc.get(reason, reason)}: {count} ({percentage:.1f}%)")
    
    print(f"\n🏆 服务选择统计:")
    print(f"  QW服务被选择: {stats['selected_sources']['qw']} 次")
    print(f"  DEPS服务被选择: {stats['selected_sources']['deps']} 次")
    print(f"  无法选择: {stats['selected_sources']['none']} 次")
    
    if stats['matched'] > 0:
        qw_preference = stats['selected_sources']['qw'] / stats['matched'] * 100
        deps_preference = stats['selected_sources']['deps'] / stats['matched'] * 100
        print(f"  QW服务优选率: {qw_preference:.1f}%")
        print(f"  DEPS服务优选率: {deps_preference:.1f}%")
    
    print(f"\n📁 数据类型分布:")
    for data_type, type_stats in stats['data_types'].items():
        total_type = type_stats['matched'] + type_stats['mismatched']
        if total_type > 0:
            type_accuracy = type_stats['matched'] / total_type * 100
            print(f"  {data_type.upper()}:")
            print(f"    匹配: {type_stats['matched']}")
            print(f"    不匹配: {type_stats['mismatched']}")
            print(f"    准确率: {type_accuracy:.1f}%")
    
    # 显示一些不匹配的示例
    if mismatched_results:
        print(f"\n❌ 不匹配示例 (前3个):")
        for i, result in enumerate(mismatched_results[:3]):
            print(f"\n  示例 {i+1}: {result['filename']}")
            print(f"    原始标签: '{result['original_text'][:50]}...'")
            print(f"    QW结果: '{result['qw_text'][:50]}...'")
            print(f"    DEPS结果: '{result['deps_text'][:50]}...'")
            if 'similarity_qw_original' in result:
                print(f"    QW-原始相似度: {result['similarity_qw_original']:.3f}")
                print(f"    DEPS-原始相似度: {result['similarity_deps_original']:.3f}")
                print(f"    QW-DEPS相似度: {result['similarity_qw_deps']:.3f}")
    
    # 显示一些匹配的示例
    if matched_results:
        print(f"\n✅ 匹配示例 (各类型1个):")
        examples_shown = set()
        for result in matched_results:
            reason = result['match_reason']
            if reason not in examples_shown and len(examples_shown) < 3:
                examples_shown.add(reason)
                reason_desc = {
                    "qw_deps_match_prefer_qw": "QW与DEPS一致",
                    "qw_original_match": "QW与原始一致", 
                    "deps_original_match": "DEPS与原始一致"
                }
                print(f"\n  {reason_desc.get(reason, reason)} - {result['filename']}")
                print(f"    选择结果: '{result['selected_text'][:50]}...'")
                print(f"    来源: {result['selected_source'].upper()}服务")
                def create_service_comparison_report(matched_results: List[Dict], mismatched_results: List[Dict]):
    """创建服务对比报告"""
    print(f"\n🔍 服务性能对比分析:")
    
    # 统计每个服务与原始标签的一致性
    qw_vs_original_matches = 0
    deps_vs_original_matches = 0
    both_vs_original_matches = 0
    
    for result in matched_results + mismatched_results:
        qw_match = result.get('qw_vs_original', False)
        deps_match = result.get('deps_vs_original', False)
        
        if qw_match:
            qw_vs_original_matches += 1
        if deps_match:
            deps_vs_original_matches += 1
        if qw_match and deps_match:
            both_vs_original_matches += 1
    
    total_samples = len(matched_results) + len(mismatched_results)
    
    print(f"  QW服务与原始标签一致: {qw_vs_original_matches}/{total_samples} ({qw_vs_original_matches/total_samples*100:.1f}%)")
    print(f"  DEPS服务与原始标签一致: {deps_vs_original_matches}/{total_samples} ({deps_vs_original_matches/total_samples*100:.1f}%)")
    print(f"  两服务都与原始标签一致: {both_vs_original_matches}/{total_samples} ({both_vs_original_matches/total_samples*100:.1f}%)")
    
    # 服务间一致性
    qw_deps_matches = len([r for r in matched_results + mismatched_results if r.get('qw_vs_deps', False)])
    print(f"  两服务结果一致: {qw_deps_matches}/{total_samples} ({qw_deps_matches/total_samples*100:.1f}%)")

# 主执行函数
def main():
    """主函数"""
    
    parser = argparse.ArgumentParser(description="Three-way OCR comparison and cleaning.")
    parser.add_argument("--base-dir", required=True, help="Base directory containing original/ocr results")
    parser.add_argument("--output-dir", required=True, help="Directory to save cleaned results")
    parser.add_argument("--analysis-dir", required=True, help="Directory to save analysis reports")
    args = parser.parse_args()

    print("开始执行三方比较数据清洗...")
    
    try:
        # 执行三方比较
        comparison_results = run_three_way_comparison(args.base_dir)
        
        # 分析结果
        matched_results, mismatched_results, stats = analyze_results(comparison_results)
        
        # 保存结果
        detailed_stats = save_comparison_results(matched_results, mismatched_results, stats, args.output_dir, args.analysis_dir)
        
        # 打印详细分析
        print_detailed_analysis(stats, matched_results, mismatched_results)
        
        # 服务对比报告
        create_service_comparison_report(matched_results, mismatched_results)
        
        print(f"\n🎉 三方比较完成！")
        print(f"📁 清洗后的数据保存在: {args.output_dir}")
        print(f"📊 分析报告保存在: {args.analysis_dir}")
        
        return matched_results, mismatched_results, detailed_stats
        
    except Exception as e:
        print(f"❌ 执行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
