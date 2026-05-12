import flet as ft
import sqlite3
from db import CompanyDB

class UsersView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True
        self.load_users()

    def load_users(self):
        self.controls.clear()

        self.users_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Username")),
                ft.DataColumn(ft.Text("First Name")),
                ft.DataColumn(ft.Text("Last Name")),
                ft.DataColumn(ft.Text("Last_login")), 
                ft.DataColumn(ft.Text("Access Level")),
                ft.DataColumn(ft.Text("Key")),
                ft.DataColumn(ft.Text("Actions")),
            ],
            rows=[]
        )

        users = self.get_users()
        for user in users:
            self.users_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(user[1])),
                        ft.DataCell(ft.Text(user[3])),
                        ft.DataCell(ft.Text(user[4])),
                        ft.DataCell(ft.Text(user[6])),
                        ft.DataCell(ft.Text(user[9])),
                        ft.DataCell(ft.Text(user[10])),
                        ft.DataCell(
                            ft.Row([
                                ft.IconButton(icon=ft.icons.EDIT, tooltip="Редактировать", on_click=self.create_edit_user_handler(user)),
                                ft.IconButton(icon=ft.icons.DELETE, tooltip="Удалить", on_click=self.create_delete_user_handler(user)),
                            ])
                        )
                    ]
                )
            )

        self.controls.append(ft.Text("Управление пользователями", style="headlineMedium"))
        self.controls.append(
            ft.ElevatedButton(
                text="Добавить пользователя",
                icon=ft.icons.ADD,
                on_click=self.add_user,
                bgcolor=ft.colors.PRIMARY_CONTAINER,
                color=ft.colors.ON_PRIMARY_CONTAINER,
            )
        )
        self.controls.append(self.users_table)
        self.page.update()

    def get_users(self):
        db = CompanyDB.db_file
        with sqlite3.connect(db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users")
            return cursor.fetchall()

    def add_user(self, e):
        username_field = ft.TextField(label="Username", width=300)
        password_field = ft.TextField(label="Password", password=True, width=300)
        first_name_field = ft.TextField(label="First Name", width=300)
        last_name_field = ft.TextField(label="Last Name", width=300)
        department_field = ft.TextField(label="Department", width=300)
        key_field = ft.TextField(label="Access Key", width=300)

        def save_user(ev):
            if all(f.value for f in [username_field, password_field, first_name_field, last_name_field, department_field, key_field]):
                CompanyDB.add_user(username_field.value, password_field.value, department_field.value, first_name_field.value, last_name_field.value, key_field.value)
                self.close_dialog()
                self.load_users()

        self.show_dialog(
            "Добавить пользователя",
            [username_field, password_field, first_name_field, last_name_field, department_field, key_field],
            save_user
        )

    def edit_user(self, user):
        user_id = user[0]
        username_field = ft.TextField(label="Username", value=user[1], width=300)
        first_name_field = ft.TextField(label="First Name", value=user[3], width=300)
        last_name_field = ft.TextField(label="Last Name", value=user[4], width=300)
        department_field = ft.TextField(label="Department", value=user[7], width=300)

        def save_edit(ev):
            db = CompanyDB.db_file
            with sqlite3.connect(db) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE users SET username=?, first_name=?, last_name=?, department=? WHERE id=?",
                    (username_field.value, first_name_field.value, last_name_field.value, department_field.value, user_id)
                )
                conn.commit()
            self.close_dialog()
            self.load_users()

        self.show_dialog(
            "Редактировать пользователя",
            [username_field, first_name_field, last_name_field, department_field],
            save_edit
        )

    def delete_user(self, user):
        user_id = user[0]

        def confirm_delete(ev):
            db = CompanyDB.db_file
            with sqlite3.connect(db) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
                conn.commit()
            self.close_dialog()
            self.load_users()

        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Удалить пользователя"),
            content=ft.Text(f"Вы уверены, что хотите удалить пользователя '{user[1]}'?"),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: self.close_dialog()),
                ft.TextButton("Удалить", on_click=confirm_delete),
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        self.page.dialog.open = True
        self.page.update()

    def show_dialog(self, title, fields, on_save):
        self.page.dialog = ft.AlertDialog(
            title=ft.Text(title),
            content=ft.Column(fields, tight=True),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: self.close_dialog()),
                ft.TextButton("Сохранить", on_click=on_save),
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        self.page.dialog.open = True
        self.page.update()

    def close_dialog(self):
        self.page.dialog.open = False
        self.page.update()

    def create_edit_user_handler(self, user):
        return lambda e: self.edit_user(user)

    def create_delete_user_handler(self, user):
        return lambda e: self.delete_user(user)
