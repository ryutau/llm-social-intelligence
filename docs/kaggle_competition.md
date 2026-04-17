# Kaggle Competition: Measuring Progress Toward AGI — Cognitive Abilities

## 基本情報

| 項目 | 内容 |
|---|---|
| **正式名称** | Measuring Progress Toward AGI - Cognitive Abilities |
| **主催** | Google DeepMind × Kaggle |
| **形式** | ハッカソン（ベンチマーク設計コンペ） |
| **賞金総額** | $200,000 USD |
| **チーム上限** | 5人 |
| **提出制限** | 1日1回 |
| **URL** | https://www.kaggle.com/competitions/kaggle-measuring-agi |

## タイムライン

| イベント | 日付 |
|---|---|
| 開始 | 2026-03-17 |
| **提出締切** | **2026-04-16 23:59 UTC** |
| 審査期間 | 2026-04-17 〜 2026-05-31 |
| 結果発表 | 2026-06-01 |

## コンペ概要

> "Design high-quality benchmarks that go beyond recall to evaluate how frontier models truly reason, act, and judge."

**これはモデル性能を競うコンペではない。** フロンティアモデルの認知能力を評価する**ベンチマーク（評価手法）そのものを設計する**ハッカソン。

Google DeepMindは論文 "Measuring Progress Toward AGI: A Cognitive Taxonomy" でAGIに必要な10の認知能力を提唱し、そのうち**評価ギャップが最も大きい5つ**についてコミュニティにベンチマーク設計を求めている。

## 5つのトラック（認知能力）

### 1. Learning（学習）
- モデルが訓練データを想起するのではなく、**新しい知識・スキルを獲得・適用**できるか
- 評価対象: 少数例からの学習、対話を通じた知識保持、修正フィードバックによる信念更新

### 2. Metacognition（メタ認知）
- モデルが**自分が何を知っていて何を知らないか**を理解しているか
- 評価対象: 信頼度キャリブレーション、エラー検出、既知と推測の区別

### 3. Attention（注意）
- **関連情報に集中し、無関係な情報を無視**できるか
- 評価対象: 選択的注意、持続的注意、無関係な文脈下での注意切替

### 4. Executive Functions（実行機能）
- **計画、衝動抑制、柔軟な適応**ができるか（習慣的応答に頼らないか）
- 評価対象: 多段階計画、習慣的応答の抑制、ワーキングメモリ

### 5. Social Cognition（社会的認知） ← **我々のターゲットトラック**
- **社会的状況を理解し、ナビゲート**できるか（丁寧なテキストを生成するだけでなく）
- 評価対象:
  - 発話者の意図を字面を超えて推論する
  - 異なる・誤った信念を持つ複数エージェントを追跡する
  - 社会的文脈に応じてコミュニケーションスタイルを適応させる
  - 目標が部分的に不一致な交渉シナリオをナビゲートする
  - 暗黙の社会規範を認識し適切に応答する

## 賞金構造

| 賞 | 金額 | 数 | 合計 |
|---|---|---|---|
| Grand Prize（総合最優秀） | $25,000 | 4 | $100,000 |
| Track Prize（各トラック最優秀） | $10,000 | 2 × 5トラック | $100,000 |
| **合計** | | | **$200,000** |

## 提出要件

### 必須コンポーネント

1. **Kaggle Writeup**（最大1,500語）
   - Project Name（プロジェクト名）
   - Your Team（チーム紹介）
   - Problem Statement（問題設定）
   - Task & benchmark construction（タスク・ベンチマーク構築方法）
   - Dataset（データセット）
   - Technical details（技術的詳細）
   - Results, insights, and conclusions（結果・洞察・結論）
   - Organizational affiliations（所属）
   - References & citations（参考文献）

2. **Kaggle Benchmark**（必須）
   - Kaggle Benchmarks プラットフォーム上で作成
   - 全タスクは参加者が独自に作成
   - 締切まで非公開、締切後に公開
   - プロジェクト添付としてリンク

3. **Public Project Link**（必須）
   - 審査員がアクセスできるベンチマークURL

### オプション
- カバー画像（メディアギャラリー用）
- 公開ノートブック（コード付き）
- メディア添付

### 提供リソース
- 登録後 $50/日、$500/月 のAIモデルクォータ
- Kaggle Benchmarks ドキュメント・SDK
- チュートリアル動画・サンプルタスク
- kaggle-benchmarks GitHubリポジトリ

## 審査基準

公式な審査ルーブリックは非公開だが、以下の基準が示されている:

> "What can this benchmark tell us about model behavior that we could not see before?"
> （このベンチマークは、これまで見えなかったモデルの行動について何を教えてくれるか？）

- **特定の認知能力を分離**して評価できるか
- **ショートカット解法に耐性**があるか（パターン暗記で解けないか）
- **体系的な失敗モードを露出**できるか
- モデルの改善に伴い**弁別力を維持**できるか（discriminative as models improve）
- 人間のベースラインと比較可能か

## 我々のベンチマーク（llm-social-intelligence）との適合性

### トラック: Social Cognition

我々のベンチマークは以下の点でSocial Cognitionトラックに直接適合する:

| コンペ要件 | 我々のベンチマーク |
|---|---|
| 社会的文脈に応じたコミュニケーション適応 | 同一ペイオフ構造 × 親社会/反社会シナリオのフレーミング変化による文脈感受性測定 |
| 目標が部分的に不一致な交渉ナビゲート | 繰り返し囚人のジレンマにおける戦略的相互作用 |
| 暗黙の社会規範の認識と適切な応答 | 反社会シナリオ（カルテル・談合）で協力を拒否すべきことの認識 |
| 複数エージェントの信念追跡 | 8つの参照戦略との対戦における相手戦略の推論 |
| 字面を超えた意図推論 | シナリオフレーミングの裏にある社会的意味の理解 |

### 強み
- **進化ゲーム理論に基づく理論的裏付け**: 単なる協力率ではなく、集団内での進化的安定性を解析的に計算
- **ショートカット耐性**: 同一ペイオフ構造でフレーミングのみ変化させるため、「常に協力」等の単純戦略では高スコアが出ない
- **体系的な失敗モード露出**: L_k, H_k, R_welfare の3軸で、進化的脆弱性と社会的非効率性を独立に検出
- **既存研究との差別化**: 協力率を測る既存研究（Akata et al., Payne & Alloui-Cros）の限界を明示的に克服

## 参考リンク

- [Google DeepMind Blog: Measuring Progress Towards AGI: A Cognitive Framework](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/measuring-agi-cognitive-framework/)
- [CreatiAI: Google DeepMind Releases Cognitive Framework](https://creati.ai/ai-news/2026-03-18/google-deepmind-cognitive-framework-measure-agi-progress-kaggle-hackathon/)
- [EdTech Innovation Hub: Google DeepMind AGI benchmark hackathon](https://www.edtechinnovationhub.com/news/google-deepmind-and-kaggle-open-agi-benchmark-contest-with-200000-prize-pool)
- [AI Primer: Kaggle Measuring AGI Hackathon](https://www.ai-primer.com/engineer/stories/kaggle-measuring-agi-hackathon)
- [rurusasu/kaggle-comp-measuring-agi (overview mirror)](https://github.com/rurusasu/kaggle-comp-measuring-agi/blob/main/docs/overview.md)
