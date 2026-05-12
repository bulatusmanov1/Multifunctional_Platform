import flet as ft
import sqlite3
from db import CompanyDB

class KeysView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True
        self.load_keys()

    def load_keys(self):
        self.controls.clear()

        self.keys_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Key ID")),
                ft.DataColumn(ft.Text("Key")),
                ft.DataColumn(ft.Text("Created At")),
                ft.DataColumn(ft.Text("Valid Until")),
                ft.DataColumn(ft.Text("Actions")),
            ],
            rows=[]
        )

        keys = self.get_keys()
        for key in keys:
            self.keys_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(key[0]))),
                        ft.DataCell(ft.Text(key[1])),
                        ft.DataCell(ft.Text(key[2])),
                        ft.DataCell(ft.Text(key[3])),
                        ft.DataCell(ft.Text(key[4])),
                        ft.DataCell(
                            ft.Row([
                                ft.IconButton(
                                    icon=ft.icons.EDIT,
                                    tooltip="Редактировать",
                                    on_click=self.edit_key(key)
                                ),
                                ft.IconButton(
                                    icon=ft.icons.DELETE,
                                    tooltip="Удалить",
                                    on_click=self.delete_key(key)
                                ),
                            ])
                        )
                    ]
                )
            )

        self.controls.append(ft.Text("Управление ключами", style="headlineMedium"))
        self.controls.append(
            ft.ElevatedButton(
                text="Добавить ключ",
                icon=ft.icons.ADD,
                on_click=self.add_key,
                bgcolor=ft.colors.PRIMARY_CONTAINER,
                color=ft.colors.ON_PRIMARY_CONTAINER,
            )
        )
        self.controls.append(self.keys_table)
        self.page.update()

    def get_keys(self):
        db = CompanyDB.db_file
        with sqlite3.connect(db) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM keys")
            return cursor.fetchall()

    def add_key(self, e):
        key_id_field = ft.TextField(label="Key ID", width=300)
        key_value_field = ft.TextField(label="Key", width=300)
        valid_until_field = ft.TextField(label="Valid Until (YYYY-MM-DD)", width=300)

        def save_key(ev):
            db = CompanyDB.db_file
            with sqlite3.connect(db) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO keys (key_id, key, created_at, valid_until) VALUES (?, ?, CURRENT_TIMESTAMP, ?)",
                    (key_id_field.value, key_value_field.value, valid_until_field.value)
                )
                conn.commit()
            self.close_dialog()
            self.load_keys()

        self.show_dialog(
            "Добавить ключ",
            [key_id_field, key_value_field, valid_until_field],
            save_key
        )

    def edit_key(self, key):
        key_id = key[0]
        key_id_field = ft.TextField(label="Key ID", value=key[1], width=300)
        key_value_field = ft.TextField(label="Key", value=key[2], width=300)
        valid_until_field = ft.TextField(label="Valid Until (YYYY-MM-DD)", value=key[4], width=300)

        def save_edit(ev):
            db = CompanyDB.db_file
            with sqlite3.connect(db) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE keys SET key_id=?, key=?, valid_until=? WHERE id=?",
                    (key_id_field.value, key_value_field.value, valid_until_field.value, key_id)
                )
                conn.commit()
            self.close_dialog()
            self.load_keys()

        self.show_dialog(
            "Редактировать ключ",
            [key_id_field, key_value_field, valid_until_field],
            save_edit
        )

    def delete_key(self, key):
        key_id = key[0]

        def confirm_delete(ev):
            db = CompanyDB.db_file
            with sqlite3.connect(db) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM keys WHERE id=?", (key_id,))
                conn.commit()
            self.close_dialog()
            self.load_keys()

        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Удалить ключ"),
            content=ft.Text(f"Вы уверены, что хотите удалить ключ '{key[1]}'?"),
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

    def create_edit_key_handler(self, key):
        return lambda e: self.edit_key(key)

    def create_delete_key_handler(self, key):
        return lambda e: self.delete_key(key)
