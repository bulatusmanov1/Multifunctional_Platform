import flet as ft

from views.dashboard_pages.profile_view import ProfileView
from views.dashboard_pages.search_view import SearchView
from views.dashboard_pages.chat_view import ChatView
from views.dashboard_pages.todo_view import TodoView
from views.dashboard_pages.keys_view import KeysView
from views.dashboard_pages.users_view import UsersView
from views.dashboard_pages.profile_panel import ProfilePanel
from views.dashboard_pages.projects_view import ProjectsView   # ← НОВОЕ

from db import CompanyDB


class DashboardView(ft.Stack):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True

        self.menu_width = 200
        self.active_route = page.route

        user_data = self.page.client_storage.get("user")
        self.role = user_data[9]

        # ---------- основной контент ----------
        content_view = self.route_to_view(self.active_route)

        self.content_area = ft.Container(
            content=content_view,
            expand=True,
            padding=20,
        )

        self.scroll_view = ft.Column(
            [self.content_area],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        menu_controls = [
            self.menu_button("Поиск", "/dashboard/search"),
            self.menu_button("Чат", "/dashboard/chat"),
            self.menu_button("Задачи", "/dashboard/todo"),
            self.menu_button("Проекты", "/dashboard/projects"),    # ← НОВОЕ
        ]

        if self.role == "admin":
            menu_controls += [
                self.menu_button("Ключи", "/dashboard/keys"),
                self.menu_button("Пользователи", "/dashboard/users"),
            ]

        self.menu = ft.Container(
            width=self.menu_width,
            padding=ft.padding.only(top=10, left=10, right=10, bottom=70),
            border=ft.border.only(right=ft.BorderSide(1, ft.colors.OUTLINE)),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.START,
                expand=True,
                controls=[ft.Column(controls=menu_controls, spacing=5)],
            ),
        )

        main_row = ft.Row([self.menu, self.scroll_view], expand=True, spacing=0)

        # ---------- профиль (как было) ----------
        self.profile_panel = ProfilePanel(page, on_close=self._close_panel)
        self.profile_panel_container = ft.Container(
            content=self.profile_panel,
            left=12, bottom=70,
            visible=False,
            animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            opacity=0,
        )

        initials = self._get_initials(user_data)
        self.profile_button = ft.Container(
            content=ft.CircleAvatar(
                content=ft.Text(initials, size=14,
                                 weight=ft.FontWeight.BOLD,
                                 color=ft.colors.ON_PRIMARY),
                bgcolor=ft.colors.PRIMARY,
                radius=22,
            ),
            left=12, bottom=12,
            on_click=self._toggle_panel,
            tooltip="Профиль",
            shadow=ft.BoxShadow(
                spread_radius=1, blur_radius=8,
                color=ft.colors.with_opacity(0.25, ft.colors.BLACK),
            ),
            border_radius=24,
        )

        self.dismiss_layer = ft.Container(
            top=0, left=0, right=0, bottom=0,
            bgcolor=ft.colors.with_opacity(0.0, ft.colors.BLACK),
            on_click=lambda e: self._close_panel(),
            visible=False,
        )

        self.controls = [
            ft.Container(content=main_row, top=0, left=0, right=0, bottom=0),
            self.dismiss_layer,
            self.profile_panel_container,
            self.profile_button,
        ]

    def _get_initials(self, user):
        if not user:
            return "?"
        first = (user[3] or "").strip()
        last = (user[4] or "").strip()
        s = ""
        if first:
            s += first[0].upper()
        if last:
            s += last[0].upper()
        return s or "?"

    def menu_button(self, label: str, route: str):
        is_active = self.active_route == route or self.active_route.startswith(route + "/")
        return ft.ElevatedButton(
            text=label,
            on_click=lambda e: self.page.go(route),
            height=30,
            width=self.menu_width - 20,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=0),
                padding=ft.Padding(10, 0, 0, 0),
                alignment=ft.alignment.center_left,
                bgcolor=ft.colors.PRIMARY_CONTAINER if is_active
                else ft.colors.SURFACE_VARIANT,
            ),
        )

    def _toggle_panel(self, e):
        if self.profile_panel_container.visible:
            self._close_panel()
        else:
            self._open_panel()

    def _open_panel(self):
        self.dismiss_layer.visible = True
        self.profile_panel_container.visible = True
        self.profile_panel_container.opacity = 1
        self.update()

    def _close_panel(self):
        self.profile_panel_container.opacity = 0
        self.profile_panel_container.visible = False
        self.dismiss_layer.visible = False
        self.update()

    def exit(self, e=None):
        user = self.page.client_storage.get("user")
        CompanyDB.login_exit(user[1])
        self.page.go("/login")

    def route_to_view(self, route):
        if route == "/dashboard/profile":
            return ProfileView(self.page)
        elif route == "/dashboard/search":
            return SearchView(self.page)
        elif route == "/dashboard/chat":
            return ChatView(self.page)
        elif route == "/dashboard/todo":
            return TodoView(self.page)
        elif route == "/dashboard/keys":
            return KeysView(self.page)
        elif route == "/dashboard/users":
            return UsersView(self.page)
        elif route == "/dashboard/projects":               # ← НОВОЕ
            return ProjectsView(self.page)
        return None