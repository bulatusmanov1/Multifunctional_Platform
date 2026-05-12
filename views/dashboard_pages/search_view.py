import flet as ft
import shutil
import os
from Text_analysis.src.pipeline import pipeline
from Text_analysis.src.search import search
from Text_analysis.src.util.sbert import EMBEDDER

class SearchView(ft.Column):
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.expand = True

        user_data = self.page.client_storage.get("user")
        self.role = user_data[9]
        self.access_level = {"user": 1, "master": 2, "admin": 3}[self.role]

        self.doc_pools = ["user", "master", "admin"]
        self.pool_levels = {"user": 1, "master": 2, "admin": 3}

        self.selected_doc_index = ft.TextField(
            label="Введите номер документа для скачивания",
            width=200
        )

        self.download_button = ft.ElevatedButton(
            text="Скачать документ",
            icon=ft.icons.DOWNLOAD,
            on_click=self.download_document,
        )

        self.upload_button = ft.ElevatedButton(
            text="Загрузить документ",
            icon=ft.icons.UPLOAD_FILE,
            on_click=self.upload_document,
        )

        self.pool_selector = ft.Dropdown(
            options=[
                ft.dropdown.Option(pool)
                for pool in self.doc_pools
                if self.pool_levels[pool] <= self.access_level
            ],
            value="user",
            width=200,
        )

        self.pipeline_button = ft.ElevatedButton(
            text="Выбрать пул",
            on_click=self.run_pipeline,
            icon=ft.icons.DOWNLOAD_FOR_OFFLINE,
        )

        self.search_field = ft.TextField(
            hint_text="Введите запрос для поиска...",
            expand=True,
        )

        self.search_button = ft.ElevatedButton(
            text="Поиск",
            icon=ft.icons.SEARCH,
            on_click=self.run_search,
        )

        self.results_list = ft.ListView(
            expand=True,
            spacing=10,
            auto_scroll=True,
        )

        self.results = []

        self.controls = [
            ft.Text("Поиск по документам", style="headlineMedium"),
            ft.Row([self.pool_selector, self.pipeline_button]),
            ft.Row([self.search_field, self.search_button]),
            ft.Text("Результаты поиска:", style="titleMedium"),
            ft.Container(
                content=self.results_list,
                border=ft.border.all(1, ft.colors.OUTLINE),
                border_radius=5,
                padding=10,
                expand=True,
            ),
            ft.Row([self.selected_doc_index, self.download_button]),
            ft.Row([self.upload_button]),
        ]

    def run_pipeline(self, e):
        selected_pool = self.pool_selector.value
        print(f"Выбран пул: {selected_pool}")
        if selected_pool == 'user':
            pipeline([i for i in range(10)], "size-512", "plain")
        elif selected_pool == 'master':
            pipeline([i for i in range(10, 40)], "size-512", "plain")
        elif selected_pool == 'admin':
            pipeline([i for i in range(81)], "size-512", "plain")
        else:
            pipeline([1, 2], "size-512", "plain")

    def remove_duplicate_documents(self, results):
        seen_documents = set()
        unique_results = []
        
        for result in results:
            document_id = result.payload.get("document")
            
            if document_id not in seen_documents:
                seen_documents.add(document_id)
                unique_results.append(result)
        
        return unique_results

    def run_search(self, e):
        query = self.search_field.value.strip()
        if not query:
            return
        self.results_list.controls.clear()

        embedding = EMBEDDER.encode(query)
        self.results = search(embedding, "size-512", "plain")
        self.results = self.remove_duplicate_documents(self.results)

        for idx, result in enumerate(self.results):
            content = result.payload.get("content", "[Пусто]")
            score = result.score
            document_id = result.payload.get("document", "Неизвестно")
            self.results_list.controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(f"Документ ID: {document_id}", weight="bold"),
                            ft.Text(f"Оценка совпадения: {score:.2f}"),
                            ft.Text(content[:500] + "..." if len(content) > 500 else content),
                        ],
                        spacing=5,
                    ),
                    padding=10,
                    border=ft.border.all(1, ft.colors.SURFACE_VARIANT),
                    border_radius=5,
                )
            )
        self.page.update()

    def download_document(self, e):
        try:
            idx = int(self.selected_doc_index.value)
            if 0 <= idx < len(self.results):
                document_id = self.results[idx].payload.get("document")
                source_file_path = f"Text_analysis/data/pdf/{document_id}.pdf"

                if os.path.exists(source_file_path):
                    save_dialog = ft.FilePicker(on_result=lambda res: self.save_file(res, source_file_path))
                    self.page.overlay.append(save_dialog)
                    save_dialog.save_file(
                        dialog_title="Сохранить документ как...",
                        file_name=f"{document_id}.pdf",
                        allowed_extensions=["pdf"]
                    )
                else:
                    self.show_error_dialog(f"Файл {source_file_path} не найден!")
            else:
                self.show_error_dialog("Неверный индекс документа.")
        except Exception as ex:
            self.show_error_dialog(str(ex))

    def save_file(self, result, source_file_path):
        if result.path:
            try:
                shutil.copy(source_file_path, result.path)
            except Exception as ex:
                self.show_error_dialog(f"Ошибка при копировании файла: {str(ex)}")

    def upload_document(self, e):
        upload_dialog = ft.FilePicker(on_result=self.save_uploaded_file)
        self.page.overlay.append(upload_dialog)
        upload_dialog.pick_files(
            allow_multiple=False,
            allowed_extensions=["pdf"]
        )

    def save_uploaded_file(self, result):
        if result.files:
            source_path = result.files[0].path
            if source_path and source_path.lower().endswith(".pdf"):
                try:
                    new_id = self.get_next_document_id()
                    target_path = f"Text_analysis/data/pdf/{new_id}.pdf"

                    os.makedirs(os.path.dirname(target_path), exist_ok=True)
                    shutil.copy(source_path, target_path)

                    self.show_info_dialog(f"Документ успешно загружен как {new_id}.pdf")
                except Exception as ex:
                    self.show_error_dialog(f"Ошибка при загрузке файла: {str(ex)}")
            else:
                self.show_error_dialog("Нужно выбрать файл формата PDF.")

    def get_next_document_id(self):
        pdf_folder = "Text_analysis/data/pdf/"
        existing_ids = []
        for filename in os.listdir(pdf_folder):
            if filename.endswith(".pdf"):
                name_part = filename[:-4]
                if name_part.isdigit():
                    existing_ids.append(int(name_part))
        return max(existing_ids, default=0) + 1

    def show_info_dialog(self, message: str):
        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Успех"),
            content=ft.Text(message)
        )
        self.page.dialog.open = True
        self.page.update()

    def show_error_dialog(self, message: str):
        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Ошибка"),
            content=ft.Text(message)
        )
        self.page.dialog.open = True
        self.page.update()
