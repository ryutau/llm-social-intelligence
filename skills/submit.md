---
name: submit
description: Kaggleにsubmitし、採点完了を監視してLBスコアをログに記録する。Usage: /submit <experiment_name> <submission_file>
---

# Submit & Monitor

Kaggle提出の採点完了を監視し、実行時間とLBスコアをログに記録する。

## Arguments

- `experiment_name`: 実験名 (例: `exp001_baseline`)
- `submission_file`: 提出ファイルパス (デフォルト: `submission.csv`)

## Steps

1. **提出ファイルの検証**
   - `sample_submission.csv` とカラム・行数を比較
   - NaN や不正な値がないか確認

2. **Kaggle に提出**
   ```bash
   kaggle competitions submit -c birdclef-2026 -f <submission_file> -m "<experiment_name>"
   ```

3. **監視スクリプトを起動**
   ```bash
   source .venv/bin/activate 2>/dev/null
   nohup python scripts/monitor_submission.py <experiment_name> >> logs/submission_<experiment_name>.log 2>&1 &
   ```

4. **ユーザーへ報告**
   - 提出完了と監視開始を報告
   - `tail -f logs/submission_<experiment_name>.log` で確認可能と伝える

5. **スコア記録**
   - 採点完了後、`logs/scores.csv` に追記: `timestamp, experiment_name, public_score, runtime`
