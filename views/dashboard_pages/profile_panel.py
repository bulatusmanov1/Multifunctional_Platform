import flet as ft
import random
from datetime import datetime, timedelta

try:
    from db import CompanyDB
except ImportError:
    CompanyDB = None


# Пул навыков компании (имитация — в реальности подгружается из БД)
COMPANY_SKILLS_POOL = [
    "Python", "Flet", "Docker", "Kubernetes", "SQL", "PostgreSQL", "MongoDB",
    "JavaScript", "TypeScript", "React", "Vue.js", "Node.js",
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "Linux", "Bash", "Git", "CI/CD", "AWS", "GCP", "Azure",
    "Project Management", "Agile", "Scrum", "Jira",
    "C++", "Rust", "Go", "Java", "Kotlin", "Swift",
    "FastAPI", "Django", "Flask", "Spring", "REST API", "GraphQL",
    "Redis", "Elasticsearch", "Kafka", "RabbitMQ", "Pandas", "NumPy",
]


def fmt_date(d: datetime) -> str:
    return d.strftime("%d.%m.%Y")


class ProfilePanel(ft.Container):
    """Всплывающая панель профиля пользователя."""

    PANEL_W = 820
    PANEL_H = 600

    def __init__(self, page: ft.Page, on_close):
        super().__init__()
        self.page = page
        self.on_close_callback = on_close

        self.width = self.PANEL_W
        self.height = self.PANEL_H
        self.bgcolor = ft.colors.SURFACE
        self.border_radius = 14
        self.padding = 0
        self.border = ft.border.all(1, ft.colors.OUTLINE_VARIANT)
        self.shadow = ft.BoxShadow(
            spread_radius=1, blur_radius=18,
            color=ft.colors.with_opacity(0.32, ft.colors.BLACK),
            offset=ft.Offset(0, 6),
        )

        self.user = page.client_storage.get("user") or [
            0, "—", "—", "Имя", "Фамилия",
            datetime.now().isoformat(), "", "", "—", "user", "",
        ]
        # Отчество в БД пока нет — берём из client_storage если положено,
        # иначе показываем заглушку.
        self.patronymic = page.client_storage.get("patronymic") or "Маратович"

        # Фото (хранится только в памяти сессии)
        self.photo_path = page.client_storage.get("photo_path") or None

        # Мок-данные навыков и проектов
        random.seed(self.user[0] if self.user[0] else 42)
        self.user_skills = self._mock_skills()
        self.user_projects = self._mock_projects()

        # Состояние UI
        self.current_period = "month"
        self.hovered_skill = None

        # FilePicker для смены фото
        self.file_picker = ft.FilePicker(on_result=self._photo_picked)
        if self.file_picker not in self.page.overlay:
            self.page.overlay.append(self.file_picker)

        self._build()

    # =========================================================
    # MOCK DATA
    # =========================================================
    def _mock_skills(self):
        skills = []
        chosen = random.sample(COMPANY_SKILLS_POOL, 6)
        for name in chosen:
            claimed = random.randint(35, 95)
            verified = random.randint(0, claimed)
            history = self._mock_history(verified, claimed)
            skills.append({
                "name": name,
                "claimed": claimed,
                "verified": verified,
                "history": history,
                "delta_month": random.randint(-4, 8),
                "delta_quarter": random.randint(-8, 18),
                "delta_year": random.randint(-12, 30),
                "delta_all": history[-1][1] - history[0][1] if history else 0,
            })
        return skills

    def _mock_history(self, end_value, cap):
        """Имитация истории неверифицированной части по неделям."""
        n = 24
        now = datetime.now()
        history = []
        cur = max(0, end_value - random.randint(5, 25))
        for i in range(n):
            d = now - timedelta(weeks=(n - i))
            cur += random.randint(-2, 4)
            cur = max(0, min(cap, cur))
            history.append((d, cur))
        # подгоняем последний к фактическому
        history[-1] = (now, end_value)
        return history

    def _mock_projects(self):
        names = [
            "Платформа аналитики", "Система рекомендаций",
            "Мессенджер компании", "Документооборот NLP",
            "Внутренняя CRM", "Корпоративный портал",
        ]
        projs = []
        for i in range(min(4, len(names))):
            start = datetime.now() - timedelta(days=random.randint(180, 700))
            duration = random.randint(45, 240)
            end = start + timedelta(days=duration)
            failed = random.random() < 0.2
            projs.append({
                "name": names[i],
                "annotation": "Краткое описание целей проекта и ожидаемых результатов команды.",
                "participants": ["Иванов И.И.", "Петров П.П.", "Сидорова А.А.", "Кузнецов К.К."],
                "start": start,
                "end": end,
                "duration": f"{duration} дн.",
                "exit_reason": "Провал по оценке" if failed else "Завершение проекта",
                "avg_rating": round(random.uniform(3.5 if failed else 6.0, 9.6), 2),
                "used_skills": random.sample([s["name"] for s in self.user_skills], 3),
                "supervisor_review": "Активное участие, своевременная сдача задач, "
                                     "положительная динамика по компетенциям.",
            })
        return projs

    # =========================================================
    # UI BUILDERS
    # =========================================================
    def _build(self):
        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=200,
            label_color=ft.colors.PRIMARY,
            indicator_color=ft.colors.PRIMARY,
            tabs=[
                ft.Tab(text="Общая", icon=ft.icons.PERSON_OUTLINE,
                       content=ft.Container(self._general_tab(), padding=14)),
                ft.Tab(text="Навыки", icon=ft.icons.STAR_OUTLINE,
                       content=ft.Container(self._skills_tab(), padding=14)),
                ft.Tab(text="Проекты", icon=ft.icons.FOLDER_OUTLINED,
                       content=ft.Container(self._projects_tab(), padding=14)),
                ft.Tab(text="Рейтинг", icon=ft.icons.LEADERBOARD_OUTLINED,
                       content=ft.Container(self._rating_tab(), padding=14)),
            ],
            expand=True,
        )

        self.content = ft.Column(
            spacing=0,
            controls=[
                self._header(),
                ft.Divider(height=1),
                ft.Container(self.tabs, expand=True),
                ft.Divider(height=1),
                self._footer(),
            ],
        )

    # ---------- header ----------
    def _header(self):
        # Аватар
        self.avatar = ft.Stack(
            width=72, height=72,
            controls=[
                ft.CircleAvatar(
                    content=ft.Text(self._initials(), size=22,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.colors.ON_PRIMARY),
                    bgcolor=ft.colors.PRIMARY,
                    radius=36,
                    foreground_image_src=self.photo_path or None,
                ),
                ft.Container(
                    right=0, bottom=0,
                    content=ft.IconButton(
                        icon=ft.icons.PHOTO_CAMERA,
                        icon_size=14,
                        bgcolor=ft.colors.SECONDARY_CONTAINER,
                        tooltip="Изменить фото",
                        on_click=self._change_photo,
                        style=ft.ButtonStyle(
                            shape=ft.CircleBorder(),
                            padding=ft.Padding(4, 4, 4, 4),
                        ),
                    ),
                ),
            ],
        )

        full_name = " ".join(filter(None, [
            (self.user[4] or "").strip(),
            (self.user[3] or "").strip(),
            (self.patronymic or "").strip(),
        ]))

        info = ft.Column(
            spacing=2, expand=True,
            controls=[
                ft.Text(full_name or "Пользователь",
                        size=18, weight=ft.FontWeight.BOLD),
                ft.Row(spacing=10, controls=[
                    ft.Text(f"ID: {self.user[0]}", size=12,
                            color=ft.colors.OUTLINE),
                    ft.Text(f"Отдел: {self.user[8] or '—'}", size=12,
                            color=ft.colors.OUTLINE),
                    ft.Text(f"Уровень: {self.user[9]}", size=12,
                            color=ft.colors.OUTLINE),
                ]),
            ],
        )

        return ft.Container(
            padding=ft.Padding(16, 12, 12, 12),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self.avatar,
                    ft.Container(width=14),
                    info,
                    ft.IconButton(
                        icon=ft.icons.CLOSE,
                        tooltip="Закрыть",
                        on_click=lambda e: self.on_close_callback(),
                    ),
                ],
            ),
        )

    def _footer(self):
        return ft.Container(
            padding=ft.Padding(14, 10, 14, 10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.ElevatedButton(
                        text="Выйти",
                        icon=ft.icons.LOGOUT,
                        on_click=self._exit,
                        style=ft.ButtonStyle(
                            bgcolor=ft.colors.ERROR_CONTAINER,
                            color=ft.colors.ON_ERROR_CONTAINER,
                        ),
                    ),
                ],
            ),
        )

    # ---------- TAB: общая информация ----------
    def _general_tab(self):
        rows = [
            ("ID", str(self.user[0])),
            ("Логин", self.user[1]),
            ("Имя", self.user[3] or "—"),
            ("Фамилия", self.user[4] or "—"),
            ("Отчество", self.patronymic),
            ("Дата создания", str(self.user[5] or "—")),
            ("Последний вход", str(self.user[6] or "—")),
            ("Последний выход", str(self.user[7] or "—")),
            ("Отдел", str(self.user[8] or "—")),
            ("Уровень доступа", str(self.user[9] or "—")),
            ("Ключ", str(self.user[10] or "—")),
        ]
        return ft.Column(
            scroll=ft.ScrollMode.AUTO, expand=True, spacing=6,
            controls=[
                ft.Container(
                    bgcolor=ft.colors.SURFACE_VARIANT,
                    border_radius=8,
                    padding=ft.Padding(12, 8, 12, 8),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(k, weight=ft.FontWeight.W_500,
                                    color=ft.colors.OUTLINE),
                            ft.Text(v, selectable=True,
                                    weight=ft.FontWeight.W_500),
                        ],
                    ),
                )
                for k, v in rows
            ],
        )

    # ---------- TAB: навыки ----------
    def _skills_tab(self):
        # карточки навыков
        self.skills_column = ft.Column(
            spacing=8, scroll=ft.ScrollMode.AUTO, expand=True,
            controls=[self._skill_card(s) for s in self.user_skills],
        )

        # правая часть — график
        self.chart_panel = ft.Container(
            width=300,
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=10,
            padding=10,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Text("Наведите курсор на навык",
                                  size=12, color=ft.colors.OUTLINE,
                                  text_align=ft.TextAlign.CENTER)],
            ),
        )

        # Период
        self.period_segments = ft.SegmentedButton(
            selected={self.current_period},
            on_change=self._on_period_change,
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="month", label=ft.Text("Месяц")),
                ft.Segment(value="quarter", label=ft.Text("Квартал")),
                ft.Segment(value="year", label=ft.Text("Год")),
                ft.Segment(value="all", label=ft.Text("Всё время")),
            ],
        )

        edit_btn = ft.ElevatedButton(
            "Изменить уровни",
            icon=ft.icons.EDIT,
            on_click=self._open_edit_dialog,
        )
        add_btn = ft.ElevatedButton(
            "Добавить навык",
            icon=ft.icons.ADD,
            on_click=self._open_add_dialog,
        )

        return ft.Column(
            expand=True, spacing=10,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Период изменений:",
                                weight=ft.FontWeight.W_500),
                        self.period_segments,
                    ],
                ),
                ft.Row(
                    expand=True, spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Container(self.skills_column, expand=True),
                        self.chart_panel,
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.END,
                    controls=[edit_btn, add_btn],
                ),
            ],
        )

    def _skill_card(self, skill):
        delta = self._get_delta(skill)
        color = ft.colors.GREEN if delta >= 0 else ft.colors.RED
        sign = "+" if delta >= 0 else ""

        ratio = skill["verified"] / 100
        progress = ft.ProgressBar(
            value=ratio, width=None, expand=True, height=6,
            bar_height=6, color=ft.colors.PRIMARY,
            bgcolor=ft.colors.with_opacity(0.15, ft.colors.PRIMARY),
        )

        card = ft.Container(
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=10,
            padding=ft.Padding(12, 10, 12, 10),
            on_hover=lambda e, s=skill: self._on_skill_hover(e, s),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(skill["name"],
                                    weight=ft.FontWeight.BOLD, size=14),
                            ft.Container(
                                bgcolor=ft.colors.with_opacity(0.15, color),
                                border_radius=6,
                                padding=ft.Padding(8, 2, 8, 2),
                                content=ft.Text(
                                    f"{sign}{delta}",
                                    color=color, size=12,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(f"Заявлено: {skill['claimed']}",
                                    size=12, color=ft.colors.OUTLINE),
                            ft.Text(f"Подтверждено: {skill['verified']}",
                                    size=12,
                                    weight=ft.FontWeight.W_500),
                        ],
                    ),
                    progress,
                ],
            ),
        )
        return card

    def _get_delta(self, skill):
        return {
            "month": skill["delta_month"],
            "quarter": skill["delta_quarter"],
            "year": skill["delta_year"],
            "all": skill["delta_all"],
        }.get(self.current_period, skill["delta_month"])

    def _on_period_change(self, e):
        # SegmentedButton.selected — set
        sel = list(e.control.selected)
        if sel:
            self.current_period = sel[0]
        # пересоздаём карточки
        self.skills_column.controls = [
            self._skill_card(s) for s in self.user_skills
        ]
        self.update()

    def _on_skill_hover(self, e, skill):
        if e.data == "true":
            self.hovered_skill = skill
            self._update_chart()

    def _update_chart(self):
        if not self.hovered_skill:
            return
        s = self.hovered_skill
        history = s["history"]

        points = [
            ft.LineChartDataPoint(i, v) for i, (_, v) in enumerate(history)
        ]
        line = ft.LineChartData(
            data_points=points,
            stroke_width=2,
            color=ft.colors.PRIMARY,
            curved=True,
            stroke_cap_round=True,
            below_line_bgcolor=ft.colors.with_opacity(0.15, ft.colors.PRIMARY),
            below_line_cutoff_y=0,
        )

        max_val = max(v for _, v in history)
        chart = ft.LineChart(
            data_series=[line],
            min_y=0, max_y=max_val + 5,
            min_x=0, max_x=len(history) - 1,
            border=ft.border.all(0, ft.colors.TRANSPARENT),
            horizontal_grid_lines=ft.ChartGridLines(
                interval=max(10, max_val // 4),
                color=ft.colors.with_opacity(0.15, ft.colors.OUTLINE),
                width=0.5,
            ),
            expand=True,
        )

        self.chart_panel.content = ft.Column(
            spacing=4,
            controls=[
                ft.Text(f"Динамика «{s['name']}»",
                        size=12, weight=ft.FontWeight.BOLD),
                ft.Text("Неверифицированная часть, история",
                        size=10, color=ft.colors.OUTLINE),
                ft.Container(chart, expand=True, height=180),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(fmt_date(history[0][0]), size=10,
                                color=ft.colors.OUTLINE),
                        ft.Text(fmt_date(history[-1][0]), size=10,
                                color=ft.colors.OUTLINE),
                    ],
                ),
            ],
        )
        self.update()

    # ---------- skill edit / add ----------
    def _open_edit_dialog(self, e):
        if not self.user_skills:
            return

        sliders = []
        chosen_name = ft.Ref[ft.Dropdown]()

        # выбор навыка + слайдер
        skill_names = [s["name"] for s in self.user_skills]
        dd = ft.Dropdown(
            ref=chosen_name,
            value=skill_names[0],
            options=[ft.dropdown.Option(n) for n in skill_names],
        )
        slider = ft.Slider(
            value=self.user_skills[0]["claimed"],
            min=0, max=100, divisions=100,
            label="{value}",
        )

        def on_change_skill(ev):
            for s in self.user_skills:
                if s["name"] == dd.value:
                    slider.value = s["claimed"]
                    slider.update()
                    break
        dd.on_change = on_change_skill

        def save(ev):
            for s in self.user_skills:
                if s["name"] == dd.value:
                    new_val = max(s["verified"], int(slider.value))
                    s["claimed"] = new_val
                    break
            self.skills_column.controls = [
                self._skill_card(s) for s in self.user_skills
            ]
            self.page.close(dlg)
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Изменить заявленный уровень"),
            content=ft.Container(
                width=380,
                content=ft.Column(
                    tight=True, spacing=10,
                    controls=[
                        ft.Text("Навык:"), dd,
                        ft.Text("Заявленный уровень:"), slider,
                        ft.Text("Уровень не может опуститься ниже "
                                "верифицированного значения.",
                                size=11, color=ft.colors.OUTLINE),
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Сохранить", on_click=save),
            ],
        )
        self.page.open(dlg)

    def _open_add_dialog(self, e):
        existing = {s["name"] for s in self.user_skills}
        available = [s for s in COMPANY_SKILLS_POOL if s not in existing]

        search_field = ft.TextField(
            label="Поиск навыка (семантический)",
            prefix_icon=ft.icons.SEARCH,
            autofocus=True,
        )
        results_col = ft.Column(spacing=4, height=240,
                                scroll=ft.ScrollMode.AUTO)

        chosen = {"name": None}

        def render_results(query=""):
            q = query.strip().lower()
            results_col.controls.clear()
            # имитация поиска по эмбеддингам — здесь подстрока
            if q:
                ranked = sorted(
                    available,
                    key=lambda x: (
                        0 if q in x.lower() else (1 if any(
                            w.startswith(q) for w in x.lower().split()
                        ) else 2),
                        x,
                    ),
                )
            else:
                ranked = available
            for name in ranked[:30]:
                results_col.controls.append(
                    ft.Container(
                        bgcolor=(ft.colors.PRIMARY_CONTAINER
                                 if chosen["name"] == name
                                 else ft.colors.SURFACE_VARIANT),
                        border_radius=6,
                        padding=ft.Padding(8, 6, 8, 6),
                        content=ft.Text(name),
                        on_click=lambda ev, n=name: select(n),
                    )
                )
            results_col.update()

        def select(name):
            chosen["name"] = name
            render_results(search_field.value or "")

        search_field.on_change = lambda ev: render_results(search_field.value)
        render_results()

        slider = ft.Slider(value=30, min=0, max=100, divisions=100,
                           label="{value}")

        def save(ev):
            if not chosen["name"]:
                return
            self.user_skills.append({
                "name": chosen["name"],
                "claimed": int(slider.value),
                "verified": 0,
                "history": self._mock_history(0, int(slider.value)),
                "delta_month": 0, "delta_quarter": 0,
                "delta_year": 0, "delta_all": 0,
            })
            self.skills_column.controls = [
                self._skill_card(s) for s in self.user_skills
            ]
            self.page.close(dlg)
            self.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Добавить навык из пула компании"),
            content=ft.Container(
                width=420,
                content=ft.Column(
                    tight=True, spacing=10,
                    controls=[
                        search_field,
                        ft.Container(results_col,
                                     border=ft.border.all(
                                         1, ft.colors.OUTLINE_VARIANT),
                                     border_radius=6, padding=4),
                        ft.Text("Заявленный уровень:"), slider,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda e: self.page.close(dlg)),
                ft.FilledButton("Добавить", on_click=save),
            ],
        )
        self.page.open(dlg)

    # ---------- TAB: проекты ----------
    def _projects_tab(self):
        avg_peer = (sum(p["avg_rating"] for p in self.user_projects)
                    / max(1, len(self.user_projects)))
        # γ = коэффициент стоимостной эффективности (B / sal)
        # Без реальных данных — оценка
        gamma = round(random.uniform(0.0015, 0.0085), 4)

        header = ft.Container(
            bgcolor=ft.colors.PRIMARY_CONTAINER,
            border_radius=10,
            padding=ft.Padding(14, 10, 14, 10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    self._stat_block("Средний рейтинг",
                                     f"{avg_peer:.2f}", "от коллег"),
                    self._stat_block("Коэффициент γ",
                                     f"{gamma:.4f}",
                                     "стоимостной эффективности"),
                ],
            ),
        )

        cards = [self._project_card(p) for p in self.user_projects]

        return ft.Column(
            expand=True, spacing=10,
            controls=[
                header,
                ft.Container(
                    expand=True,
                    content=ft.Column(controls=cards, spacing=8,
                                      scroll=ft.ScrollMode.AUTO,
                                      expand=True),
                ),
            ],
        )

    def _stat_block(self, label, value, sub):
        return ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=2,
            controls=[
                ft.Text(label, size=11, color=ft.colors.OUTLINE),
                ft.Text(value, size=22, weight=ft.FontWeight.BOLD),
                ft.Text(sub, size=10, color=ft.colors.OUTLINE),
            ],
        )

    def _project_card(self, p):
        failed = p["exit_reason"] == "Провал по оценке"
        badge_color = ft.colors.RED if failed else ft.colors.GREEN

        skills_chips = ft.Row(
            wrap=True, spacing=4, run_spacing=4,
            controls=[
                ft.Container(
                    bgcolor=ft.colors.with_opacity(0.15, ft.colors.PRIMARY),
                    border_radius=12,
                    padding=ft.Padding(8, 2, 8, 2),
                    content=ft.Text(s, size=11),
                ) for s in p["used_skills"]
            ],
        )

        return ft.Container(
            bgcolor=ft.colors.SURFACE_VARIANT,
            border_radius=10,
            padding=ft.Padding(12, 10, 12, 10),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(p["name"],
                                    weight=ft.FontWeight.BOLD, size=15),
                            ft.Container(
                                bgcolor=ft.colors.with_opacity(0.15, badge_color),
                                border_radius=6,
                                padding=ft.Padding(8, 2, 8, 2),
                                content=ft.Text(p["exit_reason"],
                                                color=badge_color, size=11,
                                                weight=ft.FontWeight.BOLD),
                            ),
                        ],
                    ),
                    ft.Text(p["annotation"], size=12,
                            color=ft.colors.ON_SURFACE_VARIANT),
                    ft.Row(
                        spacing=20, wrap=True,
                        controls=[
                            ft.Text(f"📅 {fmt_date(p['start'])} — "
                                    f"{fmt_date(p['end'])}", size=11),
                            ft.Text(f"⏱ Участие: {p['duration']}",
                                    size=11),
                            ft.Text(f"⭐ Средняя оценка: {p['avg_rating']}",
                                    size=11),
                        ],
                    ),
                    ft.Text("Участники: " + ", ".join(p["participants"]),
                            size=11, color=ft.colors.OUTLINE),
                    ft.Row([ft.Text("Использованные навыки:",
                                    size=11, color=ft.colors.OUTLINE),
                            skills_chips]),
                    ft.Container(
                        bgcolor=ft.colors.with_opacity(0.08,
                                                       ft.colors.SECONDARY),
                        border_radius=6,
                        padding=ft.Padding(8, 6, 8, 6),
                        content=ft.Text(
                            f"Отзыв руководителя: {p['supervisor_review']}",
                            size=11, italic=True),
                    ),
                ],
            ),
        )

    # ---------- TAB: рейтинг ----------
    def _rating_tab(self):
        users = self._collect_company_users()
        # Сортируем по рейтингу и по эффективности
        by_rating = sorted(users, key=lambda u: u["rating"], reverse=True)
        by_gamma = sorted(users, key=lambda u: u["gamma"], reverse=True)

        my_id = self.user[0]
        my_rating_place = next(
            (i + 1 for i, u in enumerate(by_rating) if u["id"] == my_id), "—")
        my_gamma_place = next(
            (i + 1 for i, u in enumerate(by_gamma) if u["id"] == my_id), "—")

        # Верх — два числа
        top = ft.Container(
            bgcolor=ft.colors.PRIMARY_CONTAINER,
            border_radius=10,
            padding=ft.Padding(14, 10, 14, 10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    self._stat_block("Место по рейтингу",
                                     f"#{my_rating_place}",
                                     f"из {len(users)}"),
                    self._stat_block("Место по эффективности",
                                     f"#{my_gamma_place}",
                                     f"из {len(users)}"),
                ],
            ),
        )

        # Сортировки списков
        sort_state = {"rating": "rating_desc", "gamma": "gamma_desc"}

        col_rating = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO,
                               expand=True)
        col_gamma = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO,
                              expand=True)

        def fill():
            # rating
            rev = sort_state["rating"] == "rating_desc"
            sorted_r = sorted(users, key=lambda u: u["rating"], reverse=rev)
            col_rating.controls = [
                self._user_rank_row(u, i + 1, value=u["rating"],
                                    fmt=lambda v: f"{v:.2f}",
                                    me=u["id"] == my_id)
                for i, u in enumerate(sorted_r)
            ]
            # gamma
            rev2 = sort_state["gamma"] == "gamma_desc"
            sorted_g = sorted(users, key=lambda u: u["gamma"], reverse=rev2)
            col_gamma.controls = [
                self._user_rank_row(u, i + 1, value=u["gamma"],
                                    fmt=lambda v: f"{v:.4f}",
                                    me=u["id"] == my_id)
                for i, u in enumerate(sorted_g)
            ]
            col_rating.update()
            col_gamma.update()

        def toggle(key):
            cur = sort_state[key]
            sort_state[key] = (
                f"{key}_asc" if cur.endswith("_desc") else f"{key}_desc"
            )
            fill()

        rating_header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("По среднему рейтингу",
                        weight=ft.FontWeight.BOLD),
                ft.IconButton(icon=ft.icons.SORT,
                              tooltip="Изменить сортировку",
                              on_click=lambda e: toggle("rating")),
            ],
        )
        gamma_header = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("По коэффициенту γ",
                        weight=ft.FontWeight.BOLD),
                ft.IconButton(icon=ft.icons.SORT,
                              tooltip="Изменить сортировку",
                              on_click=lambda e: toggle("gamma")),
            ],
        )

        # Заполняем сразу
        # rating
        sorted_r = by_rating
        col_rating.controls = [
            self._user_rank_row(u, i + 1, value=u["rating"],
                                fmt=lambda v: f"{v:.2f}",
                                me=u["id"] == my_id)
            for i, u in enumerate(sorted_r)
        ]
        sorted_g = by_gamma
        col_gamma.controls = [
            self._user_rank_row(u, i + 1, value=u["gamma"],
                                fmt=lambda v: f"{v:.4f}",
                                me=u["id"] == my_id)
            for i, u in enumerate(sorted_g)
        ]

        return ft.Column(
            expand=True, spacing=12,
            controls=[
                top,
                ft.Row(
                    expand=True, spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Container(
                            expand=True,
                            content=ft.Column(
                                expand=True, spacing=6,
                                controls=[rating_header, col_rating]),
                        ),
                        ft.Container(
                            expand=True,
                            content=ft.Column(
                                expand=True, spacing=6,
                                controls=[gamma_header, col_gamma]),
                        ),
                    ],
                ),
            ],
        )

    def _user_rank_row(self, u, rank, value, fmt, me=False):
        bg = (ft.colors.PRIMARY_CONTAINER if me
              else ft.colors.SURFACE_VARIANT)
        full = " ".join(filter(None, [u["last"], u["first"], u["patronymic"]]))
        return ft.Container(
            bgcolor=bg,
            border_radius=8,
            padding=ft.Padding(10, 6, 10, 6),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Container(
                        width=34,
                        content=ft.Text(f"#{rank}",
                                        weight=ft.FontWeight.BOLD,
                                        size=12),
                    ),
                    ft.Column(
                        spacing=0, expand=True,
                        controls=[
                            ft.Text(full or "—", size=12,
                                    weight=ft.FontWeight.W_500,
                                    overflow=ft.TextOverflow.ELLIPSIS),
                            ft.Text(u["department"], size=10,
                                    color=ft.colors.OUTLINE,
                                    overflow=ft.TextOverflow.ELLIPSIS),
                        ],
                    ),
                    ft.Text(fmt(value), size=12,
                            weight=ft.FontWeight.BOLD),
                ],
            ),
        )

    def _collect_company_users(self):
        users = []
        try:
            if CompanyDB and hasattr(CompanyDB, "get_all_users"):
                real = CompanyDB.get_all_users() or []
                for u in real:
                    users.append({
                        "id": u[0],
                        "first": u[3] or "",
                        "last": u[4] or "",
                        "patronymic": "",
                        "department": u[8] or "—",
                        "rating": round(random.uniform(5.0, 9.6), 2),
                        "gamma": round(random.uniform(0.001, 0.009), 4),
                    })
        except Exception:
            pass

        # Если БД не отдала ничего — генерим мок-набор
        if not users:
            mock_names = [
                ("Иванов", "Иван", "Иванович", "Разработка"),
                ("Петров", "Пётр", "Петрович", "Аналитика"),
                ("Сидорова", "Анна", "Сергеевна", "HR"),
                ("Кузнецов", "Дмитрий", "Олегович", "Разработка"),
                ("Смирнова", "Мария", "Андреевна", "Дизайн"),
                ("Васильев", "Алексей", "Игоревич", "DevOps"),
                ("Морозова", "Елена", "Викторовна", "Менеджмент"),
                ("Никитин", "Сергей", "Павлович", "Разработка"),
            ]
            for i, (l, f, p, d) in enumerate(mock_names, start=10):
                users.append({
                    "id": i, "first": f, "last": l, "patronymic": p,
                    "department": d,
                    "rating": round(random.uniform(5.0, 9.6), 2),
                    "gamma": round(random.uniform(0.001, 0.009), 4),
                })

        # Гарантируем, что текущий пользователь есть в списке
        my_id = self.user[0]
        if not any(u["id"] == my_id for u in users):
            users.append({
                "id": my_id,
                "first": self.user[3] or "",
                "last": self.user[4] or "",
                "patronymic": self.patronymic if self.patronymic != "—" else "",
                "department": self.user[8] or "—",
                "rating": round(random.uniform(5.0, 9.6), 2),
                "gamma": round(random.uniform(0.001, 0.009), 4),
            })
        return users

    # =========================================================
    # ACTIONS
    # =========================================================
    def _change_photo(self, e):
        self.file_picker.pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.IMAGE,
        )

    def _photo_picked(self, e: ft.FilePickerResultEvent):
        if e.files:
            path = e.files[0].path
            self.photo_path = path
            self.page.client_storage.set("photo_path", path)
            # обновляем аватар в шапке
            self.avatar.controls[0].foreground_image_src = path
            self.update()

    def _exit(self, e):
        try:
            user = self.page.client_storage.get("user")
            if CompanyDB and user:
                CompanyDB.login_exit(user[1])
        except Exception:
            pass
        # очищаем фото из памяти сессии
        try:
            self.page.client_storage.remove("photo_path")
        except Exception:
            pass
        self.page.go("/login")

    def _initials(self):
        f = (self.user[3] or "").strip()
        l = (self.user[4] or "").strip()
        s = ""
        if f:
            s += f[0].upper()
        if l:
            s += l[0].upper()
        return s or "?"