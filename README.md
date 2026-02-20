# dataset-prep-tools

A small collection of dataset preparation utilities: label parsing, train/test re-splitting, JSON/JSONL conversion, and Parquet generation.

## Structure
- `format_convert/`
- `labels/`
- `split/`
- `parquet/`
- `ocr/`
- `examples/`

## Install
```bash
pip install -r requirements.txt
```

## Quick Start

### 1) Convert LabelMe JSON to JSONL
```bash
python format_convert/json_to_jsonl.py --input data/labelme_json/ --output data/labels.jsonl
```

### 2) Parse labels
```bash
python labels/parse_jsonl_labels.py --input-jsonl data/labels.jsonl --output-dir data/labels_out
python labels/parse_txt_labels.py --input-txt data/labels.txt --output-dir data/labels_out
```

### 3) Re-split train/test
```bash
python split/re_split_train_test.py   --original-train-images data/original/train/images   --original-test-images data/original/test/images   --original-train-labels data/original/train/labels.json   --original-test-labels data/original/test/labels.json   --output-base data/split_out   --train-ratio 0.9
```

### 4) Generate Parquet
```bash
python parquet/json_to_parquet.py --json data/example.json --output data/output.parquet --image-dir data/images --data-type train

python parquet/generate_parquet_from_txt.py   --task-type math   --train-images-dir data/train_images   --train-labels-file data/train.txt   --test-images-dir data/test_images   --test-labels-file data/test.txt   --output data/output.parquet
```

### 5) OCR batch runner (optional)
```bash
python ocr/ocr_batch_runner.py   --labels-json data/labels_out/original_labels_1.json   --image-dir data/images   --model-url http://localhost:8000   --output-dir data/ocr_out
```

### 6) Three-way OCR cleaning
```bash
python ocr/three_way_clean.py   --base-dir data/ocr_raw   --output-dir data/ocr_clean   --analysis-dir data/ocr_analysis
```

## Notes
- All paths and endpoints are configurable via CLI or environment variables.
- See `examples/` for example shell commands.
