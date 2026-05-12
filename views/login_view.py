import flet as ft
from utils import *
from db import CompanyDB

class LoginView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.login_field = ft.TextField(label="Логин")
        self.password_field = ft.TextField(label="Пароль", password=True, can_reveal_password=True)
        self.msg = ft.Text()

        self.controls = [centered_view([
            ft.Text("Вход", style="headlineMedium"),
            adaptive_field(self.login_field),
            adaptive_field(self.password_field),
            self.msg,
            ft.Row(
                [
                    ft.ElevatedButton("Войти", on_click=self.confirmation),
                    ft.OutlinedButton("Регистрация", on_click=lambda _: page.go("/register"))
                ],
                alignment=ft.MainAxisAlignment.CENTER
            )
        ])]

    def confirmation(self, e):

        if not CompanyDB.exists_user(self.login_field.value):
            self.msg.value = "Неправильный логин или пароль"
            self.page.update()
            return

        user = CompanyDB.login_user(self.login_field.value, self.password_field.value)
        if user:
            self.page.client_storage.clear()
            self.page.client_storage.set("user", user) # user = page.client_storage.get("user") на другой странице
            level = CompanyDB.get_access_level_user(self.login_field.value)
            self.page.go("/dashboard")
        else:
            self.msg.value = "Неправильный логин или пароль"
            self.page.update()
