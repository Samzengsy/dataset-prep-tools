python generate_parquet-txt.py \
    --task-type math \
    --train-images-dir "data/train_images" \
    --train-labels-file "data/train.txt" \
    --test-images-dir "data/test_images" \
    --test-labels-file "data/test.txt" \
    --output "data/output.parquet" \
    --use-step3 \
    --model-name "smolVLM2"
