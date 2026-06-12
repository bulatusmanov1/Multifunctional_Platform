import flet as ft
from datetime import datetime, timedelta

try:
    from db_projects import (
        get_user_brief, get_user_skills, get_user_projects,
        get_all_users_brief, aggregate_rating, gamma,
        set_user_skill_claimed, add_user_skill, get_all_skills,
        verified_breadth, peer_rating, get_project_skills,
        get_project_members, get_user_tasks_in_project,
    )
except ImportError:
    get_user_brief = get_user_skills = get_user_projects = None
    get_all_users_brief = aggregate_rating = gamma = None
    set_user_skill_claimed = add_user_skill = get_all_skills = None
    verified_breadth = peer_rating = get_project_skills = None
    get_project_members = get_user_tasks_in_project = None


def fmt_date(d: datetime) -> str:
    return d.strftime("%d.%m.%Y")


class ProfilePanel(ft.Container):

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

        stored_user = page.client_storage.get("user")
        self.user_id = stored_user[0] if stored_user else 0
        self.user_data = get_user_brief(self.user_id) if get_user_brief else {}

        self.patronymic = page.client_storage.get("patronymic") or ""

        self.photo_path = page.client_storage.get("photo_path") or None

        self.user_skills = get_user_skills(self.user_id) if get_user_skills else []
        self.user_projects = get_user_projects(self.user_id) if get_user_projects else []

        self.current_period = "month"
        self.hovered_skill = None

        self.file_picker = ft.FilePicker(on_result=self._photo_picked)
        if self.file_picker not in self.page.overlay:
            self.page.overlay.append(self.file_picker)

        self._build()

    def _skill_history(self, skill_id):
        conn = None
        try:
            import sqlite3
            conn = sqlite3.connect("LK_project.db")
            conn.row_factory = sqlite3.Row
            rows = conn.execute('''
                SELECT ph.created_at AS dt, us.claimed_level - us.verified_level AS U
                FROM project_history ph
                JOIN projects p ON p.id = ph.project_id
                JOIN project_skills ps ON ps.project_id = p.id AND ps.skill_id = ?
                JOIN user_skills us ON us.user_id = ph.user_id AND us.skill_id = ?
                WHERE ph.user_id = ?
                  AND ph.change_type = 'skills_update'
                ORDER BY ph.created_at
            ''', (skill_id, skill_id, self.user_id)).fetchall()
            if not rows:
                return [(datetime.now() - timedelta(days=7), 0), (datetime.now(), 0)]
            history = []
            for r in rows:
                dt = datetime.fromisoformat(r["dt"]) if r["dt"] else datetime.now()
                history.append((dt, r["U"]))
            return history
        except Exception:
            return [(datetime.now() - timedelta(days=7), 0), (datetime.now(), 0)]
        finally:
            if conn:
                conn.close()

    def _skill_delta(self, skill, period):
        history = skill.get("history")
        if not history or len(history) < 2:
            return 0
        now = datetime.now()
        if period == "month":
            threshold = now - timedelta(days=30)
        elif period == "quarter":
            threshold = now - timedelta(days=90)
        elif period == "year":
            threshold = now - timedelta(days=365)
        else:
            return history[-1][1] - history[0][1]

        past_vals = [v for d, v in history if d >= threshold]
        if len(past_vals) < 2:
            return 0
        return past_vals[-1] - past_vals[0]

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

    def _header(self):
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
            (self.user_data.get("last_name") or "").strip(),
            (self.user_data.get("first_name") or "").strip(),
            (self.patronymic or "").strip(),
        ]))

        info = ft.Column(
            spacing=2, expand=True,
            controls=[
                ft.Text(full_name or "Пользователь",
                        size=18, weight=ft.FontWeight.BOLD),
                ft.Row(spacing=10, controls=[
                    ft.Text(f"ID: {self.user_id}", size=12,
                            color=ft.colors.OUTLINE),
                    ft.Text(f"Отдел: {self.user_data.get('department') or '—'}",
                            size=12, color=ft.colors.OUTLINE),
                    ft.Text(f"Уровень: {self.user_data.get('access_level') or 'user'}",
                            size=12, color=ft.colors.OUTLINE),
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

    def _general_tab(self):
        rows = [
            ("ID", str(self.user_id)),
            ("Логин", self.user_data.get("username", "—")),
            ("Имя", self.user_data.get("first_name", "—")),
            ("Фамилия", self.user_data.get("last_name", "—")),
            ("Отчество", self.patronymic or "—"),
            ("Дата создания", str(self.user_data.get("created_at", "—"))),
            ("Последний вход", str(self.user_data.get("last_login", "—"))),
            ("Последний выход", str(self.user_data.get("last_logout", "—"))),
            ("Отдел", str(self.user_data.get("department", "—"))),
            ("Уровень доступа", str(self.user_data.get("access_level", "—"))),
            ("Ключ", str(self.user_data.get("key", "—"))),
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

    def _skills_tab(self):
        enriched = []
        for s in self.user_skills:
            s_dict = dict(s)
            s_dict["history"] = self._skill_history(s["skill_id"])
            enriched.append(s_dict)

        self.skills_column = ft.Column(
            spacing=8, scroll=ft.ScrollMode.AUTO, expand=True,
            controls=[self._skill_card(s) for s in enriched],
        )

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
        delta = self._skill_delta(skill, self.current_period)
        color = ft.colors.GREEN if delta >= 0 else ft.colors.RED
        sign = "+" if delta >= 0 else ""

        v_level = skill.get("verified_level", 0)
        ratio = v_level / 100.0 if v_level else 0.0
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
                            ft.Text(skill.get("skill_name", skill.get("name", "")),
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
                            ft.Text(f"Заявлено: {skill.get('claimed_level', 0)}",
                                    size=12, color=ft.colors.OUTLINE),
                            ft.Text(f"Подтверждено: {v_level}",
                                    size=12, weight=ft.FontWeight.W_500),
                        ],
                    ),
                    progress,
                ],
            ),
        )
        return card

    def _on_period_change(self, e):
        sel = list(e.control.selected)
        if sel:
            self.current_period = sel[0]
        enriched = []
        for s in self.user_skills:
            s_dict = dict(s)
            s_dict["history"] = self._skill_history(s["skill_id"])
            enriched.append(s_dict)
        self.skills_column.controls = [self._skill_card(s) for s in enriched]
        self.update()

    def _on_skill_hover(self, e, skill):
        if e.data == "true":
            self.hovered_skill = skill
            self._update_chart()

    def _update_chart(self):
        if not self.hovered_skill:
            return
        s = self.hovered_skill
        history = s.get("history", [])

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

        max_val = max(v for _, v in history) if history else 100
        chart = ft.LineChart(
            data_series=[line],
            min_y=0, max_y=max_val + 5,
            min_x=0, max_x=len(history) - 1 if len(history) > 1 else 1,
            border=ft.border.all(0, ft.colors.TRANSPARENT),
            horizontal_grid_lines=ft.ChartGridLines(
                interval=max(10, max_val // 4),
                color=ft.colors.with_opacity(0.15, ft.colors.OUTLINE),
                width=0.5,
            ),
            expand=True,
        )

        skill_name = s.get("skill_name", s.get("name", ""))
        self.chart_panel.content = ft.Column(
            spacing=4,
            controls=[
                ft.Text(f"Динамика «{skill_name}»",
                        size=12, weight=ft.FontWeight.BOLD),
                ft.Text("Неверифицированная часть, история",
                        size=10, color=ft.colors.OUTLINE),
                ft.Container(chart, expand=True, height=180),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(fmt_date(history[0][0]), size=10,
                                color=ft.colors.OUTLINE) if history else ft.Text(""),
                        ft.Text(fmt_date(history[-1][0]), size=10,
                                color=ft.colors.OUTLINE) if history else ft.Text(""),
                    ],
                ),
            ],
        )
        self.update()

    def _open_edit_dialog(self, e):
        if not self.user_skills:
            return

        sliders = []
        chosen_name = ft.Ref[ft.Dropdown]()

        skill_names = [s["skill_name"] for s in self.user_skills]
        dd = ft.Dropdown(
            ref=chosen_name,
            value=skill_names[0],
            options=[ft.dropdown.Option(n) for n in skill_names],
        )
        slider = ft.Slider(
            value=self.user_skills[0]["claimed_level"],
            min=0, max=100, divisions=100,
            label="{value}",
        )

        def on_change_skill(ev):
            for s in self.user_skills:
                if s["skill_name"] == dd.value:
                    slider.value = s["claimed_level"]
                    slider.update()
                    break
        dd.on_change = on_change_skill

        def save(ev):
            for s in self.user_skills:
                if s["skill_name"] == dd.value:
                    new_val = max(s["verified_level"], int(slider.value))
                    if set_user_skill_claimed:
                        set_user_skill_claimed(self.user_id, s["skill_id"], new_val)
                    s["claimed_level"] = new_val
                    break
            enriched = []
            for s in self.user_skills:
                s_dict = dict(s)
                s_dict["history"] = self._skill_history(s["skill_id"])
                enriched.append(s_dict)
            self.skills_column.controls = [self._skill_card(s) for s in enriched]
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
        existing_ids = {s["skill_id"] for s in self.user_skills}
        all_skills = get_all_skills() if get_all_skills else []
        available = [s for s in all_skills if s["id"] not in existing_ids]

        search_field = ft.TextField(
            label="Поиск навыка (семантический)",
            prefix_icon=ft.icons.SEARCH,
            autofocus=True,
        )
        results_col = ft.Column(spacing=4, height=240,
                                scroll=ft.ScrollMode.AUTO)

        chosen = {"skill": None}

        def render_results(query=""):
            q = query.strip().lower()
            results_col.controls.clear()
            if q:
                ranked = sorted(
                    available,
                    key=lambda x: (
                        0 if q in x["name"].lower() else (1 if any(
                            w.startswith(q) for w in x["name"].lower().split()
                        ) else 2),
                        x["name"],
                    ),
                )
            else:
                ranked = available
            for skill in ranked[:30]:
                name = skill["name"]
                results_col.controls.append(
                    ft.Container(
                        bgcolor=(ft.colors.PRIMARY_CONTAINER
                                 if chosen["skill"] and chosen["skill"]["id"] == skill["id"]
                                 else ft.colors.SURFACE_VARIANT),
                        border_radius=6,
                        padding=ft.Padding(8, 6, 8, 6),
                        content=ft.Text(name),
                        on_click=lambda ev, s=skill: select(s),
                    )
                )
            results_col.update()

        def select(skill):
            chosen["skill"] = skill
            render_results(search_field.value or "")

        search_field.on_change = lambda ev: render_results(search_field.value)
        render_results()

        slider = ft.Slider(value=30, min=0, max=100, divisions=100,
                           label="{value}")

        def save(ev):
            if not chosen["skill"]:
                return
            if add_user_skill:
                add_user_skill(self.user_id, chosen["skill"]["id"],
                               int(slider.value))
            self.user_skills = get_user_skills(self.user_id) if get_user_skills else []
            enriched = []
            for s in self.user_skills:
                s_dict = dict(s)
                s_dict["history"] = self._skill_history(s["skill_id"])
                enriched.append(s_dict)
            self.skills_column.controls = [self._skill_card(s) for s in enriched]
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

    def _projects_tab(self):
        my_rating = aggregate_rating(self.user_id) if aggregate_rating else 0.0
        my_gamma = gamma(self.user_id) if gamma else 0.0

        header = ft.Container(
            bgcolor=ft.colors.PRIMARY_CONTAINER,
            border_radius=10,
            padding=ft.Padding(14, 10, 14, 10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    self._stat_block("Средний рейтинг",
                                     f"{my_rating:.2f}", "от коллег"),
                    self._stat_block("Коэффициент γ",
                                     f"{my_gamma:.4f}",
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
        failed = p.get("status") == "failed"
        badge_color = ft.colors.RED if failed else ft.colors.GREEN
        exit_reason = "Провален" if failed else ("Завершён" if p.get("status") == "completed" else "Активен")

        p_skills = get_project_skills(p["id"]) if get_project_skills else []
        skill_names = [s["skill_name"] for s in p_skills]

        skills_chips = ft.Row(
            wrap=True, spacing=4, run_spacing=4,
            controls=[
                ft.Container(
                    bgcolor=ft.colors.with_opacity(0.15, ft.colors.PRIMARY),
                    border_radius=12,
                    padding=ft.Padding(8, 2, 8, 2),
                    content=ft.Text(s, size=11),
                ) for s in skill_names
            ],
        )

        members = get_project_members(p["id"]) if get_project_members else []
        member_names = [f"{m.get('last_name', '')} {m.get('first_name', '')}".strip()
                        for m in members]

        started = p.get("started_at", "")
        finished = p.get("finished_at", "")
        if started:
            try:
                start_dt = datetime.fromisoformat(started)
                end_dt = datetime.fromisoformat(finished) if finished else datetime.now()
                duration = f"{(end_dt - start_dt).days} дн."
            except Exception:
                duration = "—"
        else:
            duration = "—"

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
                            ft.Text(p.get("name", ""),
                                    weight=ft.FontWeight.BOLD, size=15),
                            ft.Container(
                                bgcolor=ft.colors.with_opacity(0.15, badge_color),
                                border_radius=6,
                                padding=ft.Padding(8, 2, 8, 2),
                                content=ft.Text(exit_reason,
                                                color=badge_color, size=11,
                                                weight=ft.FontWeight.BOLD),
                            ),
                        ],
                    ),
                    ft.Text(p.get("annotation", ""), size=12,
                            color=ft.colors.ON_SURFACE_VARIANT),
                    ft.Row(
                        spacing=20, wrap=True,
                        controls=[
                            ft.Text(f"📅 {started[:10] if started else '—'} — "
                                    f"{finished[:10] if finished else '—'}", size=11),
                            ft.Text(f"⏱ Участие: {duration}", size=11),
                        ],
                    ),
                    ft.Text("Участники: " + ", ".join(member_names),
                            size=11, color=ft.colors.OUTLINE),
                    ft.Row([ft.Text("Навыки проекта:", size=11, color=ft.colors.OUTLINE),
                            skills_chips]),
                ],
            ),
        )

    def _rating_tab(self):
        users_data = get_all_users_brief() if get_all_users_brief else []

        enriched = []
        for u in users_data:
            uid = u["id"]
            enriched.append({
                "id": uid,
                "first": u.get("first_name", ""),
                "last": u.get("last_name", ""),
                "patronymic": "",
                "department": u.get("department", "—"),
                "rating": aggregate_rating(uid) if aggregate_rating else 0.0,
                "gamma": gamma(uid) if gamma else 0.0,
            })

        if not any(u["id"] == self.user_id for u in enriched):
            enriched.append({
                "id": self.user_id,
                "first": self.user_data.get("first_name", ""),
                "last": self.user_data.get("last_name", ""),
                "patronymic": self.patronymic if self.patronymic != "—" else "",
                "department": self.user_data.get("department", "—"),
                "rating": aggregate_rating(self.user_id) if aggregate_rating else 0.0,
                "gamma": gamma(self.user_id) if gamma else 0.0,
            })

        by_rating = sorted(enriched, key=lambda u: u["rating"], reverse=True)
        by_gamma = sorted(enriched, key=lambda u: u["gamma"], reverse=True)

        my_rating_place = next(
            (i + 1 for i, u in enumerate(by_rating) if u["id"] == self.user_id), "—")
        my_gamma_place = next(
            (i + 1 for i, u in enumerate(by_gamma) if u["id"] == self.user_id), "—")

        top = ft.Container(
            bgcolor=ft.colors.PRIMARY_CONTAINER,
            border_radius=10,
            padding=ft.Padding(14, 10, 14, 10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                controls=[
                    self._stat_block("Место по рейтингу",
                                     f"#{my_rating_place}",
                                     f"из {len(enriched)}"),
                    self._stat_block("Место по эффективности",
                                     f"#{my_gamma_place}",
                                     f"из {len(enriched)}"),
                ],
            ),
        )

        sort_state = {"rating": "rating_desc", "gamma": "gamma_desc"}

        col_rating = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO,
                               expand=True)
        col_gamma = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO,
                              expand=True)

        def fill():
            rev = sort_state["rating"] == "rating_desc"
            sorted_r = sorted(enriched, key=lambda u: u["rating"], reverse=rev)
            col_rating.controls = [
                self._user_rank_row(u, i + 1, value=u["rating"],
                                    fmt=lambda v: f"{v:.2f}",
                                    me=u["id"] == self.user_id)
                for i, u in enumerate(sorted_r)
            ]
            rev2 = sort_state["gamma"] == "gamma_desc"
            sorted_g = sorted(enriched, key=lambda u: u["gamma"], reverse=rev2)
            col_gamma.controls = [
                self._user_rank_row(u, i + 1, value=u["gamma"],
                                    fmt=lambda v: f"{v:.4f}",
                                    me=u["id"] == self.user_id)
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

        fill()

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
            self.avatar.controls[0].foreground_image_src = path
            self.update()

    def _exit(self, e):
        try:
            user = self.page.client_storage.get("user")
            if user:
                from db import CompanyDB
                CompanyDB.login_exit(user[1])
        except Exception:
            pass
        try:
            self.page.client_storage.remove("photo_path")
        except Exception:
            pass
        self.page.go("/login")

    def _initials(self):
        f = (self.user_data.get("first_name") or "").strip()
        l = (self.user_data.get("last_name") or "").strip()
        s = ""
        if f:
            s += f[0].upper()
        if l:
            s += l[0].upper()
        return s or "?"