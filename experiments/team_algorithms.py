"""
Чистые реализации алгоритмов формирования команд (без зависимости от БД)
для использования в экспериментах.
"""
import math
import random
from itertools import combinations


# =========================================================
#  Базовые формулы диплома
# =========================================================
def coverage_pure(team, project_skills, user_skills, lambda_=0.3):
    """COV*(T,p) — формулы (8)-(11)."""
    if not team or not project_skills:
        return 0.0
    cov = 0.0
    for ps in project_skills:
        sid = ps["skill_id"]
        rk = ps["required_level"]
        wk = ps["weight"]
        nk = max(1, ps["required_count"])
        members_with = []
        for uid in team:
            us = user_skills.get(uid, {})
            s = us.get(sid)
            if s and s["claimed_level"] >= rk:
                members_with.append(s)
        count_k = len(members_with)
        cov_k = min(1.0, count_k / nk)
        if count_k > 0:
            sum_c = sum(m["claimed_level"] for m in members_with)
            sum_u = sum(m["claimed_level"] - m["verified_level"]
                         for m in members_with)
            u_k = sum_u / sum_c if sum_c > 0 else 0
        else:
            u_k = 0
        cov += wk * cov_k * (1 - lambda_ * u_k)
    return cov


def shapley_pure(team, project_skills, user_skills,
                  lambda_=0.3, samples=None):
    """φ_e — формула (12). Точная для |T|≤10, иначе сэмплинг."""
    n = len(team)
    if n == 0:
        return {}
    values = {uid: 0.0 for uid in team}

    if samples is None and n <= 10:
        for e in team:
            others = [u for u in team if u != e]
            for k in range(len(others) + 1):
                w = (math.factorial(k) * math.factorial(n - 1 - k)
                     / math.factorial(n))
                for S in combinations(others, k):
                    v_with = coverage_pure(list(S) + [e], project_skills,
                                            user_skills, lambda_)
                    v_without = coverage_pure(list(S), project_skills,
                                                user_skills, lambda_)
                    values[e] += w * (v_with - v_without)
    else:
        iters = samples or 200
        rnd = random.Random(0)
        for _ in range(iters):
            perm = list(team)
            rnd.shuffle(perm)
            cur = []
            prev_v = 0.0
            for e in perm:
                cur.append(e)
                v = coverage_pure(cur, project_skills, user_skills, lambda_)
                values[e] += (v - prev_v) / iters
                prev_v = v
    return values


def team_score_pure(team, project_skills, user_skills,
                     ratings, gammas, gamma_max,
                     beta1=0.6, beta2=0.25, beta3=0.15, lambda_=0.3):
    """SCORE — формула (13)."""
    if not team:
        return 0.0
    cov = coverage_pure(team, project_skills, user_skills, lambda_)
    avg_r = sum(ratings.get(uid, 0) for uid in team) / len(team)
    avg_g = sum(gammas.get(uid, 0) for uid in team) / len(team)
    g_max = max(gamma_max, 1e-9)
    return beta1 * cov + beta2 * (avg_r / 10.0) + beta3 * (avg_g / g_max)


# =========================================================
#  Алгоритмы формирования
# =========================================================
def greedy_cover(candidates, project_skills, user_skills,
                  max_team, lambda_=0.3):
    team = []
    avail = list(candidates)
    while len(team) < max_team and avail:
        best, best_cov = None, -1
        for c in avail:
            cov = coverage_pure(team + [c], project_skills,
                                  user_skills, lambda_)
            if cov > best_cov:
                best_cov, best = cov, c
        if best is None:
            break
        team.append(best)
        avail.remove(best)
        if coverage_pure(team, project_skills, user_skills, lambda_) >= 0.999:
            break
    return team


def local_optimize(team, candidates, project_skills, user_skills,
                    ratings, gammas, gamma_max,
                    max_iters=200, lambda_=0.3):
    improved = list(team)
    for _ in range(max_iters):
        best_swap = None
        best_score = team_score_pure(improved, project_skills, user_skills,
                                       ratings, gammas, gamma_max,
                                       lambda_=lambda_)
        for member in improved:
            for cand in candidates:
                if cand in improved:
                    continue
                new_t = [c for c in improved if c != member] + [cand]
                s = team_score_pure(new_t, project_skills, user_skills,
                                      ratings, gammas, gamma_max,
                                      lambda_=lambda_)
                if s > best_score + 1e-9:
                    best_score = s
                    best_swap = (member, cand)
        if best_swap:
            improved.remove(best_swap[0])
            improved.append(best_swap[1])
        else:
            break
    return improved


def form_team_full(candidates, project_skills, user_skills,
                    ratings, gammas, gamma_max,
                    max_team, lambda_=0.3):
    base = greedy_cover(candidates, project_skills, user_skills,
                          max_team, lambda_)
    return local_optimize(base, candidates, project_skills, user_skills,
                            ratings, gammas, gamma_max, lambda_=lambda_)


def brute_force_best(candidates, project_skills, user_skills,
                       ratings, gammas, gamma_max, max_team):
    """Полный перебор — только для малых задач."""
    best, best_score = None, -1
    for size in range(1, min(max_team, len(candidates)) + 1):
        for team in combinations(candidates, size):
            s = team_score_pure(list(team), project_skills, user_skills,
                                  ratings, gammas, gamma_max)
            if s > best_score:
                best_score, best = s, list(team)
    return best, best_score


# =========================================================
#  Генератор синтетических данных
# =========================================================
def generate_synthetic_dataset(n_users=20, n_skills=8, seed=42):
    rnd = random.Random(seed)
    user_skills, ratings, gammas = {}, {}, {}
    for uid in range(n_users):
        uskills = {}
        owned = rnd.sample(range(n_skills), rnd.randint(2, n_skills))
        for sid in owned:
            claimed = rnd.randint(30, 95)
            verified = rnd.randint(0, claimed)
            uskills[sid] = {"skill_id": sid,
                              "claimed_level": claimed,
                              "verified_level": verified}
        user_skills[uid] = uskills
        ratings[uid] = round(rnd.uniform(5.0, 9.5), 2)
        gammas[uid] = rnd.uniform(0.0001, 0.001)
    gamma_max = max(gammas.values()) if gammas else 1.0
    return list(range(n_users)), user_skills, ratings, gammas, gamma_max


def generate_random_project(n_skills_total=8, n_required=3, seed=42):
    rnd = random.Random(seed)
    chosen = rnd.sample(range(n_skills_total),
                          min(n_required, n_skills_total))
    weights = [rnd.uniform(0.5, 1.0) for _ in chosen]
    s = sum(weights)
    return [{"skill_id": sid,
             "required_level": rnd.randint(40, 85),
             "weight": w / s,
             "required_count": rnd.randint(1, 2)}
            for sid, w in zip(chosen, weights)]