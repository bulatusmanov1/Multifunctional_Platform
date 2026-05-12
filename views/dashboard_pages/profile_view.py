import flet as ft

class ProfileView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True
        self.alignment = ft.MainAxisAlignment.CENTER
        self.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.load_profile()

    def load_profile(self):
        user = self.page.client_storage.get("user")

        field_names = [
            "ID",
            "Логин",
            "Пароль",
            "Имя",
            "Фамилия",
            "Дата создания",
            "Последний вход",
            "Последний выход",
            "Отдел",
            "Уровень доступа",
            "Ключ",
        ]

        if not user:
            self.controls.append(ft.Text("Нет данных пользователя", style="headlineMedium"))
        else:
            self.controls.append(ft.Text("Профиль пользователя", style="headlineLarge"))

            for field_name, value in zip(field_names, user):
                self.controls.append(
                    ft.Row(
                        [
                            ft.Text(f"{field_name}:", weight="bold"),
                            ft.Text(str(value)),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    )
                )

        self.page.update()
