import flet as ft
from views.login_view import LoginView
from views.register_view import RegisterView
from views.dashboard_view import DashboardView

def main(page: ft.Page):
    page.title = "Авторизация"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    def route_change(route):
        page.views.clear()
        if page.route == "/login":
            page.views.append(ft.View(
                "/login",
                [LoginView(page)],
                vertical_alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ))
        elif page.route == "/register":
            page.views.append(ft.View(
                "/register",
                [RegisterView(page)],
                vertical_alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ))
        elif page.route.startswith("/dashboard"):
            page.views.append(ft.View("/dashboard", [DashboardView(page)]))
        page.update()

    page.on_route_change = route_change
    page.go("/login")

ft.app(target=main)