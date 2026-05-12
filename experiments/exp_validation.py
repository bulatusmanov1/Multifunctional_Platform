"""
Эксперимент 1: валидация алгоритмов формирования команд.

1.1 — Sanity check: жадная эвристика vs полный перебор.
1.3 — Аксиомы Шепли:
       (A) Эффективность: Σφ_e ≈ v(T)
       (B) Симметрия:     одинаковые навыки → одинаковые φ
       (C) Нулевой игрок: φ_e ≈ 0 для пустого профиля
"""
import os
import csv
import json
import random
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from team_algorithms import (
    coverage_pure, shapley_pure, team_score_pure,
    form_team_full, brute_force_best,
    generate_synthetic_dataset, generate_random_project,
)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def _save_csv(rows, name):
    path = os.path.join(RESULTS_DIR, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"  CSV → {path}")


# =========================================================
#  1.1  Sanity check
# =========================================================
def exp_sanity_check(n_trials=100, n_users=8, max_team=5):
    print(f"\n=== 1.1  Sanity check (greedy vs brute force) ===")
    print(f"trials={n_trials}, n_users={n_users}, max_team={max_team}")

    rows = []
    for trial in range(n_trials):
        cands, us, r, g, gmax = generate_synthetic_dataset(
            n_users=n_users, seed=1000 + trial)
        proj = generate_random_project(seed=2000 + trial)

        opt_t, opt_s = brute_force_best(cands, proj, us, r, g, gmax,
                                            max_team=max_team)
        gr_t = form_team_full(cands, proj, us, r, g, gmax,
                                 max_team=max_team)
        gr_s = team_score_pure(gr_t, proj, us, r, g, gmax)

        ratio = gr_s / opt_s if opt_s > 0 else 1.0
        rows.append({
            "trial": trial,
            "optimal_score": round(opt_s, 6),
            "greedy_score": round(gr_s, 6),
            "ratio": round(ratio, 6),
            "optimal_team_size": len(opt_t) if opt_t else 0,
            "greedy_team_size": len(gr_t),
        })

    ratios = [r["ratio"] for r in rows]
    summary = {
        "mean_ratio": statistics.mean(ratios),
        "median_ratio": statistics.median(ratios),
        "min_ratio": min(ratios),
        "stdev_ratio": statistics.pstdev(ratios),
        "share_above_0.95": sum(1 for x in ratios if x >= 0.95) / len(ratios),
        "share_above_0.99": sum(1 for x in ratios if x >= 0.99) / len(ratios),
        "share_optimal":    sum(1 for x in ratios if x >= 0.999) / len(ratios),
    }

    print(f"  Среднее SCORE_greedy / SCORE_opt:  {summary['mean_ratio']:.4f}")
    print(f"  Медиана:                          {summary['median_ratio']:.4f}")
    print(f"  Минимум:                          {summary['min_ratio']:.4f}")
    print(f"  Доля ratio ≥ 0.95:                {summary['share_above_0.95']:.1%}")
    print(f"  Доля ratio ≥ 0.99:                {summary['share_above_0.99']:.1%}")
    print(f"  Доля оптимальных решений:         {summary['share_optimal']:.1%}")

    _save_csv(rows, "exp_sanity_check.csv")

    plt.figure(figsize=(8, 5))
    plt.hist(ratios, bins=20, edgecolor="black", alpha=0.75)
    plt.axvline(0.95, color="red", linestyle="--", label="0.95")
    plt.axvline(summary["mean_ratio"], color="green", linestyle="-",
                  label=f"mean={summary['mean_ratio']:.3f}")
    plt.xlabel("SCORE_greedy / SCORE_optimum")
    plt.ylabel("Частота")
    plt.title(f"Sanity check ({n_trials} испытаний, "
              f"{n_users} кандидатов)")
    plt.legend()
    plt.tight_layout()
    fig = os.path.join(RESULTS_DIR, "exp_sanity_check.png")
    plt.savefig(fig, dpi=120)
    plt.close()
    print(f"  PNG → {fig}")
    return summary


# =========================================================
#  1.3.A  Аксиома эффективности
# =========================================================
def exp_shapley_efficiency(n_trials=50, n_users=15, max_team=8):
    print(f"\n=== 1.3.A  Эффективность Шепли (Σφ ≈ v(T)) ===")
    rows = []
    for trial in range(n_trials):
        cands, us, r, g, gmax = generate_synthetic_dataset(
            n_users=n_users, seed=3000 + trial)
        proj = generate_random_project(seed=4000 + trial)
        team = form_team_full(cands, proj, us, r, g, gmax,
                                  max_team=max_team)
        if len(team) > 10:
            team = team[:10]
        v_T = coverage_pure(team, proj, us)
        phi = shapley_pure(team, proj, us)
        sum_phi = sum(phi.values())
        dev = abs(sum_phi - v_T)
        rows.append({"trial": trial, "v_T": round(v_T, 6),
                       "sum_phi": round(sum_phi, 6),
                       "abs_deviation": round(dev, 9)})

    devs = [r["abs_deviation"] for r in rows]
    summary = {
        "mean_abs_deviation": statistics.mean(devs),
        "max_abs_deviation": max(devs),
        "all_below_1e-6": all(d < 1e-6 for d in devs),
    }
    print(f"  Среднее |Σφ - v(T)|: {summary['mean_abs_deviation']:.2e}")
    print(f"  Максимум:            {summary['max_abs_deviation']:.2e}")
    print(f"  Все < 1e-6:          {summary['all_below_1e-6']}")
    _save_csv(rows, "exp_shapley_efficiency.csv")
    return summary


# =========================================================
#  1.3.B  Аксиома симметрии
# =========================================================
def exp_shapley_symmetry(n_trials=30):
    print(f"\n=== 1.3.B  Симметрия Шепли ===")
    rows = []
    for trial in range(n_trials):
        rnd = random.Random(5000 + trial)
        # два КЛОНА (uid=0,1) с одинаковыми навыками
        clone_skills = {}
        for sid in rnd.sample(range(5), 4):
            cl = rnd.randint(40, 90)
            clone_skills[sid] = {"skill_id": sid, "claimed_level": cl,
                                    "verified_level": rnd.randint(0, cl)}
        user_skills = {0: dict(clone_skills), 1: dict(clone_skills)}
        # ещё 4 случайных
        for uid in range(2, 6):
            us = {}
            for sid in rnd.sample(range(5), rnd.randint(1, 4)):
                cl = rnd.randint(30, 90)
                us[sid] = {"skill_id": sid, "claimed_level": cl,
                            "verified_level": rnd.randint(0, cl)}
            user_skills[uid] = us
        proj = generate_random_project(n_skills_total=5, n_required=3,
                                            seed=6000 + trial)
        phi = shapley_pure(list(range(6)), proj, user_skills)
        diff = abs(phi[0] - phi[1])
        rows.append({"trial": trial,
                       "phi_clone_0": round(phi[0], 9),
                       "phi_clone_1": round(phi[1], 9),
                       "abs_diff": round(diff, 12)})

    diffs = [r["abs_diff"] for r in rows]
    summary = {
        "mean_abs_diff": statistics.mean(diffs),
        "max_abs_diff": max(diffs),
        "all_below_1e-9": all(d < 1e-9 for d in diffs),
    }
    print(f"  Среднее |φ_0 - φ_1|: {summary['mean_abs_diff']:.2e}")
    print(f"  Максимум:            {summary['max_abs_diff']:.2e}")
    print(f"  Все < 1e-9:          {summary['all_below_1e-9']}")
    _save_csv(rows, "exp_shapley_symmetry.csv")
    return summary


# =========================================================
#  1.3.C  Аксиома нулевого игрока
# =========================================================
def exp_shapley_null(n_trials=30):
    print(f"\n=== 1.3.C  Нулевой игрок ===")
    rows = []
    for trial in range(n_trials):
        cands, us, r, g, gmax = generate_synthetic_dataset(
            n_users=6, seed=7000 + trial)
        proj = generate_random_project(seed=8000 + trial)
        null_id = 999
        ext_us = dict(us)
        ext_us[null_id] = {}  # пустой профиль
        team = list(cands) + [null_id]
        phi = shapley_pure(team[:7], proj, ext_us)
        rows.append({"trial": trial,
                       "phi_null": round(phi.get(null_id, 0), 9)})

    phis = [r["phi_null"] for r in rows]
    summary = {
        "mean_phi_null": statistics.mean(phis),
        "max_abs_phi_null": max(abs(p) for p in phis),
        "all_below_1e-9": all(abs(p) < 1e-9 for p in phis),
    }
    print(f"  Среднее φ_null:    {summary['mean_phi_null']:.2e}")
    print(f"  Максимум |φ_null|: {summary['max_abs_phi_null']:.2e}")
    print(f"  Все ≈ 0 (<1e-9):   {summary['all_below_1e-9']}")
    _save_csv(rows, "exp_shapley_null.csv")
    return summary


# =========================================================
#  Основной запуск
# =========================================================
if __name__ == "__main__":
    summary = {
        "sanity_check": exp_sanity_check(),
        "shapley_efficiency": exp_shapley_efficiency(),
        "shapley_symmetry": exp_shapley_symmetry(),
        "shapley_null": exp_shapley_null(),
    }
    path = os.path.join(RESULTS_DIR, "exp_validation_summary.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("\n" + "=" * 60)
    print("ИТОГИ ВАЛИДАЦИИ")
    print("=" * 60)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nJSON-сводка → {path}")