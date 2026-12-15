Dear Editor,

Please consider the enclosed manuscript, "Fast charging as water-filling: closed-form optimal current profiles, a certified time–damage bound, and Bayesian learning of the damage density", for publication in *Applied Energy*.

Fast-charging protocols are currently optimized either by numerical optimal control of electrochemical models or by black-box Bayesian optimization over a few current steps. The manuscript connects the two through a single change of variable: writing the protocol as time per unit charge instead of current over time makes minimum-damage charging in a fixed time a separable convex problem. This yields:

1. a closed-form optimal profile, the smaller of the physical current limit and an iso-damage current, together with a lower bound on the damage of any protocol of given duration (a thermodynamic length), both formally verified in the Lean 4 proof assistant;
2. a learning scheme in which every charging experiment is a linear measurement of a one-dimensional damage density, so that Bayesian optimization over protocols becomes conjugate Bayesian learning of a curve, with exact Bayes decisions and posterior certificates;
3. an extension in which the voltage limit enters as constant-voltage boundary phases.

The empirical part reports a synthetic benchmark, a Doyle–Fuller–Newman study with lithium plating and SEI growth in two phases whose hypotheses and code were frozen (SHA-256) before the test conditions were run, and an analysis of the public data of Attia et al. (Nature, 2020). In the DFN tests, learning the damage density beat Bayesian optimization in all 16 paired runs against each of three baselines, including one that searches a smooth family containing the optimal shapes, and the iso-damage profile with a constant-voltage phase beat time-matched CC-CV in 5 of 6 comparisons, a result that held under two other plating parametrizations; a search over all twelve-cell shapes improved on the simple shapes by less than 0.4 %. On the real-cell data, the separable model fitted to early predictions ranked the nine validation protocols by observed cycle life (Spearman 0.90), and its closed-form optimum is close to the best protocol found by the original closed-loop search.

The results are reported in full, including deviations and failed hypotheses: additivity at 10 °C, exponents varying with state of charge, and the transfer from single-charge damage to cycle life when the currents are not re-matched to the charging time as the cell ages (the transfer holds, post hoc, when they are). Some findings limit the method's practical value: at fixed time and with the default plating kinetics, protocol shape changes the damage of one charge by a few per cent, whereas temperature changes it several-fold, and with self-heating the separable damage model breaks down. When plating depends more steeply on overpotential, the closed form gains 6–12 % over CC-CV, so how much shaping is worth is itself a property of the cell that the method estimates. We believe that these findings are themselves useful to the community designing experimental campaigns for fast charging.

The work fits the scope of *Applied Energy* as a contribution to the operation of electrochemical energy storage: it gives charger designers a closed-form protocol, a certified limit on what any protocol can achieve, and a data-efficient way to calibrate both on a given cell, and it builds on the Bayesian-optimization approach to fast charging published in this journal by Jiang et al. (2022).

All code, results, frozen protocols and proofs are publicly available under the MIT licence. The manuscript has not been published and is not under consideration elsewhere; a preprint is being posted on arXiv, as Elsevier's sharing policy allows. The author used an AI assistant during the work, as declared in the manuscript.

Sincerely,

Eduardo Pérez González
