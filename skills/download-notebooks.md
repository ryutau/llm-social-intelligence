---
name: download-notebooks
description: BirdCLEF 2026の高評価Notebookをダウンロードする。Usage: /download-notebooks [top_n]
---

# Download Top Notebooks

BirdCLEF 2026コンペの投票数上位Notebookをダウンロードする。

## Steps

1. **Notebook一覧取得**
   ```bash
   kaggle kernels list --competition birdclef-2026 --sort-by voteCount --page-size <top_n>
   ```

2. **各Notebookのダウンロード**
   ```bash
   kaggle kernels pull <kernel_ref> -p notebooks/
   ```

3. **差分更新**
   - 既にダウンロード済みのものはスキップ
   - 新規・更新があったもののみダウンロード

4. **インデックス更新**
   - `notebooks/README.md` に一覧を生成
   - kernel_ref, タイトル, 投票数, 最終更新日を記録
