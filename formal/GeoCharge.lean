import Mathlib.Analysis.MeanInequalities

/-!
# Optimal charging in the state-of-charge domain (docs/teoria.md)

A protocol gives each SOC cell `k` (width `h k`) a time per unit charge `s k`.
The damage of one charge is `∑ h k * a k * s k ^ (1 - p)`, its duration
`∑ h k * s k`, and the current limit reads `m k ≤ s k`.

* `waterfill_optimal_abstract`: tangent inequalities plus equal slopes on free
  cells (and slopes `≥ -λ` on clamped cells) give global optimality among all
  feasible protocols with the same duration (Proposition 2, any convex cost).
* `tangent_rpow`: the tangent inequality of `x ↦ x ^ (1 - p)`, `p > 1`.
* `waterfill_optimal`: the water-filling profile `s k = max (m k) (c * a k ^ (1/p))`
  is optimal (Proposition 2 for the power law).
* `holder_bound`: `(∑ c) ^ p ≤ (∑ c ^ p * x ^ (1 - p)) * (∑ x) ^ (p - 1)`, the
  thermodynamic-length lower bound (Proposition 1, with `c = h a^(1/p)` and
  `x = h s`), and `holder_bound_attained`: equality for `x ∝ c`.
-/

open Finset Real

namespace GeoCharge

/-- Proposition 2, abstract form.  `φs k` and `φt k` are the costs of cell `k`
under the candidate `s` and under any competitor `t`; `g k` is the slope used
in the tangent inequality at `s k`. -/
theorem waterfill_optimal_abstract {ι : Type*} (S : Finset ι) (h m s t φs φt g : ι → ℝ)
    (lam : ℝ) (hh : ∀ k ∈ S, 0 ≤ h k)
    (tangent : ∀ k ∈ S, φs k + g k * (t k - s k) ≤ φt k)
    (free : ∀ k ∈ S, m k < s k → g k = -lam)
    (clamped : ∀ k ∈ S, s k = m k → -lam ≤ g k)
    (hs : ∀ k ∈ S, m k ≤ s k) (ht : ∀ k ∈ S, m k ≤ t k)
    (time : ∑ k ∈ S, h k * t k = ∑ k ∈ S, h k * s k) :
    ∑ k ∈ S, h k * φs k ≤ ∑ k ∈ S, h k * φt k := by
  have key : ∀ k ∈ S, h k * φs k - lam * (h k * t k - h k * s k) ≤ h k * φt k := by
    intro k hk
    have h1 : -lam * (t k - s k) ≤ g k * (t k - s k) := by
      rcases (hs k hk).lt_or_eq with hlt | heq
      · rw [free k hk hlt]
      · have hts : 0 ≤ t k - s k := by linarith [ht k hk]
        exact mul_le_mul_of_nonneg_right (clamped k hk heq.symm) hts
    have h2 : h k * (-lam * (t k - s k)) ≤ h k * (φt k - φs k) :=
      mul_le_mul_of_nonneg_left (by linarith [tangent k hk]) (hh k hk)
    nlinarith [h2]
  have total := Finset.sum_le_sum key
  rw [Finset.sum_sub_distrib, ← Finset.mul_sum, Finset.sum_sub_distrib, time, sub_self,
    mul_zero, sub_zero] at total
  exact total

/-- `z ^ (1 - p) + (p - 1) * z ≥ p` for `z > 0` and `p > 1` (weighted AM–GM). -/
theorem amgm_rpow {p z : ℝ} (hp : 1 < p) (hz : 0 < z) : p ≤ z ^ (1 - p) + (p - 1) * z := by
  have hp0 : 0 < p := by linarith
  have w1 : 0 ≤ 1 / p := by positivity
  have w2 : 0 ≤ (p - 1) / p := div_nonneg (by linarith) hp0.le
  have hw : 1 / p + (p - 1) / p = 1 := by field_simp
  have amgm := Real.geom_mean_le_arith_mean2_weighted w1 w2 (rpow_nonneg hz.le (1 - p)) hz.le hw
  have lhs : (z ^ (1 - p)) ^ (1 / p) * z ^ ((p - 1) / p) = 1 := by
    rw [← rpow_mul hz.le, ← rpow_add hz]
    have : (1 - p) * (1 / p) + (p - 1) / p = 0 := by field_simp
    rw [this, rpow_zero]
  rw [lhs] at amgm
  have e : 1 / p * z ^ (1 - p) + (p - 1) / p * z = (z ^ (1 - p) + (p - 1) * z) / p := by
    field_simp
  rw [e, le_div_iff₀ hp0, one_mul] at amgm
  exact amgm

/-- Tangent inequality of `x ↦ x ^ (1 - p)` at `s > 0`, for `p > 1`. -/
theorem tangent_rpow {p s t : ℝ} (hp : 1 < p) (hs : 0 < s) (ht : 0 < t) :
    s ^ (1 - p) + (1 - p) * s ^ (-p) * (t - s) ≤ t ^ (1 - p) := by
  have hz : 0 < t / s := div_pos ht hs
  have base := amgm_rpow hp hz
  have hsp : 0 < s ^ (1 - p) := rpow_pos_of_pos hs _
  -- (t/s)^(1-p) = t^(1-p) / s^(1-p) and s^(-p) = s^(1-p) / s.
  rw [div_rpow ht.le hs.le] at base
  have hneg : s ^ (-p) = s ^ (1 - p) / s := by
    rw [show (1 - p) = -p + 1 by ring, rpow_add hs, rpow_one]; field_simp
  rw [hneg]
  have key : s ^ (1 - p) * p ≤ t ^ (1 - p) + (p - 1) * (t / s) * s ^ (1 - p) := by
    have := mul_le_mul_of_nonneg_left base hsp.le
    rwa [mul_add, mul_div_cancel₀ _ hsp.ne', mul_comm (s ^ (1 - p)) ((p - 1) * (t / s))] at this
  have e : (1 - p) * (s ^ (1 - p) / s) * (t - s) = (1 - p) * (t / s) * s ^ (1 - p) + (p - 1) * s ^ (1 - p) := by
    field_simp; ring
  rw [e]; nlinarith [key]

/-- Proposition 2: the water-filling profile is optimal for the power-law damage. -/
theorem waterfill_optimal {ι : Type*} (S : Finset ι) (h a m t : ι → ℝ) {p c : ℝ}
    (hp : 1 < p) (hc : 0 < c) (hh : ∀ k ∈ S, 0 ≤ h k) (ha : ∀ k ∈ S, 0 < a k)
    (ht : ∀ k ∈ S, m k ≤ t k) (htpos : ∀ k ∈ S, 0 < t k)
    (time : ∑ k ∈ S, h k * t k = ∑ k ∈ S, h k * max (m k) (c * a k ^ (1 / p))) :
    ∑ k ∈ S, h k * (a k * max (m k) (c * a k ^ (1 / p)) ^ (1 - p)) ≤
      ∑ k ∈ S, h k * (a k * t k ^ (1 - p)) := by
  set s : ι → ℝ := fun k => max (m k) (c * a k ^ (1 / p)) with hs_def
  have hp0 : 0 < p := by linarith
  have core : ∀ k ∈ S, 0 < c * a k ^ (1 / p) := fun k hk =>
    mul_pos hc (rpow_pos_of_pos (ha k hk) _)
  have spos : ∀ k ∈ S, 0 < s k := fun k hk => lt_of_lt_of_le (core k hk) (le_max_right _ _)
  -- (c a^(1/p))^(-p) = c^(-p) / a
  have power : ∀ k ∈ S, (c * a k ^ (1 / p)) ^ (-p) = c ^ (-p) / a k := by
    intro k hk
    rw [mul_rpow hc.le (rpow_nonneg (ha k hk).le _), ← rpow_mul (ha k hk).le,
      show 1 / p * -p = -1 by field_simp, rpow_neg_one, div_eq_mul_inv]
  refine waterfill_optimal_abstract S h m s t (fun k => a k * s k ^ (1 - p))
    (fun k => a k * t k ^ (1 - p)) (fun k => a k * ((1 - p) * s k ^ (-p)))
    ((p - 1) * c ^ (-p)) hh ?_ ?_ ?_ (fun k _ => le_max_left _ _) ht time
  · intro k hk
    have hta := mul_le_mul_of_nonneg_left (tangent_rpow hp (spos k hk) (htpos k hk)) (ha k hk).le
    have e : a k * (s k ^ (1 - p) + (1 - p) * s k ^ (-p) * (t k - s k)) =
        a k * s k ^ (1 - p) + a k * ((1 - p) * s k ^ (-p)) * (t k - s k) := by ring
    show a k * s k ^ (1 - p) + a k * ((1 - p) * s k ^ (-p)) * (t k - s k) ≤ a k * t k ^ (1 - p)
    linarith [hta, e]
  · intro k hk hlt
    have hlt' : m k < c * a k ^ (1 / p) := by
      rcases lt_max_iff.mp hlt with h1 | h1
      · exact absurd h1 (lt_irrefl _)
      · exact h1
    have hsk : s k = c * a k ^ (1 / p) := max_eq_right hlt'.le
    show a k * ((1 - p) * s k ^ (-p)) = -((p - 1) * c ^ (-p))
    rw [hsk, power k hk]
    field_simp [(ha k hk).ne']
    ring
  · intro k hk _
    have hak := ha k hk
    have hle : s k ^ (-p) ≤ c ^ (-p) / a k := by
      rw [← power k hk]
      exact rpow_le_rpow_of_nonpos (core k hk) (le_max_right _ _) (by linarith)
    have hmul : a k * s k ^ (-p) ≤ c ^ (-p) := by
      calc a k * s k ^ (-p) ≤ a k * (c ^ (-p) / a k) := mul_le_mul_of_nonneg_left hle hak.le
        _ = c ^ (-p) := by field_simp
    have hp1 : 0 ≤ p - 1 := by linarith
    have := mul_le_mul_of_nonneg_left hmul hp1
    show -((p - 1) * c ^ (-p)) ≤ a k * ((1 - p) * s k ^ (-p))
    nlinarith [this]

/-- Proposition 1 (Hölder / thermodynamic length): with `c = h a^(1/p)` and
`x = h s`, the damage `∑ c^p x^(1-p)` of any protocol of duration `∑ x` is at
least `(∑ c)^p / (∑ x)^(p-1)`. -/
theorem holder_bound {ι : Type*} (S : Finset ι) (c x : ι → ℝ) {p : ℝ} (hp : 1 < p)
    (hc : ∀ k, 0 ≤ c k) (hx : ∀ k, 0 < x k) :
    (∑ k ∈ S, c k) ^ p ≤ (∑ k ∈ S, c k ^ p * x k ^ (1 - p)) * (∑ k ∈ S, x k) ^ (p - 1) := by
  have hp0 : 0 < p := by linarith
  have hf : ∀ k, 0 ≤ c k / x k := fun k => div_nonneg (hc k) (hx k).le
  have H := Real.inner_le_weight_mul_Lp_of_nonneg S hp.le x (fun k => c k / x k)
    (fun k => (hx k).le) hf
  have e1 : ∑ k ∈ S, x k * (c k / x k) = ∑ k ∈ S, c k :=
    sum_congr rfl fun k _ => by field_simp [(hx k).ne']
  have e2 : ∑ k ∈ S, x k * (c k / x k) ^ p = ∑ k ∈ S, c k ^ p * x k ^ (1 - p) :=
    sum_congr rfl fun k _ => by
      rw [div_rpow (hc k) (hx k).le, show (1 - p) = 1 + -p by ring, rpow_add (hx k), rpow_one,
        rpow_neg (hx k).le]
      field_simp
      ring
  simp only at H
  rw [e1, e2] at H
  set D := ∑ k ∈ S, c k ^ p * x k ^ (1 - p)
  set T := ∑ k ∈ S, x k
  have hD : 0 ≤ D := sum_nonneg fun k _ => mul_nonneg (rpow_nonneg (hc k) _) (rpow_nonneg (hx k).le _)
  have hT : 0 ≤ T := sum_nonneg fun k _ => (hx k).le
  have hL : 0 ≤ ∑ k ∈ S, c k := sum_nonneg fun k _ => hc k
  have raised := rpow_le_rpow hL H hp0.le
  rw [mul_rpow (rpow_nonneg hT _) (rpow_nonneg hD _), ← rpow_mul hT, ← rpow_mul hD,
    sub_mul, one_mul, inv_mul_cancel₀ hp0.ne', rpow_one] at raised
  linarith [raised, mul_comm D (T ^ (p - 1))]

/-- The bound is attained by `x = r c` (constant damage rate along the charge). -/
theorem holder_bound_attained {ι : Type*} (S : Finset ι) (c : ι → ℝ) {p r : ℝ} (hp : 1 < p)
    (hr : 0 < r) (hc : ∀ k, 0 < c k) :
    (∑ k ∈ S, c k ^ p * (r * c k) ^ (1 - p)) * (∑ k ∈ S, r * c k) ^ (p - 1) =
      (∑ k ∈ S, c k) ^ p := by
  have term : ∀ k ∈ S, c k ^ p * (r * c k) ^ (1 - p) = r ^ (1 - p) * c k := by
    intro k _
    rw [mul_rpow hr.le (hc k).le, mul_left_comm, ← rpow_add (hc k),
      show p + (1 - p) = 1 by ring, rpow_one]
  rw [sum_congr rfl term, ← mul_sum, ← mul_sum]
  set L := ∑ k ∈ S, c k
  have hL : 0 ≤ L := sum_nonneg fun k _ => (hc k).le
  rw [mul_rpow hr.le hL]
  have hrr : r ^ (1 - p) * r ^ (p - 1) = 1 := by
    rw [← rpow_add hr, show 1 - p + (p - 1) = 0 by ring, rpow_zero]
  have hLL : L * L ^ (p - 1) = L ^ p := by
    conv_rhs => rw [show p = 1 + (p - 1) by ring]
    rw [rpow_add' hL (by linarith), rpow_one]
  calc r ^ (1 - p) * L * (r ^ (p - 1) * L ^ (p - 1))
      = (r ^ (1 - p) * r ^ (p - 1)) * (L * L ^ (p - 1)) := by ring
    _ = L ^ p := by rw [hrr, hLL, one_mul]

end GeoCharge
