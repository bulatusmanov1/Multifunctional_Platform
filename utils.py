import flet as ft

def adaptive_field(field):
    """
    Адаптивная ширина до 400p
    """
    return ft.Container(
        content=field,
        width=400
    )

def centered_view(content):
    """
    Центрирование на экране и по вертикали и по горизонтали
    """
    return ft.Container(
        content=ft.Column(
            [ft.Container(
                content=ft.Column(
                    content,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True
                ),
                expand=True,
            )],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        ),
        expand=True,
        alignment=ft.alignment.center,
    )