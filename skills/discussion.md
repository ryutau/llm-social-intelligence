---
name: discussion
description: BirdCLEF 2026のKaggleディスカッションを取得・整形して保存する。Usage: /discussion [num_pages]
---

# Download Kaggle Discussions

BirdCLEF 2026コンペのディスカッションを取得し、整形してテキストファイルとして保存する。

## Steps

1. **ディスカッション一覧取得**
   ```bash
   kaggle competitions list-discussions -c birdclef-2026 --page-size 20
   ```

2. **各ディスカッションの内容取得**
   - タイトル、投稿者、投票数、日付を記録
   - HTMLをMarkdownに変換

3. **保存**
   - `docs/discussions/` に保存
   - ファイル名: `{votes}_{title_slug}.md`
   - 差分更新: 既存ファイルはスキップ

4. **サマリー生成**
   - `docs/discussions/README.md` に一覧表を更新
   - 投票数降順でソート
