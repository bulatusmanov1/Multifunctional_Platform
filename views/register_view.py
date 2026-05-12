import flet as ft
from views.login_view import LoginView
from db import CompanyDB
from utils import *

class RegisterView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page

        self.reg_login = ft.TextField(label="Логин")
        self.msg1 = ft.Text(height=20)
        self.reg_password = ft.TextField(label="Пароль", password=True, can_reveal_password=True)
        self.reg_confirm = ft.TextField(label="Повторите пароль", password=True, can_reveal_password=True)
        self.msg2 = ft.Text(height=20)
        self.reg_first_name = ft.TextField(label="Имя")
        self.reg_last_name = ft.TextField(label="Фамилия")
        self.reg_patronymic = ft.TextField(label="Отчество")
        self.reg_department = ft.Dropdown(
            label="Департамент",
            options=[
                ft.dropdown.Option("ЗАО"),
                ft.dropdown.Option("ГАО"),
                ft.dropdown.Option("МАО")
            ],
            width=300
        )
        self.msg3 = ft.Text(height=20)
        self.reg_key = ft.TextField(label="Ключ доступа")
        self.msg4 = ft.Text(height=20)

        self.controls = [centered_view([
                ft.Text("Регистрация", style="headlineMedium"),
                adaptive_field(self.reg_login),
                self.msg1,
                adaptive_field(self.reg_password),
                adaptive_field(self.reg_confirm),
                self.msg2,
                adaptive_field(self.reg_first_name),
                adaptive_field(self.reg_last_name),
                adaptive_field(self.reg_patronymic),
                adaptive_field(self.reg_department),
                self.msg3,
                adaptive_field(self.reg_key),
                self.msg4,
                ft.Row(
                [
                    ft.ElevatedButton("Подтвердить", on_click = self.confirm_registration),
                    ft.OutlinedButton("Назад", on_click=lambda _: page.go("/login"))
                ],
                alignment=ft.MainAxisAlignment.CENTER
                )
            ])]
        
    def confirm_registration(self, e):
        if CompanyDB.exists_user(self.reg_login.value):
            self.msg1.value = "Ошибка: логин занят."
            self.page.update()
        else:
            if self.reg_password.value != self.reg_confirm.value:
                self.msg1.value = ""
                self.msg2.value = "Пароли не совпадают!"
                self.page.update()
            else:
                if self.reg_department.value == None or self.reg_first_name.value == None or self.reg_last_name.value == None:
                    self.msg1.value = ""
                    self.msg2.value = ""
                    self.msg3.value = "Все эти поля должны быть заполнены"
                    self.page.update()
                else:
                    if not(CompanyDB.valid_access(self.reg_key.value)):
                        self.msg1.value = ""
                        self.msg2.value = ""
                        self.msg3.value = ""
                        self.msg4.value = "Доступ запрещён"
                        self.page.update()
                    else:
                        CompanyDB.add_user(self.reg_login.value, self.reg_password.value, self.reg_department.value, self.reg_first_name.value, self.reg_last_name.value, self.reg_key.value)
                        self.page.go("/login")