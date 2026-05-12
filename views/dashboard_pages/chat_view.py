import flet as ft

class Message():
    def __init__(self, user: str, text: str, message_type: str):
        self.user = user
        self.text = text
        self.message_type = message_type

class ChatMessage(ft.Row):
    def __init__(self, message: Message):
        super().__init__()
        self.vertical_alignment = "start"
        self.controls = [
            ft.CircleAvatar(
                content=ft.Text(self.get_initials(message.user)),
                color=ft.colors.WHITE,
                bgcolor=self.get_avatar_color(message.user),
            ),
            ft.Column(
                [
                    ft.Text(message.user, weight="bold"),
                    ft.Text(message.text, selectable=True),
                ],
                tight=True,
                spacing=5,
            ),
        ]

    def get_initials(self, user: str):
        return user[:1].capitalize()

    def get_avatar_color(self, user: str):
        colors_lookup = [
            ft.colors.AMBER, ft.colors.BLUE, ft.colors.BROWN, ft.colors.CYAN,
            ft.colors.GREEN, ft.colors.INDIGO, ft.colors.LIME, ft.colors.ORANGE,
            ft.colors.PINK, ft.colors.PURPLE, ft.colors.RED, ft.colors.TEAL,
            ft.colors.YELLOW,
        ]
        return colors_lookup[hash(user) % len(colors_lookup)]

class ChatView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True

        user_data = self.page.client_storage.get("user")
        self.user = f"{user_data[3]} {user_data[4]}, {user_data[8]}"
        self.access_level = {"user": 1, "master": 2, "admin": 3}[user_data[9]]

        self.chat_names = ["user chat", "master chat", "admin chat"]
        self.chat_levels = {"user chat": 1, "master chat": 2, "admin chat": 3}

        chat_histories = self.page.session.get("chat_histories")
        if chat_histories is None:
            chat_histories = {name: [] for name in self.chat_names}
            self.page.session.set("chat_histories", chat_histories)

        self.chat_selector = ft.Dropdown(
            options=[
                ft.dropdown.Option(name)
                for name in self.chat_names
                if self.chat_levels[name] <= self.access_level
            ],
            value="user chat",
            on_change=self.chat_changed,
        )

        self.current_chat = self.chat_selector.value

        self.chat = ft.ListView(
            expand=True,
            spacing=10,
            auto_scroll=True,
        )

        self.emoji_list = ft.Dropdown(
            on_change=self.dropdown_changed,
            options=[ft.dropdown.Option(e) for e in ["😃", "😊", "😂", "🤔", "😭", "😉", "🤩", "🥰", "😎", "❤️", "🔥", "✅"]],
            width=50,
            value="😃",
            alignment=ft.alignment.center,
            border_color=ft.colors.AMBER,
            color=ft.colors.AMBER,
        )

        self.new_message = ft.TextField(
            hint_text="Напишите сообщение...",
            autofocus=True,
            shift_enter=True,
            min_lines=1,
            max_lines=5,
            filled=True,
            expand=True,
            on_submit=self.send_message_click,
        )

        self.page.pubsub.subscribe(self.on_message)

        self.controls = [
            ft.Text("Чат", style="headlineMedium"),
            self.chat_selector,
            ft.Container(
                content=self.chat,
                border=ft.border.all(1, ft.colors.OUTLINE),
                border_radius=5,
                padding=10,
                expand=True,
            ),
            ft.Row(
                controls=[
                    self.emoji_list,
                    self.new_message,
                    ft.IconButton(
                        icon=ft.icons.SEND_ROUNDED,
                        tooltip="Отправить сообщение",
                        on_click=self.send_message_click,
                    ),
                ],
            ),
        ]

        self.load_history()

    def dropdown_changed(self, e):
        self.new_message.value = (self.new_message.value or "") + self.emoji_list.value
        self.page.update()

    def send_message_click(self, e):
        if self.new_message.value.strip():
            message = Message(
                user=self.user,
                text=self.new_message.value,
                message_type=f"chat_{self.current_chat}",
            )
            self.page.pubsub.send_all(message)
            self.new_message.value = ""
            self.page.update()

    def on_message(self, message: Message):
        if message.message_type == f"chat_{self.current_chat}":
            m = ChatMessage(message)
            chat_histories = self.page.session.get("chat_histories")
            chat_histories[self.current_chat].append(message)
            self.page.session.set("chat_histories", chat_histories)
            self.chat.controls.append(m)
            self.page.update()

    def chat_changed(self, e):
        self.current_chat = self.chat_selector.value
        self.load_history()

    def load_history(self):
        self.chat.controls.clear()
        chat_histories = self.page.session.get("chat_histories")
        for msg in chat_histories[self.current_chat]:
            self.chat.controls.append(ChatMessage(msg))
        self.page.update()
