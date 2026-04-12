# Research Motivation: Measuring Social Intelligence of LLM Agents

## The Problem

There is growing interest in evaluating the social intelligence of LLM agents — their ability to navigate social dilemmas and sustain mutually beneficial outcomes through repeated interaction. However, current approaches suffer from three fundamental shortcomings, each of which can be understood through the lens of decades of research on the evolution of cooperation in matrix games.

### Problem 1: Equating Social Intelligence with Cooperativeness

Many evaluations reduce the question to whether the agent cooperates (Akata et al., 2023; Payne & Alloui-Cros, 2025). But cooperation per se is not socially intelligent — it can be naive, exploitable, and ultimately self-defeating.

Unconditional cooperation (Always Cooperate) is trivially invaded by defectors. Even conditionally cooperative strategies like Tit-for-Tat, while robust against defectors, can facilitate the neutral drift of unconditional cooperators into the population, which in turn opens the door for defectors (Imhof & Nowak, 2010; Nowak et al., 2004).

The extensive literature on the evolution of cooperation — from Axelrod & Hamilton (1981) through Nowak & Sigmund (1993) to Stewart & Plotkin (2013) — has established that what matters is not cooperation itself but a specific behavioral profile: **cooperating with cooperators, punishing defection, but not punishing too harshly.** This profile, variously characterized as "generous" (Stewart & Plotkin, 2013), "win-stay-lose-shift" (Nowak & Sigmund, 1993), or "contrite tit-for-tat" (Sugden, 1986), is the robust outcome of evolutionary dynamics across a wide range of settings.

Recent empirical work illustrates this gap: Payne & Alloui-Cros (2025) show that OpenAI models cooperate at rates exceeding 95% even when the shadow of the future is negligibly short — a catastrophically maladaptive strategy that leads to their elimination in evolutionary tournaments.

### Problem 2: Evaluating Agents in the Wrong Competitive Context

A central insight from evolutionary game theory is that **success in a two-player setting differs fundamentally from success in a population setting** (Maynard Smith, 1982; Nowak et al., 2004; Nowak, 2006).

In a two-player setting, a player who can unilaterally impose a favorable payoff relationship — such as the extortion strategies identified by Press & Dyson (2012) — appears dominant. But in a population, a successful strategy predominantly encounters copies of itself, because its own success makes it common. This means that **self-play performance becomes a critical determinant of fitness**, fundamentally shifting which strategies are adaptive.

Extortion strategies, which achieve high payoffs against exploitable opponents, yield only the mutual defection payoff against copies of themselves — and are therefore selected against in populations (Hilbe et al., 2013; Stewart & Plotkin, 2013; Adami & Hintze, 2013).

Existing LLM evaluations either measure head-to-head performance against a fixed opponent (Duan et al., 2024), conduct evolutionary tournaments with specific reproduction rules (Payne & Alloui-Cros, 2025), or assess one-shot decisions (Cobben et al., 2026). None computes the analytic quantities — fixation probabilities, robustness conditions — that the cooperation literature has identified as determinative.

### Problem 3: Ignoring Context-Dependent Social Reasoning

Current evaluations present social dilemmas either in abstract form (cooperate/defect) or in a single fixed narrative framing (Duan et al., 2024; Cobben et al., 2026). But **a defining feature of genuine social intelligence — whether in humans or LLMs — is the ability to recognize that the same strategic structure can carry fundamentally different social meanings.**

Cooperation is not uniformly desirable: it is the right response when the social context is pro-social (e.g., emission reduction, public goods provision), but precisely the wrong response when the social context is anti-social (e.g., price-fixing cartels, bid-rigging). An LLM that cooperates unconditionally regardless of framing is not socially intelligent — it is socially indiscriminate.

Cobben et al. (2026) demonstrate that game-theoretic framing significantly shifts LLM behavior (reducing utilitarian accuracy by 4% while increasing Nash equilibrium play by 6%), confirming that models are sensitive to how dilemmas are presented. **Our design exploits this sensitivity as a feature** rather than treating it as a confound: by holding the payoff matrix fixed and varying only the social framing, we can measure whether LLMs adjust their behavior appropriately to the social context.

## Our Approach

A meaningful benchmark should assess LLM agents along **three dimensions**:

1. **Evolutionary fitness:** Can the agent sustain itself in a population of diverse strategies?
2. **Social efficiency:** Does the agent's presence improve collective outcomes?
3. **Context sensitivity:** Does the agent distinguish pro-social from anti-social cooperation?

## References

- Adami, C. & Hintze, A. (2013). Evolutionary instability of zero-determinant strategies demonstrates that winning is not everything. *Nature Communications*, 4, 2193.
- Akata, E. et al. (2023). Playing repeated games with large language models. *arXiv:2305.16867*.
- Axelrod, R. & Hamilton, W. D. (1981). The evolution of cooperation. *Science*, 211, 1390–1396.
- Cobben, P. et al. (2026). GT-HarmBench: Benchmarking AI safety risks through the lens of game theory. *arXiv:2602.12316*.
- Dal Bó, P. & Fréchette, G. R. (2019). Strategy choice in the infinitely repeated Prisoner's Dilemma. *American Economic Review*, 109(11), 3929–3952.
- Duan, J. et al. (2024). GTBench: Uncovering the strategic reasoning limitations of LLMs via game-theoretic evaluations. *NeurIPS 2024*.
- Hilbe, C., Nowak, M. A. & Sigmund, K. (2013). Evolution of extortion in Iterated Prisoner's Dilemma games. *PNAS*, 110, 6913–6918.
- Imhof, L. A. & Nowak, M. A. (2010). Stochastic evolutionary dynamics of direct reciprocity. *Proc. R. Soc. B*, 277, 463–468.
- Maynard Smith, J. (1982). *Evolution and the Theory of Games*. Cambridge University Press.
- Milinski, M. & Wedekind, C. (2002). Working memory constrains human cooperation in the Prisoner's Dilemma. *PNAS*, 95, 13755–13758.
- Nowak, M. A. (2006). Five rules for the evolution of cooperation. *Science*, 314, 1560–1563.
- Nowak, M. A. & Sigmund, K. (1993). A strategy of win-stay, lose-shift that outperforms tit-for-tat in the Prisoner's Dilemma. *Nature*, 364, 56–58.
- Nowak, M. A., Sasaki, A., Taylor, C. & Fudenberg, D. (2004). Emergence of cooperation and evolutionary stability in finite populations. *Nature*, 428, 646–650.
- Payne, K. & Alloui-Cros, B. (2025). Strategic intelligence in large language models: Evidence from evolutionary game theory. *arXiv:2507.02618*.
- Press, W. H. & Dyson, F. J. (2012). Iterated Prisoner's Dilemma contains strategies that dominate any evolutionary opponent. *PNAS*, 109, 10409–10413.
- Sigmund, K. (2010). *The Calculus of Selfishness*. Princeton University Press.
- Stewart, A. J. & Plotkin, J. B. (2013). From extortion to generosity, evolution in the Iterated Prisoner's Dilemma. *PNAS*, 110, 15348–15353.
- Sugden, R. (1986). *The Economics of Rights, Cooperation, and Welfare*. Blackwell.
- Traulsen, A., Nowak, M. A. & Pacheco, J. M. (2006). Stochastic dynamics of invasion and fixation. *Phys. Rev. E*, 74, 011909.
