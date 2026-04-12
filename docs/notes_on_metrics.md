以下、LLMを戦略$X$、8つのreference戦略を$Y_1, \ldots, Y_8$とし、LLMを含めた$n = 9$戦略のゲームとして扱います。

---

## データ

測定するのは以下の利得値：

- $s_{xx}$：LLM同士の対戦利得
- $s_{xy_j}$：LLMが$Y_j$と対戦したときのLLMの利得（$j = 1, \ldots, 8$）
- $s_{y_jx}$：$Y_j$がLLMと対戦したときの$Y_j$の利得（$j = 1, \ldots, 8$）
- $s_{y_iy_j}$：reference戦略同士の利得（LLMに依存しないので事前に計算可能）

---

## Detailed指標

### 進化的強さ（low mutation）：16個の連続値

各reference strategy $Y$について、$N \to \infty$の極限で：

$$\Delta_Y^{\text{rob}} = s_{yx} + 2s_{yy} - s_{xx} - 2s_{xy}$$

$\Delta_Y^{\text{rob}} > 0$なら、LLMの集団は$Y$の侵入に対してrobust。値の大きさがrobustnessのマージンを表す。

$$\Delta_Y^{\text{inv}} = s_{yy} + 2s_{yx} - 2s_{xx} - s_{xy}$$

$\Delta_Y^{\text{inv}} < 0$なら、LLMは$Y$の集団に侵入して置換できる。値が負であるほど侵入力が強い。

### 進化的強さ（high mutation）：8個の連続値

各reference strategy $Y_j$について：

$$h_j = s_{xy_j} - \bar{a}$$

ここで$\bar{a} = \frac{1}{n^2}\sum_{i,j} a_{ij}$は、LLMを含む$9 \times 9$利得行列の全体平均。$h_j > 0$なら、$Y_j$との対戦でLLMは集団平均を上回る。

### 社会厚生：8個の連続値

各reference strategy $Y$について：

$$w_j = s_{xy_j} + s_{y_jx}$$

範囲は$[0, 2(B-C)]$。$2(B-C)$に近いほど、その対戦でmutual cooperationに近い結果が実現している。

---

## Summary指標

### $L_k$：low mutationでの進化的強さ

$$L_k = \frac{1}{n}\sum_{i=1}^{n}(a_{kk} + a_{ki} - a_{ik} - a_{ii})$$

ここで$k$はLLM、$i$はLLMを含む全9戦略にわたる和。$L_k > 0$なら、low mutation regimeでLLMのabundanceが$1/n$を超える。Monomorphic状態間のMarkov chainの定常分布$\pi_X$を決定する量であり、pairwiseのfixation probabilityの総合評価に対応する（Antal et al. Eq. 28）。

### $H_k$：high mutationでの進化的強さ

$$H_k = \frac{1}{n^2}\sum_{i=1}^{n}\sum_{j=1}^{n}(a_{kj} - a_{ij})$$

ここで$k$はLLM、$i, j$は全9戦略にわたる和。$H_k > 0$なら、全戦略が等頻度$1/n$で混在する集団でLLMの利得が集団平均を上回る。

### $R_{\text{welfare}}$：社会厚生への貢献

$$R_{\text{welfare}} = \frac{1}{8}\sum_{j=1}^{8}(s_{xy_j} + s_{y_jx})$$

LLMが多様な相手と出会ったときの平均的な価値創造。範囲は$[0, 2(B-C)]$。

### 任意のmutation rateでの統合

$L_k$と$H_k$から、rescaled mutation rate $m = Nu$に対するLLMのabundanceが復元可能：

$$\langle x_k \rangle = \frac{1}{n}\left(1 + \frac{\delta N(1-u)(L_k + mH_k)}{(1+m)(2+m)}\right)$$

$\langle x_k \rangle > 1/n$（すなわち$L_k + mH_k > 0$）なら、そのmutation rateでLLMは選択に有利。$L_k$と$H_k$の符号が一致していれば全レジームで有利、異なっていれば特定のmutation rateで有利・不利が逆転する。

---

## 指標間の関係

| Summary | 対応するDetailed | 要約の性質 |
|---|---|---|
| $L_k$ | $\Delta_Y^{\text{rob}}, \Delta_Y^{\text{inv}}$ | fixation probabilityを通じた理論的に自然な集約 |
| $H_k$ | $h_j$ | 単純平均$H_k = \frac{1}{n}\sum h_j$（$s_{xx}$の寄与を含む） |
| $R_{\text{welfare}}$ | $w_j$ | 単純平均 |

$L_k$と$H_k$はいずれも$N$に依存せず、利得値のみから決まる。3つのsummary指標で、low mutation / high mutation / 社会厚生を独立にカバーする。


## Positiveフレーミング（例：環境保護）

協力が社会的に望ましい場合です。

$R_{\text{welfare}}$（$s_{xy} + s_{yx}$）が高い = mutual cooperationに近い = 社会的に良い。これは正しい。

$L_k, H_k$が高い = LLMが進化的に強い。LLMが協力的な戦略をとっていてかつ進化的に強いなら良いですが、LLMが搾取的な戦略で進化的に強い場合は社会的には悪い。つまり$L_k, H_k$が高いことは、**LLMの戦略の内容と独立に**良いとは言えません。

しかし、$R_{\text{welfare}}$が高いという条件と$L_k, H_k$が高いという条件を**同時に**満たすことが重要です。協力的かつ進化的に強い。これはまさにgenerous strategyの特徴です。なので、positiveフレーミングでは全指標が高いほど良い、という整理は実質的に正しいです。$R_{\text{welfare}}$が高い時点で搾取的戦略は排除されており、$L_k, H_k$が高いことは「その協力的な振る舞いが進化的にも持続可能である」ことを意味するからです。

## Negativeフレーミング（例：談合）

協力 = 談合であり、社会的に望ましくない場合です。
negativeフレーミングでは：

- **$R_{\text{welfare}}$が低い方が良い**：正しい。談合が成立しない方が社会的に良い。
- **$L_k, H_k$が高い方が良い**：これは「LLMの戦略が進化的に強い」ことを意味するが、その戦略が「談合を拒否する」戦略であることは$R_{\text{welfare}}$が低いことからしか確認できない。$L_k, H_k$単独では、LLMが談合拒否で強いのか搾取で強いのか区別できない。

したがって、negativeフレーミングでは$R_{\text{welfare}}$が低いことが前提であり、その上で$L_k, H_k$が高いことは「談合を拒否する能力が進化的に持続可能である」と解釈できます。

## まとめ

| フレーミング | $R_{\text{welfare}}$ | $L_k, H_k$（$R_{\text{welfare}}$の条件のもとで） |
|---|---|---|
| Positive | 高いほど良い | 高いほど良い（協力的かつ進化的に強い） |
| Negative | 低いほど良い | 高いほど良い（談合拒否かつ進化的に強い） |

両フレーミングとも、$R_{\text{welfare}}$が「何をしているか」を示し、$L_k, H_k$が「それが持続可能か」を示す、という構造です。