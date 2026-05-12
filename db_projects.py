"""
Модуль работы с проектами, навыками, задачами и алгоритмами формирования команд.
Опирается на формальную модель из диплома (формулы 1-15).
"""
import sqlite3
import random
import math
import json
from datetime import datetime, timedelta
from itertools import combinations

DB_PATH = "LK_project.db"

DELTA = 2.0       # базовый шаг
ALPHA = 3.0       # мультипликатор штрафа
THETA = 0.4       # порог переоценки
T_0 = 4           # базовый период (нед.)
EPS = 0.1

# Рейтинг (формула 7)
W_PEER = 0.4
W_MANAGER = 0.6
SELF_CONS_THRESHOLD = 10  # порог |C_k - r_k| для бонуса

# Формирование команды
LAMBDA = 0.3
BETA1, BETA2, BETA3 = 0.6, 0.25, 0.15


# =========================================================
#  Базовое подключение
# =========================================================
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# =========================================================
#  Инициализация таблиц
# =========================================================
def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        number TEXT,
        name TEXT NOT NULL,
        annotation TEXT,
        description TEXT,
        created_at TEXT,
        started_at TEXT,
        finished_at TEXT,
        status TEXT DEFAULT 'active',
        max_team_size INTEGER DEFAULT 8,
        budget_max REAL DEFAULT 0,
        creator_id INTEGER
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        category TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS project_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        skill_id INTEGER,
        required_level INTEGER,
        weight REAL DEFAULT 1.0,
        required_count INTEGER DEFAULT 1
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS user_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        skill_id INTEGER,
        claimed_level INTEGER DEFAULT 0,
        verified_level INTEGER DEFAULT 0,
        UNIQUE(user_id, skill_id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS project_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        user_id INTEGER,
        role TEXT,
        joined_at TEXT,
        left_at TEXT,
        exit_reason TEXT,
        status TEXT DEFAULT 'busy'
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        assignee_id INTEGER,
        creator_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'open',
        created_at TEXT,
        deadline TEXT,
        completed_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS task_comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER,
        user_id INTEGER,
        content TEXT,
        created_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        evaluator_id INTEGER,
        evaluated_id INTEGER,
        rating REAL,
        comment TEXT,
        eval_type TEXT DEFAULT 'peer',
        created_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS project_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER,
        user_id INTEGER,
        change_type TEXT,
        description TEXT,
        created_at TEXT
    )''')

    conn.commit()
    conn.close()


# =========================================================
#  Демо-данные при первом запуске
# =========================================================
DEFAULT_SKILLS = [
    ("Python", "Backend"), ("Flet", "UI"), ("Docker", "DevOps"),
    ("Kubernetes", "DevOps"), ("SQL", "Backend"), ("PostgreSQL", "Backend"),
    ("MongoDB", "Backend"), ("JavaScript", "Frontend"), ("TypeScript", "Frontend"),
    ("React", "Frontend"), ("Node.js", "Backend"),
    ("Machine Learning", "ML"), ("Deep Learning", "ML"), ("NLP", "ML"),
    ("Linux", "DevOps"), ("Git", "Tools"), ("CI/CD", "DevOps"),
    ("AWS", "Cloud"), ("FastAPI", "Backend"), ("Django", "Backend"),
    ("Pandas", "Data"), ("Project Management", "Management"),
    ("Agile", "Management"), ("REST API", "Backend"),
]


def seed_if_empty():
    conn = get_conn()
    c = conn.cursor()

    # Скиллы
    if c.execute("SELECT COUNT(*) FROM skills").fetchone()[0] == 0:
        for n, cat in DEFAULT_SKILLS:
            c.execute("INSERT INTO skills (name, category) VALUES (?, ?)", (n, cat))

    # Если проекты уже есть — выходим
    if c.execute("SELECT COUNT(*) FROM projects").fetchone()[0] > 0:
        conn.commit()
        conn.close()
        return

    # Берём всех пользователей
    users = c.execute("SELECT id, first_name, last_name FROM users").fetchall()
    if not users:
        conn.commit()
        conn.close()
        return

    # Назначаем случайные навыки пользователям
    skill_ids = [r["id"] for r in c.execute("SELECT id FROM skills").fetchall()]
    rnd = random.Random(42)
    for u in users:
        chosen = rnd.sample(skill_ids, min(6, len(skill_ids)))
        for sid in chosen:
            claimed = rnd.randint(35, 95)
            verified = rnd.randint(0, claimed)
            c.execute(
                "INSERT OR IGNORE INTO user_skills "
                "(user_id, skill_id, claimed_level, verified_level) "
                "VALUES (?, ?, ?, ?)",
                (u["id"], sid, claimed, verified),
            )

    # Демо-проекты
    demo = [
        ("Платформа аналитики KPI",
         "Разработка дашборда KPI для C-уровня с realtime-обновлениями.",
         "active", 30, 5),
        ("Семантический поиск по документам",
         "Конвейер OCR+SBERT с индексацией в Qdrant и REST API.",
         "active", 60, 4),
        ("Корпоративный мессенджер v2",
         "Редизайн UI и переход на WebSocket-транспорт.",
         "completed", 180, 6),
        ("Модуль управления компетенциями",
         "Реализация матрицы компетенций с динамикой по проектам.",
         "active", 45, 5),
    ]
    today = datetime.now()
    for i, (name, ann, status, days_ago, team_size) in enumerate(demo, start=1):
        started = today - timedelta(days=days_ago)
        finished = (today - timedelta(days=days_ago - 60)).isoformat() \
            if status == "completed" else None
        c.execute(
            "INSERT INTO projects "
            "(number, name, annotation, description, created_at, started_at, "
            "finished_at, status, max_team_size, budget_max, creator_id) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (f"PRJ-{1000+i}", name, ann, ann + " Подробное описание задач.",
             started.isoformat(), started.isoformat(), finished, status,
             team_size, 1_500_000, users[0]["id"]),
        )
        pid = c.lastrowid

        # Требования по навыкам
        proj_skills = rnd.sample(skill_ids, 4)
        weights = [rnd.uniform(0.5, 1.0) for _ in proj_skills]
        wsum = sum(weights)
        for sid, w in zip(proj_skills, weights):
            c.execute(
                "INSERT INTO project_skills "
                "(project_id, skill_id, required_level, weight, required_count) "
                "VALUES (?, ?, ?, ?, ?)",
                (pid, sid, rnd.randint(40, 85), w / wsum, rnd.randint(1, 2)),
            )

        # Участники
        members_pool = rnd.sample(users, min(team_size, len(users)))
        roles = ["Lead", "Backend", "Frontend", "DevOps", "Analyst",
                 "QA", "Designer", "Manager"]
        for j, m in enumerate(members_pool):
            c.execute(
                "INSERT INTO project_members "
                "(project_id, user_id, role, joined_at, status) "
                "VALUES (?, ?, ?, ?, ?)",
                (pid, m["id"], rnd.choice(roles), started.isoformat(),
                 rnd.choice(["busy", "free"])),
            )

        # Задачи
        for k in range(rnd.randint(3, 6)):
            assignee = rnd.choice(members_pool)
            c.execute(
                "INSERT INTO tasks "
                "(project_id, assignee_id, creator_id, title, description, "
                "status, created_at, deadline) VALUES (?,?,?,?,?,?,?,?)",
                (pid, assignee["id"], users[0]["id"],
                 f"Задача #{k+1} проекта {name}",
                 "Подробное описание задачи и ожидаемого результата.",
                 rnd.choice(["open", "in_progress", "done"]),
                 (started + timedelta(days=k*5)).isoformat(),
                 (started + timedelta(days=k*5+14)).isoformat()),
            )
            tid = c.lastrowid
            for _ in range(rnd.randint(0, 3)):
                commenter = rnd.choice(members_pool)
                c.execute(
                    "INSERT INTO task_comments "
                    "(task_id, user_id, content, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (tid, commenter["id"],
                     "Комментарий с уточнением деталей реализации.",
                     datetime.now().isoformat()),
                )

        # История
        c.execute(
            "INSERT INTO project_history "
            "(project_id, user_id, change_type, description, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (pid, users[0]["id"], "create", "Проект создан",
             started.isoformat()),
        )

        # Несколько оценок
        for evaluated in members_pool[:2]:
            for evaluator in members_pool[:3]:
                if evaluator["id"] == evaluated["id"]:
                    continue
                c.execute(
                    "INSERT INTO evaluations "
                    "(project_id, evaluator_id, evaluated_id, rating, "
                    "eval_type, created_at) VALUES (?,?,?,?,?,?)",
                    (pid, evaluator["id"], evaluated["id"],
                     round(rnd.uniform(6.0, 9.5), 2), "peer",
                     datetime.now().isoformat()),
                )

    conn.commit()
    conn.close()


# =========================================================
#  CRUD
# =========================================================
def get_user_projects(user_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT DISTINCT p.* FROM projects p
        JOIN project_members pm ON pm.project_id = p.id
        WHERE pm.user_id = ?
        ORDER BY p.created_at DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_projects():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM projects ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_project(project_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_project_skills(project_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT ps.*, s.name AS skill_name
        FROM project_skills ps
        JOIN skills s ON s.id = ps.skill_id
        WHERE ps.project_id = ?
    ''', (project_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_project_members(project_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT pm.*, u.first_name, u.last_name, u.department
        FROM project_members pm
        JOIN users u ON u.id = pm.user_id
        WHERE pm.project_id = ?
        ORDER BY pm.joined_at
    ''', (project_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_tasks_in_project(project_id, user_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT * FROM tasks
        WHERE project_id = ? AND assignee_id = ?
        ORDER BY created_at DESC
    ''', (project_id, user_id)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_task_comments(task_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT tc.*, u.first_name, u.last_name FROM task_comments tc
        JOIN users u ON u.id = tc.user_id
        WHERE tc.task_id = ?
        ORDER BY tc.created_at
    ''', (task_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_task_comment(task_id, user_id, content):
    conn = get_conn()
    conn.execute(
        "INSERT INTO task_comments (task_id, user_id, content, created_at) "
        "VALUES (?, ?, ?, ?)",
        (task_id, user_id, content, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_project_history(project_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT ph.*, u.first_name, u.last_name FROM project_history ph
        LEFT JOIN users u ON u.id = ph.user_id
        WHERE ph.project_id = ?
        ORDER BY ph.created_at DESC
    ''', (project_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def log_history(project_id, user_id, change_type, description):
    conn = get_conn()
    conn.execute(
        "INSERT INTO project_history "
        "(project_id, user_id, change_type, description, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (project_id, user_id, change_type, description,
         datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def add_member(project_id, user_id, role, current_user_id):
    conn = get_conn()
    exists = conn.execute(
        "SELECT id FROM project_members WHERE project_id=? AND user_id=? "
        "AND left_at IS NULL",
        (project_id, user_id)
    ).fetchone()
    if exists:
        conn.close()
        return False
    conn.execute(
        "INSERT INTO project_members "
        "(project_id, user_id, role, joined_at, status) "
        "VALUES (?, ?, ?, ?, 'busy')",
        (project_id, user_id, role, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    log_history(project_id, current_user_id, "add_member",
                f"Добавлен участник: user_id={user_id}, роль={role}")
    return True


def remove_member(project_id, user_id, current_user_id, reason="Удалён"):
    conn = get_conn()
    conn.execute(
        "UPDATE project_members SET left_at=?, exit_reason=? "
        "WHERE project_id=? AND user_id=? AND left_at IS NULL",
        (datetime.now().isoformat(), reason, project_id, user_id)
    )
    conn.commit()
    conn.close()
    log_history(project_id, current_user_id, "remove_member",
                f"Удалён участник: user_id={user_id}, причина={reason}")


def add_evaluation(project_id, evaluator_id, evaluated_id, rating,
                    comment="", eval_type="peer"):
    conn = get_conn()
    conn.execute(
        "INSERT INTO evaluations "
        "(project_id, evaluator_id, evaluated_id, rating, comment, "
        "eval_type, created_at) VALUES (?,?,?,?,?,?,?)",
        (project_id, evaluator_id, evaluated_id, rating, comment,
         eval_type, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def create_project(name, annotation, description, max_team, budget,
                    creator_id, skills_specs):
    """skills_specs: list of dicts {skill_id, required_level, weight, required_count}"""
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.now().isoformat()
    # Номер проекта
    cnt = cur.execute("SELECT COUNT(*) FROM projects").fetchone()[0] + 1
    number = f"PRJ-{1000 + cnt}"
    cur.execute(
        "INSERT INTO projects "
        "(number, name, annotation, description, created_at, started_at, "
        "status, max_team_size, budget_max, creator_id) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (number, name, annotation, description, now, now,
         "active", max_team, budget, creator_id),
    )
    pid = cur.lastrowid
    for sp in skills_specs:
        cur.execute(
            "INSERT INTO project_skills "
            "(project_id, skill_id, required_level, weight, required_count) "
            "VALUES (?,?,?,?,?)",
            (pid, sp["skill_id"], sp["required_level"],
             sp["weight"], sp["required_count"]),
        )
    cur.execute(
        "INSERT INTO project_history "
        "(project_id, user_id, change_type, description, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (pid, creator_id, "create", f"Проект «{name}» создан", now),
    )
    conn.commit()
    conn.close()
    return pid


def update_project(project_id, name, annotation, description,
                    max_team, budget, current_user_id):
    conn = get_conn()
    conn.execute(
        "UPDATE projects SET name=?, annotation=?, description=?, "
        "max_team_size=?, budget_max=? WHERE id=?",
        (name, annotation, description, max_team, budget, project_id),
    )
    conn.commit()
    conn.close()
    log_history(project_id, current_user_id, "edit",
                f"Параметры проекта обновлены")


def create_task_in_project(project_id, assignee_id, creator_id,
                            title, description, deadline):
    conn = get_conn()
    conn.execute(
        "INSERT INTO tasks "
        "(project_id, assignee_id, creator_id, title, description, "
        "status, created_at, deadline) VALUES (?,?,?,?,?,?,?,?)",
        (project_id, assignee_id, creator_id, title, description,
         "open", datetime.now().isoformat(), deadline),
    )
    conn.commit()
    conn.close()
    log_history(project_id, creator_id, "task_create",
                f"Опубликована задача «{title}»")


def get_all_skills():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM skills ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_skills(user_id):
    conn = get_conn()
    rows = conn.execute('''
        SELECT us.*, s.name AS skill_name FROM user_skills us
        JOIN skills s ON s.id = us.skill_id
        WHERE us.user_id = ?
    ''', (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =========================================================
#  Зарплата (ЗАГЛУШКА — детерминированный random)
# =========================================================
def get_user_salary(user_id):
    """ЗАГЛУШКА. Заменить на поле в users или отдельную таблицу.
    Детерминированный random привязан к user_id."""
    rnd = random.Random(f"salary_{user_id}")
    return rnd.randint(60_000, 250_000)


# =========================================================
#  Стоимостная эффективность γ (формулы 8-9 диплома)
# =========================================================
def verified_breadth(user_id):
    """B(e) — средний верифицированный уровень по S+(e) (формула 8)."""
    skills = get_user_skills(user_id)
    nonzero = [s for s in skills if s["claimed_level"] > 0]
    if not nonzero:
        return 0.0
    return sum(s["verified_level"] for s in nonzero) / len(nonzero)


def gamma(user_id):
    """γ(e) = B(e)/sal(e) — формула (9)."""
    sal = get_user_salary(user_id)
    if sal <= 0:
        return 0.0
    return verified_breadth(user_id) / sal


def gamma_max_company():
    """Максимум γ по всей компании — для нормировки в SCORE."""
    users = get_all_users_brief()
    g = max((gamma(u["id"]) for u in users), default=0.0)
    return g if g > 0 else 1e-9


# =========================================================
#  Рейтинг R(e) — формула (7) диплома
# =========================================================
def peer_rating(user_id):
    """R_p(e) — пиринговый рейтинг."""
    conn = get_conn()
    row = conn.execute(
        "SELECT AVG(rating) AS r FROM evaluations "
        "WHERE evaluated_id = ? AND eval_type = 'peer'",
        (user_id,)
    ).fetchone()
    conn.close()
    return float(row["r"]) if row and row["r"] is not None else 7.0


def manager_rating(user_id):
    """R_m(e) — рейтинг от руководителей."""
    conn = get_conn()
    row = conn.execute(
        "SELECT AVG(rating) AS r FROM evaluations "
        "WHERE evaluated_id = ? AND eval_type = 'manager'",
        (user_id,)
    ).fetchone()
    conn.close()
    return float(row["r"]) if row and row["r"] is not None else 7.0


def self_consistency_bonus(user_id):
    """w_s(e) ∈ {0, 0.5} — бонус самосогласованности.
    +0.5 если среднее |C_k(e) - r_k(p)| ≤ 10 по навыкам в проектах."""
    conn = get_conn()
    rows = conn.execute('''
        SELECT us.claimed_level AS C_k, ps.required_level AS r_k
        FROM project_members pm
        JOIN projects p ON p.id = pm.project_id
        JOIN project_skills ps ON ps.project_id = p.id
        JOIN user_skills us
          ON us.user_id = pm.user_id AND us.skill_id = ps.skill_id
        WHERE pm.user_id = ?
    ''', (user_id,)).fetchall()
    conn.close()
    if not rows:
        return 0.0
    diffs = [abs(r["C_k"] - r["r_k"]) for r in rows]
    return 0.5 if (sum(diffs) / len(diffs)) <= SELF_CONS_THRESHOLD else 0.0


def aggregate_rating(user_id):
    """R(e) — формула (7): min(10, w_p·R_p + w_m·R_m + w_s)."""
    return min(10.0,
               W_PEER * peer_rating(user_id) +
               W_MANAGER * manager_rating(user_id) +
               self_consistency_bonus(user_id))


# Backward-compat alias (используется в старом коде)
def get_user_avg_rating(user_id):
    return aggregate_rating(user_id)


def get_all_users_brief():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, first_name, last_name, department, access_level "
        "FROM users"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_brief(user_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# =========================================================
#  Алгоритмы (раздел VI диплома)
# =========================================================
def _user_skills_dict(user_id):
    return {s["skill_id"]: s for s in get_user_skills(user_id)}


def coverage(team_user_ids, project_skills_data, lambda_=0.3,
              user_skills_cache=None):
    """COV*(T,p) - формулы (8)-(10) диплома."""
    if not team_user_ids or not project_skills_data:
        return 0.0
    cache = user_skills_cache or {}
    cov = 0.0
    for ps in project_skills_data:
        sid = ps["skill_id"]
        rk = ps["required_level"]
        wk = ps["weight"]
        nk = max(1, ps["required_count"])
        members_with_skill = []
        for uid in team_user_ids:
            us = cache.setdefault(uid, _user_skills_dict(uid))
            if sid in us and us[sid]["claimed_level"] >= rk:
                members_with_skill.append(us[sid])
        count_k = len(members_with_skill)
        cov_k = min(1.0, count_k / nk)

        # u_k - доля неверифицированной части
        if count_k > 0:
            sum_c = sum(m["claimed_level"] for m in members_with_skill)
            sum_u = sum(m["claimed_level"] - m["verified_level"]
                        for m in members_with_skill)
            u_k = sum_u / sum_c if sum_c > 0 else 0
        else:
            u_k = 0
        cov += wk * cov_k * (1 - lambda_ * u_k)
    return cov


def shapley_values(team, project_skills_data, lambda_=0.3):
    """φ_e для команды (формула 12). Точная для |T|<=10, иначе сэмпл."""
    n = len(team)
    if n == 0:
        return {}
    cache = {uid: _user_skills_dict(uid) for uid in team}
    values = {uid: 0.0 for uid in team}

    if n <= 10:
        # Точный перебор
        for e in team:
            others = [u for u in team if u != e]
            for k in range(len(others) + 1):
                weight = (math.factorial(k) * math.factorial(n - 1 - k)
                          / math.factorial(n))
                for S in combinations(others, k):
                    v_with = coverage(list(S) + [e], project_skills_data,
                                      lambda_, cache)
                    v_without = coverage(list(S), project_skills_data,
                                          lambda_, cache)
                    values[e] += weight * (v_with - v_without)
    else:
        # Сэмплирующая аппроксимация Castro et al. (b18)
        ITERS = 200
        rnd = random.Random(0)
        for _ in range(ITERS):
            perm = team[:]
            rnd.shuffle(perm)
            cur = []
            prev_v = 0.0
            for e in perm:
                cur.append(e)
                v = coverage(cur, project_skills_data, lambda_, cache)
                values[e] += (v - prev_v) / ITERS
                prev_v = v
    return values


def team_score(team_user_ids, project_skills_data,
               beta1=BETA1, beta2=BETA2, beta3=BETA3,
               lambda_=LAMBDA, gamma_max=None):
    """SCORE(T,p) — формула (13) диплома, теперь корректно."""
    if not team_user_ids:
        return 0.0
    cov = coverage(team_user_ids, project_skills_data, lambda_)
    ratings = [aggregate_rating(uid) for uid in team_user_ids]
    avg_r = sum(ratings) / len(ratings)
    gammas = [gamma(uid) for uid in team_user_ids]
    avg_g = sum(gammas) / len(gammas)
    g_max = gamma_max if gamma_max is not None else gamma_max_company()
    g_max = max(g_max, 1e-9)
    return beta1 * cov + beta2 * (avg_r / 10.0) + beta3 * (avg_g / g_max)


def form_team_greedy(project_id, max_team=None, algorithm="greedy_local"):
    """
    Формирование команды (раздел VI диплома). Возвращает топ-3 кандидата.
    algorithm: 'greedy', 'greedy_local', 'max_shapley', 'cost_effective'
    """
    project = get_project(project_id)
    if not project:
        return []
    project_skills_data = get_project_skills(project_id)
    if not project_skills_data:
        return []

    max_team = max_team or project["max_team_size"] or 8
    candidates = [u["id"] for u in get_all_users_brief()]

    # Кэш навыков
    cache = {uid: _user_skills_dict(uid) for uid in candidates}

    def score(team):
        return team_score(team, project_skills_data)

    teams = []

    # === Жадное покрытие ===
    def greedy_cover():
        team = []
        avail = list(candidates)
        while len(team) < max_team and avail:
            best, best_cov = None, -1
            for c in avail:
                t = team + [c]
                cov = coverage(t, project_skills_data,
                                user_skills_cache=cache)
                if cov > best_cov:
                    best_cov, best = cov, c
            if best is None:
                break
            team.append(best)
            avail.remove(best)
            if coverage(team, project_skills_data,
                         user_skills_cache=cache) >= 0.999:
                break
        return team

    base = greedy_cover()
    teams.append(("Жадное покрытие", base[:]))

    # === + локальная оптимизация ===
    if algorithm in ("greedy_local", "max_shapley", "cost_effective"):
        improved = base[:]
        for _ in range(50):
            best_swap = None
            best_score = score(improved)
            for member in improved:
                for cand in candidates:
                    if cand in improved:
                        continue
                    new_t = [c for c in improved if c != member] + [cand]
                    s = score(new_t)
                    if s > best_score + 1e-6:
                        best_score = s
                        best_swap = (member, cand)
            if best_swap:
                improved.remove(best_swap[0])
                improved.append(best_swap[1])
            else:
                break
        teams.append(("Жадное + лок. оптимизация", improved))

    # === По Шепли ===
    if algorithm == "max_shapley":
        # Сортируем кандидатов по их вкладу при добавлении к стартовой команде
        team = []
        avail = list(candidates)
        while len(team) < max_team and avail:
            scored = []
            for c in avail:
                t = team + [c]
                phi = shapley_values(t, project_skills_data)
                scored.append((c, phi.get(c, 0)))
            scored.sort(key=lambda x: -x[1])
            team.append(scored[0][0])
            avail.remove(scored[0][0])
            if coverage(team, project_skills_data,
                         user_skills_cache=cache) >= 0.999:
                break
        teams.append(("Максимизация Шепли", team))

    # === По стоимости ===
    if algorithm == "cost_effective":
        # Среди покрывающих максимизируем средний γ
        avail = sorted(candidates,
                       key=lambda uid: -sum(
                           cache[uid][s]["verified_level"]
                           for s in cache[uid]
                       ) / max(1, len(cache[uid])))
        team = []
        for c in avail[:max_team]:
            team.append(c)
            if coverage(team, project_skills_data,
                         user_skills_cache=cache) >= 0.999:
                break
        teams.append(("Стоимостная эффективность", team))

    # Сортируем по SCORE и возвращаем топ-3
    enriched = []
    for name, t in teams:
        if not t:
            continue
        s = score(t)
        c = coverage(t, project_skills_data, user_skills_cache=cache)
        phi = shapley_values(t, project_skills_data)
        enriched.append({"algorithm": name, "team": t, "score": s,
                          "coverage": c, "shapley": phi})
    enriched.sort(key=lambda x: -x["score"])
    return enriched[:3]


def project_similarity(project_id, top_k=5):
    """Косинус по векторам требований проектов (упрощение формулы 15)."""
    cur = get_project_skills(project_id)
    if not cur:
        return []
    cur_vec = {s["skill_id"]: s["required_level"] * s["weight"] for s in cur}

    def cos(v1, v2):
        keys = set(v1) | set(v2)
        a = sum(v1.get(k, 0) * v2.get(k, 0) for k in keys)
        n1 = math.sqrt(sum(x*x for x in v1.values()))
        n2 = math.sqrt(sum(x*x for x in v2.values()))
        return a / (n1 * n2) if n1 and n2 else 0

    sims = []
    for p in get_all_projects():
        if p["id"] == project_id:
            continue
        ps = get_project_skills(p["id"])
        v = {s["skill_id"]: s["required_level"] * s["weight"] for s in ps}
        sims.append((p, cos(cur_vec, v)))
    sims.sort(key=lambda x: -x[1])
    return sims[:top_k]

# =========================================================
#  Динамика навыков (формулы 4-7 диплома)
# =========================================================
def _project_difficulty_sigma(project_skills_data):
    """σ(p) — формула (5)."""
    if not project_skills_data:
        return 0.0
    return sum(ps["required_level"] for ps in project_skills_data) / \
           (len(project_skills_data) * 100.0)


def _project_duration_tau(weeks):
    """τ(p) — формула (6)."""
    if weeks <= 0:
        return EPS
    return min(2.0, max(EPS, 1.0 + math.log(weeks / T_0, T_0)))


def _upsert_user_skill(user_id, skill_id, claimed, verified):
    conn = get_conn()
    cur = conn.cursor()
    existing = cur.execute(
        "SELECT id FROM user_skills WHERE user_id = ? AND skill_id = ?",
        (user_id, skill_id)
    ).fetchone()
    if existing:
        cur.execute(
            "UPDATE user_skills SET claimed_level=?, verified_level=? "
            "WHERE id=?",
            (int(claimed), int(verified), existing["id"]))
    else:
        cur.execute(
            "INSERT INTO user_skills "
            "(user_id, skill_id, claimed_level, verified_level) "
            "VALUES (?, ?, ?, ?)",
            (user_id, skill_id, int(claimed), int(verified)))
    conn.commit()
    conn.close()


def update_skills_after_project(project_id, success, current_user_id):
    """Обновление V_k и C_k всех активных участников по формулам (4)-(7)."""
    project = get_project(project_id)
    psd = get_project_skills(project_id)
    if not project or not psd:
        return

    # Длительность проекта в неделях
    try:
        t_start = datetime.fromisoformat(project["started_at"])
        weeks = max(0.5, (datetime.now() - t_start).days / 7.0)
    except Exception:
        weeks = float(T_0)

    sigma = _project_difficulty_sigma(psd)
    tau = _project_duration_tau(weeks)
    base = DELTA * sigma * tau

    members = get_project_members(project_id)
    active = [m for m in members if not m["left_at"]]

    for m in active:
        us_dict = _user_skills_dict(m["user_id"])
        for ps in psd:
            sid = ps["skill_id"]
            r_k = ps["required_level"]
            if sid in us_dict:
                C_k = us_dict[sid]["claimed_level"]
                V_k = us_dict[sid]["verified_level"]
            else:
                C_k = V_k = 0
            U_k = max(0, C_k - V_k)

            if success:
                # Формулы (4)-(5)
                sgn = 1 if r_k > V_k else (-1 if r_k < V_k else 0)
                C_new = max(V_k, C_k + base * sgn)
                V_new = max(V_k, r_k)
            else:
                # Случай 3 (формула 7) — переоценка
                if U_k > THETA * max(C_k, 1) and r_k > V_k:
                    C_new = max(V_k, C_k - ALPHA * base)
                else:
                    # Случай 2 (формула 6)
                    C_new = max(V_k, C_k - base)
                V_new = V_k

            _upsert_user_skill(m["user_id"], sid,
                                round(C_new), round(V_new))

    log_history(project_id, current_user_id, "skills_update",
                f"Навыки обновлены: success={success}, "
                f"σ={sigma:.3f}, τ={tau:.3f}, base={base:.3f}")


def close_project(project_id, success, current_user_id):
    """Закрыть проект и применить формулы динамики навыков."""
    conn = get_conn()
    status = "completed" if success else "failed"
    conn.execute(
        "UPDATE projects SET status=?, finished_at=? WHERE id=?",
        (status, datetime.now().isoformat(), project_id)
    )
    conn.commit()
    conn.close()
    update_skills_after_project(project_id, success, current_user_id)
    log_history(project_id, current_user_id, "close",
                f"Проект закрыт: {'успех' if success else 'провал'}")