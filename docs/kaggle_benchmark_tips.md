# Social Cognition トラック応募のための Discussion まとめ

Discussionを一通り読みました。以下、Social Intelligence（Social Cognition）部門に応募するにあたって注意すべきことと、Writeupに書くべき内容を整理します。

---

## 1. 提出要件（締切間近の重要事項）

**締切：2026年4月17日 8:59 AM (JST)**（残り約2日）

提出に必須なもの：
- **Kaggle Writeup**（1,500語以下。超過するとペナルティの可能性あり）
- **Kaggle Benchmark**（自分で作成したタスクを含む）をWriteupにプロジェクトリンクとして添付
- タスクとベンチマークは **Private** のままで提出。締切後に自動的に公開される
- ベンチマークURLは `https://www.kaggle.com/benchmarks/<username>/<benchmark-name>` の形式
- タスクノートブックで "Build task" ボタンを必ずクリックすること（Run Allだけでは不十分）

---

## 2. 評価基準（最新ルーブリック）

評価基準が途中で変更されました。**コミュニティUpvoteは廃止**されており、現在の配分は：

| 基準 | 配分 |
|---|---|
| **Dataset quality & task construction** | **50%** |
| **Writeup quality** | **20%** |
| **Novelty, insights, and discriminatory power** | **30%** |

特に重要なポイント：

- **データの質（50%）**：曖昧さのない正解が存在すること、統計的に有意なサンプルサイズであること、コードがクリーンで読みやすいこと、プロンプト設計と出力検証がロバストであること
- **Discriminatory power（30%）**：全モデルが0%も100%も取るベンチマークは無価値。モデル間の**パフォーマンスのグラデーション**が必要。「このベンチマークで何が新しく分かるか？」が問われる
- **最低5つの異なるモデル**で実行すること（異なるプロバイダー・サイズ推奨）

---

## 3. Social Cognition トラック特有の注意点

Discussionから得られた Social Cognition に特化した知見：

### 他の参加者が既にやっていること
- **Theory of Mind Battery**（Minal kharat123）: False belief tracking、indirect speech acts、perspective-taking under norm conflict、coherence gate experiment の4タスク、298シナリオ、17モデル
- **Social Friction Bench**（Benjamyn Wilson）: 社会的レジスター（文脈に応じた話し方の調整）のテスト
- サルカズム検出に特化したベンチマーク（Arezzio Rietti）

### 設計上の重要な知見

**データ汚染対策が必須**: Sally-Anneテストやsmarties問題のような古典的ToMタスクは全てのトレーニングデータに含まれている。そのまま使うと、推論ではなく「記憶の再生」を測定してしまう。対策として、**新しいシナリオを手続き的に生成**し、エージェント名・場所・信念状態をランダム化すること。

**表面的な丁寧さと真の社会的推論を区別する**: 多くのLLM社会性評価は「この返答は失礼か？」というパターンマッチングで解ける問題を測定している。本当に測るべきは「人物Xが真実と信じていることを追跡できるか」という**心的状態帰属（mental state attribution）**。

**難易度グラデーションを設ける**: 基本的な1次のfalse beliefでは14/17モデルが1.00を取り天井効果が出る。差別化のためには、信念の次数のネスティング（1次→2次→3次）だけでなく、**社会的推論の次元を変える**こと（例：間接的発話行為、文化的文脈における規範の衝突）。

**DeepSeek-R1の特異的な失敗パターン**: R1はSocial Cognitionで壊滅的に低いスコア（false belief tracking: 0.00、indirect speech acts: 0.12）を出す。これは推論能力の欠如ではなく、chain-of-thoughtが長すぎて最終出力を安定させられない「認知的制御の失敗」と見られている。他トラック（Attention, Executive Functions, Metacognition）でも同様のパターンが観察されており、クロスベンチマークの重要な知見。

**小さいモデルが大きいモデルを上回ることがある**: Gemini Flashが Proを、Claude HaikuがOpusを上回るケースが報告されている。拡張的な熟考が高速な社会的推論を阻害する可能性がある（dual-process theoryとの関連）。

---

## 4. Writeupに書くべきこと（テンプレート）

公式テンプレートに沿い、1,500語以内で以下を構成：

```
### Project Name
### Your Team
### Problem Statement
  - Social Cognitionのどの側面を測定するか、なぜそれが重要か
### Task & benchmark construction
  - タスクの構造、コードの実装方法
### Dataset
  - データの出所、カラム構成、データ型
  - 汚染対策（手続き的生成等）の説明
### Technical details
  - ベンチマーク実装の技術的詳細
### Results, insights, and conclusions
  - モデル間のパフォーマンス比較
  - ユニークなインサイト（★ここが30%のNovelty評価に直結）
### Organizational affiliations
### References & citations
  - 関連論文（Burnell et al. 2026, Baron-Cohen 1985, Searle 1975 等）
```

---

## 5. 実践的なTIPS

- **サンプルサイズ**: 30問は少なすぎる。審査員（MartynaPlomecka）が明言。**100問以上**が推奨。各質問を3〜5回実行して平均・標準偏差を算出するアプローチも有効
- **スコアリング**: バイナリ（pass/fail）よりも**連続値（0.0〜1.0）**の方がモデル間の差別化に有効
- **カテゴリ別の分析**: サブカテゴリ（sarcasm種類、ToMの次数等）ごとのパフォーマンスを報告すると、分析の深みが増す
- **LLM-as-Judgeへの依存を避ける**: 可能な限り**決定的スコアリング**（regex解析等）を使い、回答の曖昧さを排除する
- **クォータ**: 足りなければ kaggle-benchmarks-agi-hackathon@google.com やDiscussionで増額リクエスト可能
- **Gemma 4がリリース済み**: 最新モデルでの評価はプラス要素だが、レート制限で不安定な場合は除外しても問題なし（運営確認済み）
- **ベンチマークのリーダーボード表示にバグ**があった時期がある。結果が消えた場合でもデータ自体は保存されているとのこと

---

## 6. 差別化のためのアイデア（Discussionから着想）

Social Cognitionで他の参加者と差別化するには：

- **古典的ToMを超える**: False beliefだけでなく、faux pas recognition（社会的失言の検出）、indirect speech act（皮肉・暗示・含意の理解）、多者間の信念追跡など
- **文化的コンテキスト**: 日本語話者としての知見を活かし、日本とアメリカの社会的規範の違い（例：丁寧な断り方の解釈）を組み込む
- **出力安定性のテスト**: Chain-of-Thoughtモデルが社会的推論で最終出力を安定させられるかという「coherence gate」の観点
- **交渉やpartial informationの状況**: 公式例にも挙げられているが、自動スコアリングが難しい領域。うまく設計できれば高い新規性

このコンペは「既知の知識のテスト」ではなく「認知能力の測定」が求められています。表面的なパターンマッチで解けない、モデルの本質的な社会的推論能力を引き出すベンチマークを目指してください。頑張ってください！