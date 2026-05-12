import flet as ft
from datetime import datetime

import db_projects as dbp


def fmt_date(s):
    if not s:
        return "—"
    try:
        return datetime.fromisoformat(s).strftime("%d.%m.%Y")
    except Exception:
        return str(s)[:10]


# =========================================================
#  Корневая вьюшка маршрута /dashboard/projects
# =========================================================
class ProjectsView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True
        self.spacing = 12

        dbp.init_db()
        dbp.seed_if_empty()

        user = self.page.client_storage.get("user")
        self.user_id = user[0] if user else 0
        self.role = user[9] if user else "user"
        self.is_master = self.role in ("admin", "master")

        # «Стек страниц» — внутренняя навигация
        self.stack_state = "tabs"  # tabs | project | colleague
        self.current_project_id = None
        self.current_user_id = None
        self.current_tab_idx = 0

        self.body = ft.Container(expand=True)
        self._build_root()

    # -------- основной шаблон --------
    def _build_root(self):
        self.controls.clear()
        self.controls.append(self.body)
        self._render()

    def _render(self):
        if self.stack_state == "tabs":
            self.body.content = self._build_tabs_page()
        elif self.stack_state == "project":
            self.body.content = ProjectDetailView(
                page=self.page,
                project_id=self.current_project_id,
                on_back=self._back_to_tabs,
                on_open_user=self._open_colleague,
            )
        elif self.stack_state == "colleague":
            self.body.content = ColleagueProfileView(
                page=self.page,
                user_id=self.current_user_id,
                on_back=self._back_to_previous,
            )
        try:
            self.update()
        except Exception:
            pass

    def _back_to_tabs(self):
        self.stack_state = "tabs"
        self._render()

    def _open_project(self, project_id):
        self.previous_state = self.stack_state
        self.current_project_id = project_id
        self.stack_state = "project"
        self._render()

    def _open_colleague(self, user_id, prev="tabs"):
        self.previous_state = prev
        self.previous_project_id = self.current_project_id
        self.current_user_id = user_id
        self.stack_state = "colleague"
        self._render()

    def _back_to_previous(self):
        if getattr(self, "previous_state", "tabs") == "project":
            self.stack_state = "project"
            self.current_project_id = self.previous_project_id
        else:
            self.stack_state = "tabs"
        self._render()

    # -------- страница с тремя плашками --------
    def _build_tabs_page(self):
        tabs = [
            ft.Tab(text="Мои проекты",
                    icon=ft.icons.FOLDER_OPEN,
                    content=ft.Container(self._my_projects_tab(), padding=10)),
        ]
        if self.is_master:
            tabs.append(
                ft.Tab(text="Все проекты",
                        icon=ft.icons.LAYERS_OUTLINED,
                        content=ft.Container(
                            self._all_projects_tab(), padding=10))
            )
        tabs.append(
            ft.Tab(text="Биржа",
                    icon=ft.icons.PEOPLE_OUTLINE,
                    content=ft.Container(
                        ExchangeTab(self.page, self._open_colleague),
                        padding=10)),
        )

        header_actions = []
        if self.is_master:
            header_actions.append(
                ft.FilledButton(
                    "Создать проект",
                    icon=ft.icons.ADD,
                    on_click=self._open_create_project_dialog,
                )
            )

        return ft.Column(
            expand=True, spacing=10,
            controls=[
                ft.Row([ft.Text("Проекты", size=22,
                                 weight=ft.FontWeight.BOLD),
                         ft.Container(expand=True),
                         *header_actions]),
                ft.Tabs(
                    selected_index=self.current_tab_idx,
                    animation_duration=200,
                    tabs=tabs,
                    expand=True,
                    on_change=lambda e: setattr(
                        self, "current_tab_idx", e.control.selected_index),
                ),
            ],
        )

    # -------- мои проекты --------
    def _my_projects_tab(self):
        projects = dbp.get_user_projects(self.user_id)
        if not projects:
            return ft.Column([
                ft.Container(height=20),
                ft.Text("Вы пока не участвуете в проектах",
                        color=ft.colors.OUTLINE,
                        text_align=ft.TextAlign.CENTER),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        cards = [self._project_card(p) for p in projects]
        return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True,
                          spacing=8, controls=cards)

    # -------- все проекты (master+) --------
    def _all_projects_tab(self):
        projects = dbp.get_all_projects()
        if not projects:
            return ft.Text("В компании пока нет проектов")
        return ft.Column(
            scroll=ft.ScrollMode.AUTO, expand=True, spacing=8,
            controls=[self._project_card(p) for p in projects],
        )

    def _project_card(self, p):
        status_color = {
            "active": ft.colors.GREEN,
            "completed": ft.colors.BLUE,
            "failed": ft.colors.RED,
            "on_hold": ft.colors.ORANGE,
        }.get(p["status"], ft.colors.GREY)
        status_text = {
            "active": "Активен",
            "completed": "Завершён",
            "failed": "Провален",
            "on_hold": "Приостановлен",
        }.get(p["status"], p["status"])

        return ft.Container(
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=10,
            padding=ft.Padding(14, 12, 14, 12),
            ink=True,
            on_click=lambda e, pid=p["id"]: self._open_project(pid),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row([
                        ft.Text(p["name"], weight=ft.FontWeight.BOLD,
                                 size=16),
                        ft.Container(expand=True),
                        ft.Container(
                            bgcolor=ft.colors.with_opacity(0.18, status_color),
                            border_radius=6,
                            padding=ft.Padding(8, 2, 8, 2),
                            content=ft.Text(status_text, size=11,
                                             color=status_color,
                                             weight=ft.FontWeight.BOLD),
                        ),
                    ]),
                    ft.Text(p["annotation"] or "", size=12,
                             color=ft.colors.ON_SURFACE_VARIANT),
                    ft.Row([
                        ft.Text(f"№ {p['number'] or '—'}", size=11,
                                 color=ft.colors.OUTLINE),
                        ft.Text(f"📅 Создан: {fmt_date(p['created_at'])}",
                                 size=11, color=ft.colors.OUTLINE),
                        ft.Text(
                            "🏁 Завершён: " + fmt_date(p["finished_at"])
                            if p["finished_at"]
                            else "🏁 Не завершён",
                            size=11, color=ft.colors.OUTLINE,
                        ),
                    ], wrap=True, spacing=20),
                ],
            ),
        )

    # -------- диалог создания проекта (master+) --------
    def _open_create_project_dialog(self, e):
        name = ft.TextField(label="Название", autofocus=True)
        annotation = ft.TextField(label="Краткое описание", multiline=True,
                                    min_lines=2, max_lines=3)
        description = ft.TextField(label="Полное описание", multiline=True,
                                     min_lines=3, max_lines=6)
        max_team = ft.TextField(label="Максимальный размер команды", value="8")
        budget = ft.TextField(label="Бюджет, ₽", value="1000000")

        # Список требований по навыкам
        all_skills = dbp.get_all_skills()
        skill_specs = []  # list of dicts
        rows_col = ft.Column(spacing=4)

        skill_dropdown = ft.Dropdown(
            label="Навык",
            options=[ft.dropdown.Option(s["id"], s["name"])
                     for s in all_skills],
            width=200,
        )
        level_field = ft.TextField(label="Уровень", value="60", width=90)
        weight_field = ft.TextField(label="Вес", value="0.25", width=90)
        count_field = ft.TextField(label="N людей", value="1", width=90)

        def render_specs():
            rows_col.controls.clear()
            for sp in skill_specs:
                sname = next(
                    (s["name"] for s in all_skills if s["id"] == sp["skill_id"]),
                    "?")
                rows_col.controls.append(
                    ft.Container(
                        bgcolor=ft.colors.SURFACE_VARIANT,
                        border_radius=6,
                        padding=ft.Padding(8, 4, 8, 4),
                        content=ft.Row([
                            ft.Text(f"{sname}", expand=True,
                                     weight=ft.FontWeight.W_500),
                            ft.Text(f"r={sp['required_level']}, "
                                     f"w={sp['weight']:.2f}, "
                                     f"n={sp['required_count']}",
                                     size=11),
                            ft.IconButton(
                                ft.icons.DELETE_OUTLINE, icon_size=16,
                                on_click=lambda ev, s=sp: (
                                    skill_specs.remove(s), render_specs(),
                                    rows_col.update()),
                            ),
                        ]),
                    )
                )
            try:
                rows_col.update()
            except Exception:
                pass

        def add_spec(ev):
            try:
                if not skill_dropdown.value:
                    return
                skill_specs.append({
                    "skill_id": int(skill_dropdown.value),
                    "required_level": int(level_field.value),
                    "weight": float(weight_field.value),
                    "required_count": int(count_field.value),
                })
                render_specs()
            except Exception:
                pass

        def submit(ev):
            try:
                if not name.value or not skill_specs:
                    return
                pid = dbp.create_project(
                    name.value.strip(),
                    annotation.value or "",
                    description.value or "",
                    int(max_team.value or 8),
                    float(budget.value or 0),
                    self.user_id,
                    skill_specs,
                )
                self.page.close(dlg)
                self._open_project(pid)
            except Exception as ex:
                self.page.open(ft.SnackBar(
                    ft.Text(f"Ошибка: {ex}"), bgcolor=ft.colors.RED))

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Создать проект"),
            content=ft.Container(
                width=560, height=560,
                content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=8,
                                    controls=[
                    name, annotation, description,
                    ft.Row([max_team, budget]),
                    ft.Divider(),
                    ft.Text("Требования по навыкам:",
                             weight=ft.FontWeight.BOLD),
                    ft.Row([skill_dropdown, level_field,
                             weight_field, count_field,
                             ft.IconButton(ft.icons.ADD_CIRCLE,
                                            on_click=add_spec)]),
                    rows_col,
                ]),
            ),
            actions=[
                ft.TextButton("Отмена",
                                on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Создать", on_click=submit),
            ],
        )
        self.page.open(dlg)


# =========================================================
#  Страница ОДНОГО проекта
# =========================================================
class ProjectDetailView(ft.Column):
    def __init__(self, page, project_id, on_back, on_open_user):
        super().__init__()
        self.page = page
        self.project_id = project_id
        self.on_back = on_back
        self.on_open_user = on_open_user
        self.expand = True
        self.spacing = 10

        user = self.page.client_storage.get("user")
        self.cur_user_id = user[0] if user else 0
        self.role = user[9] if user else "user"
        self.is_master = self.role in ("admin", "master")

        self.selected_user_for_tasks = None
        self._build()


    def _build(self):
        self.controls.clear()
        p = dbp.get_project(self.project_id)
        if not p:
            self.controls.append(ft.Text("Проект не найден"))
            return
        self.project = p

        self.controls.extend([
            self._top_bar(),
            ft.Container(
                expand=True,
                content=ft.Column(scroll=ft.ScrollMode.AUTO, expand=True,
                                    spacing=12,
                                    controls=[
                    self._header_block(),
                    self._skills_block(),
                    self._members_block(),
                    self._tasks_block(),
                    self._master_panel() if self.is_master else ft.Container(),
                ]),
            ),
        ])

    def _open_close_dialog(self, e):
        radio = ft.RadioGroup(
            value="success",
            content=ft.Column([
                ft.Radio(value="success", label="Успешно завершён"),
                ft.Radio(value="failed", label="Провален"),
            ]),
        )

        def submit(ev):
            success = radio.value == "success"
            dbp.close_project(self.project_id, success, self.cur_user_id)
            self.page.close(dlg)
            self.page.open(ft.SnackBar(
                ft.Text("Проект закрыт. Навыки обновлены по формулам (4)-(7)."),
                bgcolor=ft.colors.GREEN))
            self._build()
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Закрытие проекта"),
            content=ft.Container(
                width=400,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text("При закрытии будут применены формулы (4)-(7) "
                            "диплома: V_k и C_k всех участников обновятся "
                            "с учётом σ(p) и τ(p)."),
                    radio,
                ]),
            ),
            actions=[
                ft.TextButton("Отмена",
                            on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Подтвердить", on_click=submit),
            ],
        )
        self.page.open(dlg)

    # ---------- верхняя панель ----------
    def _top_bar(self):
        return ft.Row([
            ft.IconButton(ft.icons.ARROW_BACK,
                            on_click=lambda e: self.on_back()),
            ft.Text("Назад к списку проектов",
                     color=ft.colors.OUTLINE, size=12),
        ])

    # ---------- шапка ----------
    def _header_block(self):
        p = self.project
        status_color = {
            "active": ft.colors.GREEN,
            "completed": ft.colors.BLUE,
            "failed": ft.colors.RED,
        }.get(p["status"], ft.colors.GREY)
        status_text = {
            "active": "Активен",
            "completed": "Завершён",
            "failed": "Провален",
        }.get(p["status"], p["status"])

        return ft.Container(
            padding=ft.Padding(16, 12, 16, 12),
            border_radius=10,
            bgcolor=ft.colors.PRIMARY_CONTAINER,
            content=ft.Column(spacing=6, controls=[
                ft.Row([
                    ft.Text(p["name"], size=22,
                             weight=ft.FontWeight.BOLD,
                             color=ft.colors.ON_PRIMARY_CONTAINER),
                    ft.Container(expand=True),
                    ft.Container(
                        bgcolor=ft.colors.with_opacity(0.2, status_color),
                        border_radius=6,
                        padding=ft.Padding(10, 4, 10, 4),
                        content=ft.Text(status_text,
                                         color=status_color,
                                         weight=ft.FontWeight.BOLD,
                                         size=12),
                    ),
                ]),
                ft.Text(f"№ {p['number'] or '—'}",
                         size=12, color=ft.colors.ON_PRIMARY_CONTAINER),
                ft.Text(p["annotation"] or "", size=13,
                         color=ft.colors.ON_PRIMARY_CONTAINER),
                ft.Text(p["description"] or "", size=12,
                         color=ft.colors.ON_PRIMARY_CONTAINER),
                ft.Row([
                    ft.Text(f"📅 Создан: {fmt_date(p['created_at'])}",
                             size=11),
                    ft.Text(f"▶ Старт: {fmt_date(p['started_at'])}",
                             size=11),
                    ft.Text(
                        f"🏁 Завершён: {fmt_date(p['finished_at'])}"
                        if p["finished_at"]
                        else "🏁 Не завершён",
                        size=11),
                ], wrap=True, spacing=20),
            ]),
        )

    # ---------- требуемые навыки ----------
    def _skills_block(self):
        skills = dbp.get_project_skills(self.project_id)
        members = dbp.get_project_members(self.project_id)
        active_member_ids = [m["user_id"] for m in members if not m["left_at"]]

        rows = []
        for ps in skills:
            # сколько участников владеют навыком на нужном уровне
            count = 0
            for uid in active_member_ids:
                us = dbp.get_user_skills(uid)
                for s in us:
                    if (s["skill_id"] == ps["skill_id"]
                            and s["claimed_level"] >= ps["required_level"]):
                        count += 1
                        break
            ratio = min(1.0, count / max(1, ps["required_count"]))

            rows.append(
                ft.Container(
                    bgcolor=ft.colors.SURFACE_VARIANT,
                    border_radius=8,
                    padding=ft.Padding(12, 8, 12, 8),
                    content=ft.Column(spacing=4, controls=[
                        ft.Row([
                            ft.Text(ps["skill_name"],
                                     weight=ft.FontWeight.BOLD),
                            ft.Container(expand=True),
                            ft.Text(
                                f"{count}/{ps['required_count']} • "
                                f"уровень ≥ {ps['required_level']} • "
                                f"вес {ps['weight']:.2f}",
                                size=11, color=ft.colors.OUTLINE),
                        ]),
                        ft.ProgressBar(
                            value=ratio, height=8,
                            bar_height=8,
                            color=(ft.colors.GREEN if ratio >= 1
                                    else ft.colors.ORANGE),
                            bgcolor=ft.colors.with_opacity(
                                0.15, ft.colors.OUTLINE),
                        ),
                    ]),
                )
            )
        if not rows:
            rows = [ft.Text("Требования по навыкам не заданы",
                              color=ft.colors.OUTLINE)]

        return ft.Column(spacing=6, controls=[
            ft.Text("Требуемые навыки",
                     size=16, weight=ft.FontWeight.BOLD),
            *rows,
        ])

    # ---------- участники ----------
    def _members_block(self):
        members = dbp.get_project_members(self.project_id)
        cards = []
        for m in members:
            if m["left_at"]:
                continue
            cards.append(self._member_card(m))
        if not cards:
            cards = [ft.Text("Участники ещё не назначены",
                                color=ft.colors.OUTLINE)]
        return ft.Column(spacing=6, controls=[
            ft.Text(f"Команда ({len(cards)})",
                     size=16, weight=ft.FontWeight.BOLD),
            *cards,
        ])

    def _member_card(self, m):
        full = " ".join(filter(None, [m["last_name"], m["first_name"]]))
        rating = dbp.get_user_avg_rating(m["user_id"])
        status_color = (ft.colors.RED if m["status"] == "busy"
                        else ft.colors.GREEN)
        status_text = "Занят" if m["status"] == "busy" else "Свободен"

        actions = [
            ft.OutlinedButton(
                "Оценить",
                icon=ft.icons.STAR_OUTLINE,
                on_click=lambda e, uid=m["user_id"]: self._evaluate_user(uid),
            ),
        ]
        if self.is_master:
            actions.append(
                ft.IconButton(
                    ft.icons.PERSON_REMOVE_OUTLINED,
                    tooltip="Удалить из проекта",
                    on_click=lambda e, uid=m["user_id"]: self._remove_member(uid),
                )
            )

        is_selected = self.selected_user_for_tasks == m["user_id"]
        bg = (ft.colors.PRIMARY_CONTAINER if is_selected
              else ft.colors.SURFACE_VARIANT)

        card = ft.Container(
            bgcolor=bg, border_radius=8,
            padding=ft.Padding(12, 8, 12, 8),
            ink=True,
            on_click=lambda e, uid=m["user_id"]: self._toggle_user_tasks(uid),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.CircleAvatar(
                        content=ft.Text(
                            "".join([(m["first_name"] or "?")[:1].upper(),
                                     (m["last_name"] or "?")[:1].upper()]),
                            size=12, weight=ft.FontWeight.BOLD,
                            color=ft.colors.ON_PRIMARY,
                        ),
                        bgcolor=ft.colors.PRIMARY,
                        radius=18,
                    ),
                    ft.Container(width=10),
                    ft.Column(spacing=0, expand=True, controls=[
                        ft.Text(full or "—",
                                 weight=ft.FontWeight.BOLD, size=13),
                        ft.Text(f"{m['role'] or '—'} • "
                                 f"⭐ {rating:.2f} • "
                                 f"{m['department'] or ''}",
                                 size=11, color=ft.colors.OUTLINE),
                    ]),
                    ft.Container(
                        bgcolor=ft.colors.with_opacity(0.15, status_color),
                        border_radius=6,
                        padding=ft.Padding(8, 2, 8, 2),
                        content=ft.Text(status_text, size=11,
                                         color=status_color,
                                         weight=ft.FontWeight.BOLD),
                    ),
                    ft.Container(width=8),
                    *actions,
                ],
            ),
        )
        return card

    def _toggle_user_tasks(self, uid):
        if self.selected_user_for_tasks == uid:
            self.selected_user_for_tasks = None
        else:
            self.selected_user_for_tasks = uid
        self._build()
        self.update()

    def _evaluate_user(self, uid):
        rating_field = ft.Slider(value=7, min=1, max=10, divisions=18,
                                    label="{value}")
        comment = ft.TextField(label="Комментарий (необязательно)",
                                 multiline=True, min_lines=2, max_lines=4)

        def submit(e):
            dbp.add_evaluation(self.project_id, self.cur_user_id,
                                uid, float(rating_field.value),
                                comment.value or "")
            self.page.close(dlg)
            self.page.open(ft.SnackBar(ft.Text("Оценка сохранена"),
                                          bgcolor=ft.colors.GREEN))
            self._build()
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Оценить участника"),
            content=ft.Container(
                width=380,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text("Рейтинг (1-10):"),
                    rating_field, comment,
                ]),
            ),
            actions=[
                ft.TextButton("Отмена",
                                on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Сохранить", on_click=submit),
            ],
        )
        self.page.open(dlg)

    def _remove_member(self, uid):
        dbp.remove_member(self.project_id, uid, self.cur_user_id,
                            "Удалён руководителем")
        self._build()
        self.update()

    # ---------- задачи выбранного пользователя ----------
    def _tasks_block(self):
        if not self.selected_user_for_tasks:
            return ft.Container(
                bgcolor=ft.colors.with_opacity(0.04, ft.colors.PRIMARY),
                border_radius=8,
                padding=12,
                content=ft.Text(
                    "Кликните по участнику, чтобы увидеть его задачи",
                    color=ft.colors.OUTLINE, size=12),
            )
        tasks = dbp.get_user_tasks_in_project(self.project_id,
                                                self.selected_user_for_tasks)
        if not tasks:
            return ft.Container(
                bgcolor=ft.colors.with_opacity(0.04, ft.colors.PRIMARY),
                border_radius=8,
                padding=12,
                content=ft.Text("У этого участника нет задач в проекте",
                                  color=ft.colors.OUTLINE, size=12),
            )
        return ft.Column(spacing=6, controls=[
            ft.Text("Задачи участника",
                     size=16, weight=ft.FontWeight.BOLD),
            *[self._task_card(t) for t in tasks],
        ])

    def _task_card(self, t):
        comments = dbp.get_task_comments(t["id"])
        status_color = {
            "open": ft.colors.GREY, "in_progress": ft.colors.BLUE,
            "done": ft.colors.GREEN, "failed": ft.colors.RED,
        }.get(t["status"], ft.colors.GREY)
        status_text = {
            "open": "Открыта", "in_progress": "В работе",
            "done": "Готова", "failed": "Провалена",
        }.get(t["status"], t["status"])

        comment_field = ft.TextField(
            label="Добавить комментарий", dense=True, border_radius=6)

        def submit(e):
            if not comment_field.value:
                return
            dbp.add_task_comment(t["id"], self.cur_user_id,
                                    comment_field.value.strip())
            self._build()
            self.update()

        return ft.Container(
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=8,
            padding=ft.Padding(12, 8, 12, 8),
            content=ft.Column(spacing=6, controls=[
                ft.Row([
                    ft.Text(t["title"], weight=ft.FontWeight.BOLD,
                             size=14, expand=True),
                    ft.Container(
                        bgcolor=ft.colors.with_opacity(0.15, status_color),
                        border_radius=6,
                        padding=ft.Padding(8, 2, 8, 2),
                        content=ft.Text(status_text, color=status_color,
                                         size=11,
                                         weight=ft.FontWeight.BOLD),
                    ),
                ]),
                ft.Text(t["description"] or "", size=12,
                         color=ft.colors.ON_SURFACE_VARIANT),
                ft.Row([
                    ft.Text(f"Срок: {fmt_date(t['deadline'])}",
                             size=11, color=ft.colors.OUTLINE),
                ]),
                ft.Divider(height=1),
                ft.Text(f"Комментарии ({len(comments)})",
                         size=12, color=ft.colors.OUTLINE),
                *[ft.Container(
                    bgcolor=ft.colors.with_opacity(
                        0.05, ft.colors.PRIMARY),
                    border_radius=6,
                    padding=ft.Padding(8, 4, 8, 4),
                    content=ft.Column(spacing=2, controls=[
                        ft.Text(
                            f"{c['first_name'] or ''} "
                            f"{c['last_name'] or ''} • "
                            f"{fmt_date(c['created_at'])}",
                            size=10, color=ft.colors.OUTLINE,
                            weight=ft.FontWeight.BOLD),
                        ft.Text(c["content"], size=12),
                    ]),
                ) for c in comments],
                ft.Row([
                    comment_field,
                    ft.IconButton(ft.icons.SEND, on_click=submit),
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ]),
        )

    # ---------- мастер-панель ----------
    def _master_panel(self):
        return ft.Container(
            bgcolor=ft.colors.with_opacity(0.05, ft.colors.SECONDARY),
            border_radius=10,
            padding=14,
            content=ft.Column(spacing=10, controls=[
                ft.Text("Панель руководителя",
                         size=16, weight=ft.FontWeight.BOLD),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[
                    ft.FilledButton("Редактировать", icon=ft.icons.EDIT,
                                      on_click=self._open_edit_dialog),
                    ft.FilledButton("Подобрать команду",
                                      icon=ft.icons.GROUPS,
                                      on_click=self._open_form_team_dialog),
                    ft.FilledButton("Информация",
                                      icon=ft.icons.INSIGHTS,
                                      on_click=self._open_info_dialog),
                    ft.FilledButton("История изменений",
                                      icon=ft.icons.HISTORY,
                                      on_click=self._open_history_dialog),
                    ft.OutlinedButton("Опубликовать задачу",
                                        icon=ft.icons.ASSIGNMENT_ADD,
                                        on_click=self._open_create_task_dialog),
                    ft.OutlinedButton("Добавить участника",
                                        icon=ft.icons.PERSON_ADD,
                                        on_click=self._open_add_member_dialog),
                    ft.OutlinedButton("Закрыть проект",
                                        icon=ft.icons.CHECK_CIRCLE_OUTLINE,
                                        on_click=self._open_close_dialog),
                ]),
            ]),
        )

    # ---------- диалоги мастера ----------
    def _open_edit_dialog(self, e):
        p = self.project
        name = ft.TextField(label="Название", value=p["name"])
        ann = ft.TextField(label="Аннотация", value=p["annotation"] or "",
                             multiline=True, min_lines=2, max_lines=3)
        desc = ft.TextField(label="Описание", value=p["description"] or "",
                              multiline=True, min_lines=3, max_lines=6)
        max_team = ft.TextField(label="Макс. размер команды",
                                  value=str(p["max_team_size"]))
        budget = ft.TextField(label="Бюджет, ₽",
                                value=str(p["budget_max"]))

        def submit(ev):
            try:
                dbp.update_project(self.project_id, name.value,
                                    ann.value, desc.value,
                                    int(max_team.value),
                                    float(budget.value),
                                    self.cur_user_id)
                self.page.close(dlg)
                self._build()
                self.update()
            except Exception as ex:
                self.page.open(ft.SnackBar(ft.Text(str(ex)),
                                              bgcolor=ft.colors.RED))

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Редактировать проект"),
            content=ft.Container(
                width=480,
                content=ft.Column(scroll=ft.ScrollMode.AUTO,
                                    spacing=8, tight=True,
                                    controls=[name, ann, desc,
                                              ft.Row([max_team, budget])]),
            ),
            actions=[
                ft.TextButton("Отмена",
                                on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Сохранить", on_click=submit),
            ],
        )
        self.page.open(dlg)

    def _open_form_team_dialog(self, e):
        algo_dd = ft.Dropdown(
            label="Алгоритм формирования",
            value="greedy_local",
            options=[
                ft.dropdown.Option("greedy", "Жадное покрытие"),
                ft.dropdown.Option("greedy_local",
                                    "Жадное + локальная оптимизация"),
                ft.dropdown.Option("max_shapley",
                                    "Максимизация значения Шепли"),
                ft.dropdown.Option("cost_effective",
                                    "Стоимостная эффективность"),
            ],
        )
        results_col = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO,
                                  height=400)

        def render(candidates):
            results_col.controls.clear()
            if not candidates:
                results_col.controls.append(
                    ft.Text("Не удалось сформировать кандидатов",
                              color=ft.colors.OUTLINE))
            for i, c in enumerate(candidates, start=1):
                rows = []
                for uid in c["team"]:
                    u = dbp.get_user_brief(uid)
                    if not u:
                        continue
                    phi = c["shapley"].get(uid, 0)
                    rows.append(ft.Row([
                        ft.Text(f"{u['last_name'] or ''} "
                                 f"{u['first_name'] or ''}",
                                 expand=True),
                        ft.Text(f"φ = {phi:.3f}", size=11,
                                 color=ft.colors.OUTLINE),
                    ]))
                results_col.controls.append(
                    ft.Container(
                        bgcolor=ft.colors.SURFACE_VARIANT,
                        border_radius=10, padding=12,
                        content=ft.Column(spacing=4, controls=[
                            ft.Row([
                                ft.Text(f"Кандидат #{i}: {c['algorithm']}",
                                         weight=ft.FontWeight.BOLD),
                                ft.Container(expand=True),
                                ft.Text(f"SCORE = {c['score']:.3f}, "
                                         f"COV* = {c['coverage']:.3f}",
                                         size=11),
                            ]),
                            *rows,
                            ft.Row([
                                ft.FilledButton(
                                    "Назначить эту команду",
                                    on_click=lambda ev, t=c["team"]:
                                        apply_team(t)),
                            ]),
                        ]),
                    )
                )
            try:
                results_col.update()
            except Exception:
                pass

        def apply_team(team):
            for uid in team:
                dbp.add_member(self.project_id, uid, "Member",
                                  self.cur_user_id)
            self.page.close(dlg)
            self._build()
            self.update()

        def calc(ev):
            cands = dbp.form_team_greedy(self.project_id,
                                            algorithm=algo_dd.value)
            render(cands)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Подбор команды"),
            content=ft.Container(
                width=620,
                content=ft.Column(spacing=10, tight=True, controls=[
                    ft.Row([algo_dd,
                             ft.FilledButton("Рассчитать",
                                                on_click=calc)]),
                    ft.Divider(),
                    results_col,
                ]),
            ),
            actions=[ft.TextButton("Закрыть",
                                       on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    def _open_info_dialog(self, e):
        members = [m["user_id"] for m in dbp.get_project_members(
            self.project_id) if not m["left_at"]]
        psd = dbp.get_project_skills(self.project_id)
        cov = dbp.coverage(members, psd)
        score = dbp.team_score(members, psd)
        phi = dbp.shapley_values(members, psd)
        sims = dbp.project_similarity(self.project_id, top_k=5)

        phi_rows = []
        for uid in members:
            u = dbp.get_user_brief(uid)
            if not u:
                continue
            phi_rows.append(ft.Row([
                ft.Text(f"{u['last_name'] or ''} "
                         f"{u['first_name'] or ''}", expand=True),
                ft.Text(f"φ = {phi.get(uid, 0):.4f}",
                         weight=ft.FontWeight.BOLD),
            ]))

        sim_rows = []
        for sp, score_s in sims:
            sim_rows.append(
                ft.Container(
                    bgcolor=ft.colors.SURFACE_VARIANT,
                    border_radius=6,
                    padding=ft.Padding(8, 4, 8, 4),
                    content=ft.Row([
                        ft.Text(sp["name"], expand=True, size=12),
                        ft.Text(f"sim = {score_s:.3f}",
                                 size=11, color=ft.colors.OUTLINE),
                    ]),
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Информация о проекте"),
            content=ft.Container(
                width=520, height=520,
                content=ft.Column(scroll=ft.ScrollMode.AUTO,
                                    spacing=10, controls=[
                    ft.Container(
                        bgcolor=ft.colors.PRIMARY_CONTAINER,
                        border_radius=8, padding=12,
                        content=ft.Column(spacing=4, controls=[
                            ft.Text(f"Покрытие COV* = {cov:.3f}", size=14),
                            ft.Text(f"Командный балл SCORE = {score:.3f}",
                                     size=14, weight=ft.FontWeight.BOLD),
                        ]),
                    ),
                    ft.Text("Значения Шепли по участникам:",
                             weight=ft.FontWeight.BOLD),
                    *phi_rows,
                    ft.Divider(),
                    ft.Text("Похожие проекты:",
                             weight=ft.FontWeight.BOLD),
                    *(sim_rows if sim_rows else [
                        ft.Text("Не найдено", color=ft.colors.OUTLINE)]),
                ]),
            ),
            actions=[ft.TextButton("Закрыть",
                                       on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    def _open_history_dialog(self, e):
        hist = dbp.get_project_history(self.project_id)
        rows = [
            ft.Container(
                bgcolor=ft.colors.SURFACE_VARIANT,
                border_radius=6,
                padding=ft.Padding(8, 4, 8, 4),
                content=ft.Column(spacing=2, controls=[
                    ft.Text(
                        f"{fmt_date(h['created_at'])} • "
                        f"{h['change_type']} • "
                        f"{h['first_name'] or ''} {h['last_name'] or ''}",
                        size=10, color=ft.colors.OUTLINE),
                    ft.Text(h["description"], size=12),
                ]),
            ) for h in hist
        ] or [ft.Text("История пуста", color=ft.colors.OUTLINE)]

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("История изменений проекта"),
            content=ft.Container(
                width=520, height=420,
                content=ft.Column(scroll=ft.ScrollMode.AUTO,
                                    spacing=6, controls=rows),
            ),
            actions=[ft.TextButton("Закрыть",
                                       on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    def _open_create_task_dialog(self, e):
        members = dbp.get_project_members(self.project_id)
        members = [m for m in members if not m["left_at"]]
        title = ft.TextField(label="Название задачи", autofocus=True)
        desc = ft.TextField(label="Описание", multiline=True,
                              min_lines=2, max_lines=5)
        deadline = ft.TextField(label="Дедлайн (ГГГГ-ММ-ДД)",
                                  hint_text="2026-12-31")
        assignee = ft.Dropdown(
            label="Исполнитель",
            options=[ft.dropdown.Option(
                m["user_id"],
                f"{m['last_name'] or ''} {m['first_name'] or ''}"
            ) for m in members],
        )

        def submit(ev):
            if not title.value or not assignee.value:
                return
            dbp.create_task_in_project(
                self.project_id, int(assignee.value),
                self.cur_user_id, title.value,
                desc.value or "", deadline.value or "")
            self.page.close(dlg)
            self._build()
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Опубликовать задачу"),
            content=ft.Container(
                width=420,
                content=ft.Column(tight=True, spacing=8,
                                    controls=[title, desc,
                                              deadline, assignee]),
            ),
            actions=[
                ft.TextButton("Отмена",
                                on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Создать", on_click=submit),
            ],
        )
        self.page.open(dlg)

    def _open_add_member_dialog(self, e):
        all_users = dbp.get_all_users_brief()
        existing = {m["user_id"] for m
                    in dbp.get_project_members(self.project_id)
                    if not m["left_at"]}
        avail = [u for u in all_users if u["id"] not in existing]
        user_dd = ft.Dropdown(
            label="Сотрудник",
            options=[ft.dropdown.Option(
                u["id"],
                f"{u['last_name'] or ''} {u['first_name'] or ''} "
                f"({u['department'] or '—'})"
            ) for u in avail],
        )
        role = ft.TextField(label="Роль", value="Member")

        def submit(ev):
            if not user_dd.value:
                return
            dbp.add_member(self.project_id, int(user_dd.value),
                              role.value, self.cur_user_id)
            self.page.close(dlg)
            self._build()
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Добавить участника"),
            content=ft.Container(width=400,
                                    content=ft.Column(tight=True, spacing=8,
                                                        controls=[user_dd, role])),
            actions=[
                ft.TextButton("Отмена",
                                on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Добавить", on_click=submit),
            ],
        )
        self.page.open(dlg)


# =========================================================
#  Биржа сотрудников
# =========================================================
class ExchangeTab(ft.Column):
    def __init__(self, page, on_open_user):
        super().__init__()
        self.page = page
        self.on_open_user = on_open_user
        self.expand = True
        self.spacing = 10

        self.search = ft.TextField(
            label="Поиск (ФИО)",
            prefix_icon=ft.icons.SEARCH,
            on_change=lambda e: self._render(),
        )
        all_users = dbp.get_all_users_brief()
        depts = sorted({u["department"] for u in all_users
                          if u["department"]})
        self.dept = ft.Dropdown(
            label="Отдел",
            value="",
            options=[ft.dropdown.Option("", "Все отделы")] +
                     [ft.dropdown.Option(d, d) for d in depts],
            on_change=lambda e: self._render(),
        )
        self.role_dd = ft.Dropdown(
            label="Уровень",
            value="",
            options=[
                ft.dropdown.Option("", "Все"),
                ft.dropdown.Option("user", "user"),
                ft.dropdown.Option("master", "master"),
                ft.dropdown.Option("admin", "admin"),
            ],
            on_change=lambda e: self._render(),
        )
        self.sort = ft.Dropdown(
            label="Сортировка",
            value="rating_desc",
            options=[
                ft.dropdown.Option("rating_desc", "По рейтингу ↓"),
                ft.dropdown.Option("rating_asc", "По рейтингу ↑"),
                ft.dropdown.Option("name_asc", "По фамилии"),
            ],
            on_change=lambda e: self._render(),
        )
        self.list_col = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True,
                                    spacing=6)

        self.controls = [
            ft.Row([self.search, self.dept, self.role_dd, self.sort],
                     wrap=True, spacing=8),
            ft.Container(self.list_col, expand=True),
        ]
        self._render()

    def _render(self):
        users = dbp.get_all_users_brief()
        q = (self.search.value or "").strip().lower()
        if q:
            users = [u for u in users
                       if q in (u["first_name"] or "").lower()
                       or q in (u["last_name"] or "").lower()]
        if self.dept.value:
            users = [u for u in users
                       if u["department"] == self.dept.value]
        if self.role_dd.value:
            users = [u for u in users
                       if u["access_level"] == self.role_dd.value]

        # рейтинги
        for u in users:
            u["rating"] = dbp.get_user_avg_rating(u["id"])

        if self.sort.value == "rating_desc":
            users.sort(key=lambda x: -x["rating"])
        elif self.sort.value == "rating_asc":
            users.sort(key=lambda x: x["rating"])
        else:
            users.sort(key=lambda x: (x["last_name"] or "",
                                          x["first_name"] or ""))

        self.list_col.controls.clear()
        for u in users:
            self.list_col.controls.append(self._user_card(u))
        try:
            self.list_col.update()
        except Exception:
            pass

    def _user_card(self, u):
        return ft.Container(
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=8,
            padding=ft.Padding(12, 8, 12, 8),
            ink=True,
            on_click=lambda e, uid=u["id"]: self.on_open_user(uid, "tabs"),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.CircleAvatar(
                        content=ft.Text(
                            "".join([(u["first_name"] or "?")[:1].upper(),
                                     (u["last_name"] or "?")[:1].upper()]),
                            size=12, weight=ft.FontWeight.BOLD,
                            color=ft.colors.ON_PRIMARY),
                        bgcolor=ft.colors.PRIMARY, radius=18,
                    ),
                    ft.Container(width=10),
                    ft.Column(spacing=0, expand=True, controls=[
                        ft.Text(
                            f"{u['last_name'] or ''} {u['first_name'] or ''}",
                            weight=ft.FontWeight.BOLD, size=13),
                        ft.Text(
                            f"{u['department'] or '—'} • {u['access_level']}",
                            size=11, color=ft.colors.OUTLINE),
                    ]),
                    ft.Text(f"⭐ {u['rating']:.2f}",
                             size=12, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.icons.CHEVRON_RIGHT,
                                    on_click=lambda e, uid=u["id"]:
                                        self.on_open_user(uid, "tabs")),
                ],
            ),
        )


# =========================================================
#  Профиль коллеги (read-only) после клика в Бирже
# =========================================================
class ColleagueProfileView(ft.Column):
    def __init__(self, page, user_id, on_back):
        super().__init__()
        self.page = page
        self.user_id = user_id
        self.on_back = on_back
        self.expand = True
        self.spacing = 10
        self._build()

    def _build(self):
        u = dbp.get_user_brief(self.user_id)
        if not u:
            self.controls = [ft.Text("Пользователь не найден")]
            return
        skills = dbp.get_user_skills(self.user_id)
        rating = dbp.get_user_avg_rating(self.user_id)
        # γ — упрощённая
        if skills:
            avg_v = sum(s["verified_level"] for s in skills) / len(skills)
        else:
            avg_v = 0
        gamma = avg_v / 100.0

        # Проекты пользователя
        projects = dbp.get_user_projects(self.user_id)

        full = " ".join(filter(None,
                                [u.get("last_name"), u.get("first_name")]))

        skill_cards = [
            ft.Container(
                bgcolor=ft.colors.SURFACE_VARIANT,
                border_radius=8,
                padding=ft.Padding(10, 6, 10, 6),
                content=ft.Column(spacing=4, controls=[
                    ft.Row([
                        ft.Text(s["skill_name"],
                                 weight=ft.FontWeight.BOLD),
                        ft.Container(expand=True),
                        ft.Text(f"{s['verified_level']}/{s['claimed_level']}",
                                 size=11),
                    ]),
                    ft.ProgressBar(
                        value=s["verified_level"] / 100.0,
                        height=6, bar_height=6,
                        color=ft.colors.PRIMARY,
                        bgcolor=ft.colors.with_opacity(
                            0.15, ft.colors.PRIMARY)),
                ]),
            )
            for s in skills
        ]

        proj_cards = [
            ft.Container(
                bgcolor=ft.colors.SURFACE_VARIANT,
                border_radius=8,
                padding=ft.Padding(10, 6, 10, 6),
                content=ft.Column(spacing=2, controls=[
                    ft.Text(p["name"], weight=ft.FontWeight.BOLD,
                             size=13),
                    ft.Text(p["annotation"] or "", size=11,
                             color=ft.colors.OUTLINE),
                ]),
            )
            for p in projects
        ]

        self.controls = [
            ft.Row([
                ft.IconButton(ft.icons.ARROW_BACK,
                                on_click=lambda e: self.on_back()),
                ft.Text("Назад", color=ft.colors.OUTLINE, size=12),
            ]),
            ft.Container(
                bgcolor=ft.colors.PRIMARY_CONTAINER,
                border_radius=10,
                padding=14,
                content=ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.CircleAvatar(
                            content=ft.Text(
                                "".join([(u["first_name"] or "?")[:1].upper(),
                                         (u["last_name"] or "?")[:1].upper()]),
                                size=18, weight=ft.FontWeight.BOLD,
                                color=ft.colors.ON_PRIMARY),
                            bgcolor=ft.colors.PRIMARY, radius=28,
                        ),
                        ft.Container(width=14),
                        ft.Column(spacing=2, expand=True, controls=[
                            ft.Text(full or "—", size=20,
                                     weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"ID: {u['id']} • "
                                f"Отдел: {u.get('department') or '—'} • "
                                f"Уровень: {u.get('access_level')}",
                                size=12, color=ft.colors.OUTLINE),
                        ]),
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                            spacing=2, controls=[
                                ft.Text(f"⭐ {rating:.2f}",
                                         size=18,
                                         weight=ft.FontWeight.BOLD),
                                ft.Text(f"γ ≈ {gamma:.3f}",
                                         size=11, color=ft.colors.OUTLINE),
                            ]),
                    ],
                ),
            ),
            ft.Container(
                expand=True,
                content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14,
                                    expand=True, controls=[
                    ft.Text("Навыки", size=15, weight=ft.FontWeight.BOLD),
                    *(skill_cards if skill_cards else [
                        ft.Text("У пользователя нет заявленных навыков",
                                  color=ft.colors.OUTLINE)]),
                    ft.Divider(),
                    ft.Text("Проекты", size=15, weight=ft.FontWeight.BOLD),
                    *(proj_cards if proj_cards else [
                        ft.Text("Не участвует в проектах",
                                  color=ft.colors.OUTLINE)]),
                ]),
            ),
        ]