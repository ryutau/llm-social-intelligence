---
name: review
description: Kaggle提出用コードをレビューし、問題点や改善提案を提示する。Usage: /review [file_or_directory]
---

# Code Review for Kaggle

コードレビューを実行し、Kaggle環境での問題点や改善提案を提示する。

## Review Perspectives

### 1. Kaggle環境制約チェック
- GPU メモリ制限 (T4 16GB / P100 16GB)
- 推論時間制限 (通常9時間)
- インターネット接続不可 (推論時)
- 利用可能なライブラリバージョン

### 2. 音声処理の品質
- サンプリングレートの一貫性
- メルスペクトログラム変換パラメータの妥当性
- データ拡張の適切さ

### 3. 推論効率
- バッチサイズの最適化
- 不要な計算の排除
- メモリリークの有無
- Mixed precision (FP16) の活用

### 4. 堅牢性
- エッジケース処理 (無音ファイル、短い音声)
- 例外処理
- 再現性 (シード固定)

### 5. 提出形式
- `sample_submission.csv` との整合性
- カラム名・型の一致
- 欠損値の有無

## Output Format

各観点について: OK / WARNING / ERROR のステータスと、具体的な改善提案を出力する。
