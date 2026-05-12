"""
Эксперимент 2: сравнение полного метода (COV* + Shapley + локальная
оптимизация) с упрощёнными baseline-стратегиями.

Baselines:
  Random         — случайный выбор
  ByRating       — топ-N по рейтингу без учёта навыков
  GreedyCovOnly  — жадно по простому COV (без штрафа за неверифицир.)
  FullMethod     — полная процедура из диплома (COV* + локальная опт.)

Метрики:
  COV*    — содержательное покрытие
  SCORE   — итоговый балл
  size    — размер команды
  P(succ) — симулированная вероятность успеха проекта
"""
import os
import csv
import json
import math
import random
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from team_algorithms import (
    coverage_pure, team_score_pure, form_team_full,
    generate_synthetic_dataset, generate_random_project,
)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


# =========================================================
#  Baseline стратегии
# =========================================================
def baseline_random(candidates, *_args, max_team, seed=0, **_):
    rnd = random.Random(seed)
    return rnd.sample(candidates, min(max_team, len(candidates)))


def baseline_by_rating(candidates, _proj, _us, ratings,
                         _g, _gmax, max_team, **_):
    return sorted(candidates,
                  key=lambda x: -ratings.get(x, 0))[:max_team]


def baseline_greedy_cov_only(candidates, project_skills, user_skills,
                                 _ratings, _g, _gmax, max_team, **_):
    """COV без штрафа за неверифицир. часть."""
    def cov_simple(team):
        c = 0.0
        for ps in project_skills:
            cnt = sum(1 for uid in team
                       if user_skills.get(uid, {}).get(ps["skill_id"], {})
                       .get("claimed_level", 0) >= ps["required_level"])
            c += ps["weight"] * min(1.0,
                                       cnt / max(1, ps["required_count"]))
        return c
    team, avail = [], list(candidates)
    while len(team) < max_team and avail:
        best, best_v = None, -1
        for c in avail:
            v = cov_simple(team + [c])
            if v > best_v:
                best_v, best = v, c
        if best is None:
            break
        team.append(best)
        avail.remove(best)
        if cov_simple(team) >= 0.999:
            break
    return team


def baseline_full(candidates, project_skills, user_skills,
                    ratings, gammas, gamma_max, max_team, **_):
    return form_team_full(candidates, project_skills, user_skills,
                            ratings, gammas, gamma_max, max_team=max_team)


# =========================================================
#  Симуляция вероятности успеха
# =========================================================
def simulate_success(team, project_skills, user_skills, ratings):
    """p_success = sigmoid(a·COV* + b·R̄/10 - c)."""
    if not team:
        return 0.0
    cov = coverage_pure(team, project_skills, user_skills)
    avg_r = sum(ratings.get(uid, 0) for uid in team) / len(team)
    a, b, c = 4.0, 2.0, 4.0
    z = a * cov + b * (avg_r / 10.0) - c
    return 1.0 / (1.0 + math.exp(-z))


# =========================================================
#  Основной эксперимент
# =========================================================
def run(n_trials=50, n_users=20, max_team=6):
    print(f"\n=== 2  Сравнение с baseline-методами ===")
    print(f"trials={n_trials}, n_users={n_users}, max_team={max_team}")

    methods = [
        ("Random",        baseline_random),
        ("ByRating",      baseline_by_rating),
        ("GreedyCovOnly", baseline_greedy_cov_only),
        ("FullMethod",    baseline_full),
    ]
    rows = []

    for trial in range(n_trials):
        cands, us, r, g, gmax = generate_synthetic_dataset(
            n_users=n_users, seed=10000 + trial)
        proj = generate_random_project(seed=20000 + trial)

        for name, fn in methods:
            kw = {"seed": trial} if name == "Random" else {}
            team = fn(cands, proj, us, r, g, gmax,
                       max_team=max_team, **kw)
            cov_star = coverage_pure(team, proj, us)
            score = team_score_pure(team, proj, us, r, g, gmax)
            p_succ = simulate_success(team, proj, us, r)
            rows.append({
                "trial": trial, "method": name,
                "team_size": len(team),
                "COV_star": round(cov_star, 6),
                "SCORE": round(score, 6),
                "p_success": round(p_succ, 6),
            })

    summary = {}
    print()
    for name, _ in methods:
        rs = [r for r in rows if r["method"] == name]
        cov_m = statistics.mean(r["COV_star"] for r in rs)
        score_m = statistics.mean(r["SCORE"] for r in rs)
        size_m = statistics.mean(r["team_size"] for r in rs)
        succ_m = statistics.mean(r["p_success"] for r in rs)
        summary[name] = {
            "cov_star_mean": cov_m, "score_mean": score_m,
            "team_size_mean": size_m, "p_success_mean": succ_m,
        }
        print(f"  {name:14s} | COV*={cov_m:.3f} | SCORE={score_m:.3f}"
              f" | size={size_m:.2f} | P(succ)={succ_m:.3f}")

    # CSV
    csv_path = os.path.join(RESULTS_DIR, "exp_baseline.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"\n  CSV → {csv_path}")

    # Boxplot COV* и SCORE
    method_names = [m[0] for m in methods]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].boxplot([[r["COV_star"] for r in rows if r["method"] == n]
                       for n in method_names], labels=method_names)
    axes[0].set_title("COV*  по методам")
    axes[0].axhline(1.0, color="red", linestyle="--", alpha=0.4,
                      label="полное покрытие")
    axes[0].set_ylabel("COV*")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].boxplot([[r["SCORE"] for r in rows if r["method"] == n]
                       for n in method_names], labels=method_names)
    axes[1].set_title("SCORE по методам")
    axes[1].set_ylabel("SCORE")
    axes[1].grid(alpha=0.3)
    plt.tight_layout()
    fig_path = os.path.join(RESULTS_DIR, "exp_baseline_box.png")
    plt.savefig(fig_path, dpi=120)
    plt.close()
    print(f"  PNG → {fig_path}")

    # Bar plot
    fig, ax = plt.subplots(figsize=(10, 5))
    metrics = ["cov_star_mean", "score_mean", "p_success_mean"]
    labels = ["COV*", "SCORE", "P(success)"]
    x = list(range(len(method_names)))
    width = 0.25
    for i, (m, lbl) in enumerate(zip(metrics, labels)):
        vals = [summary[n][m] for n in method_names]
        ax.bar([xi + i * width for xi in x], vals, width, label=lbl)
    ax.set_xticks([xi + width for xi in x])
    ax.set_xticklabels(method_names)
    ax.set_ylabel("Среднее значение")
    ax.set_title("Сравнение методов формирования команды")
    ax.legend()
    ax.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    fig_path = os.path.join(RESULTS_DIR, "exp_baseline_bars.png")
    plt.savefig(fig_path, dpi=120)
    plt.close()
    print(f"  PNG → {fig_path}")

    json_path = os.path.join(RESULTS_DIR, "exp_baseline_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


if __name__ == "__main__":
    summary = run()
    print("\n" + "=" * 60)
    print("ИТОГИ СРАВНЕНИЯ")
    print("=" * 60)
    print(json.dumps(summary, indent=2, ensure_ascii=False))