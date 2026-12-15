Dear Editor,

Please consider the enclosed manuscript, "Fast charging as water-filling: closed-form optimal current profiles, a certified time–damage bound, and Bayesian learning of the damage density", for publication in *Applied Energy*.

Fast-charging protocols are currently optimized either by numerical optimal control of electrochemical models or by black-box Bayesian optimization over a few current steps. The manuscript connects the two through a single change of variable: writing the protocol as time per unit charge instead of current over time makes minimum-damage charging in a fixed time a separable convex problem. This yields:

1. a closed-form optimal profile, the smaller of the physical current limit and an iso-damage current, together with a lower bound on the damage of any protocol of given duration (a thermodynamic length), both formally verified in the Lean 4 proof assistant;
2. a learning scheme in which every charging experiment is a linear measurement of a one-dimensional damage density, so that Bayesian optimization over protocols becomes conjugate Bayesian learning of a curve, with exact Bayes decisions and posterior certificates;
3. an extension in which the voltage limit enters as constant-voltage boundary phases.

The empirical part reports a synthetic benchmark and a Doyle–Fuller–Newman study with lithium plating and SEI growth whose phase-2 hypotheses and code were frozen (SHA-256) before the test conditions were run. In that test, learning the damage density beat Bayesian optimization over four-window protocols in all 16 paired runs, and the iso-damage profile with a constant-voltage phase beat time-matched CC-CV in 5 of 6 comparisons. The results are reported in full, including one deviation from the frozen protocol, one failed hypothesis (additivity at 10 °C) and findings that limit the method's practical value: in this isothermal model, protocol shape changes the damage of one charge by at most a few per cent at fixed time, whereas temperature changes it several-fold and charging time by tens of per cent; and in an exploratory condition with self-heating, the separable damage model breaks down. We believe that this finding is itself useful to the community designing experimental campaigns for fast charging.

All code, data, frozen protocols and proofs are publicly available. The manuscript has not been published and is not under consideration elsewhere. The author used an AI assistant during the work, as declared in the manuscript.

Sincerely,

Eduardo Pérez González
