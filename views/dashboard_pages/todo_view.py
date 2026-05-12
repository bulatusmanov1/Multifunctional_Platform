import flet as ft
from datetime import datetime
import uuid


class TodoView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True

        user_data = self.page.client_storage.get("user")
        self.user_name = f"{user_data[3]} {user_data[4]}"
        self.user_full = f"{self.user_name}, {user_data[8]}"
        self.role = user_data[9]
        self.access_level = {"user": 1, "master": 2, "admin": 3}[self.role]

        self.roles_by_level = {1: "user", 2: "master", 3: "admin"}
        self.levels_by_role = {"user": 1, "master": 2, "admin": 3}

        if self.page.session.get("todo_tasks") is None:
            self.page.session.set("todo_tasks", [])

        self.tasks = self.page.session.get("todo_tasks")

        self.task_input = ft.TextField(
            hint_text="Введите задачу...",
            expand=True,
            on_submit=self.add_task
        )

        self.level_selector = ft.Dropdown(
            label="Уровень доступа",
            value=self.roles_by_level[self.access_level],
            options=[
                ft.dropdown.Option(self.roles_by_level[lvl])
                for lvl in range(1, self.access_level + 1)
            ],
            width=150
        )

        self.add_button = ft.IconButton(icon=ft.icons.ADD, on_click=self.add_task)

        self.task_list = ft.ListView(expand=True, spacing=10, auto_scroll=True)

        self.controls = [
            ft.Text("📋 Список задач", style="headlineMedium"),
            ft.Row([self.task_input, self.level_selector, self.add_button]),
            self.task_list
        ]

        self.load_tasks()

    def add_task(self, e):
        text = self.task_input.value.strip()
        selected_role = self.level_selector.value
        if text and selected_role:
            task = {
                "id": str(uuid.uuid4()),
                "author": self.user_full,
                "author_level": self.levels_by_role[selected_role],
                "text": text,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "comments": [],
            }
            self.tasks.append(task)
            self.page.session.set("todo_tasks", self.tasks)
            self.task_input.value = ""
            self.load_tasks()
            self.page.update()

    def delete_task(self, e, task_id):
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        self.page.session.set("todo_tasks", self.tasks)
        self.load_tasks()
        self.page.update()

    def add_comment(self, e, task_id, comment_input):
        comment_text = comment_input.value.strip()
        if comment_text:
            for task in self.tasks:
                if task["id"] == task_id:
                    task["comments"].append({
                        "text": comment_text,
                        "author": self.user_full,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                    break
            self.page.session.set("todo_tasks", self.tasks)
            self.load_tasks()
            self.page.update()

    def load_tasks(self):
        self.task_list.controls.clear()

        for task in self.tasks:
            if self.access_level >= task["author_level"]:
                comments_column = ft.Column()
                for comment in task["comments"]:
                    comments_column.controls.append(
                        ft.Text(f"💬 {comment['author']} ({comment['timestamp']}): {comment['text']}", size=12)
                    )

                comment_input = ft.TextField(hint_text="Добавить комментарий", expand=True)
                add_comment_btn = ft.IconButton(
                    icon=ft.icons.SEND,
                    tooltip="Добавить комментарий",
                    on_click=lambda e, tid=task["id"], ci=comment_input: self.add_comment(e, tid, ci)
                )

                delete_btn = ft.IconButton(
                    icon=ft.icons.DELETE,
                    icon_color="red",
                    tooltip="Удалить задачу",
                    on_click=lambda e, tid=task["id"]: self.delete_task(e, tid)
                ) if (task["author"] == self.user_full or self.role == "admin") else None

                row = ft.Container(
                    content=ft.Column([
                        ft.ListTile(
                            title=ft.Text(task["text"]),
                            subtitle=ft.Text(f"{task['author']} • {task['timestamp']} • Доступ: {self.roles_by_level[task['author_level']]}"),
                            trailing=delete_btn,
                        ),
                        comments_column,
                        ft.Row([comment_input, add_comment_btn])
                    ], spacing=5),
                    padding=10,
                    border=ft.border.all(1),
                    border_radius=10
                )

                self.task_list.controls.append(row)
