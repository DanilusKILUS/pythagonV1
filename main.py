# main.py
import flet as ft
from interpreter import PythagonInterpreter, PythagonError
from project_manager import ProjectManager
from examples import EXAMPLES
import os
import datetime
import zipfile
from stdlib import PYTHAGON_STDLIB

PROJECT_ICON = "🔥"

def main(page: ft.Page):
    page.title = "Pythagon IDE"
    page.window_width = 1200
    page.window_height = 800
    page.theme_mode = ft.ThemeMode.DARK

    interp = PythagonInterpreter()
    pm = ProjectManager()

    editor = ft.TextField(
        expand=True,
        multiline=True,
        min_lines=20,
        text_style=ft.TextStyle(font_family="Consolas", size=13),
        filled=True,
        bgcolor="#2C3E50",
        color="#ECF0F1",
        label="Редактор Pythagon"
    )
    output = ft.TextField(
        expand=True,
        multiline=True,
        min_lines=8,
        read_only=True,
        text_style=ft.TextStyle(font_family="Consolas", size=12),
        filled=True,
        bgcolor="#1E272E",
        color="#2ECC71",
        label="Вывод"
    )

    project_name = ft.TextField(label="Имя проекта", width=300)

    # список проектов
    projects_list = ft.ListView(expand=True, spacing=5)

    def load_projects():
        projects_list.controls.clear()
        for name in pm.list_projects():
            btn = ft.ElevatedButton(f"{PROJECT_ICON} {name}",
                                    on_click=lambda e, n=name: load_project(n))
            projects_list.controls.append(btn)
        page.update()

    def load_project(name: str):
        code = pm.load(name)
        if code is None:
            output.value = f"Проект {name} не найден"
        else:
            editor.value = code
            output.value = f"Проект {name} загружен"
        page.update()

    def save_project(e):
        name = project_name.value.strip()
        if not name:
            output.value = "Введите имя проекта в поле 'Имя проекта'."
            page.update()
            return
        pm.save(name, editor.value)
        output.value = f"Проект '{name}' сохранён ({datetime.datetime.now().isoformat()})"
        load_projects()
        page.update()

    def run_code(e):
        code = editor.value
        try:
            res = interp.execute(code)
            output.value = "🚀 Запуск...\n" + res
        except PythagonError as ex:
            output.value = f"❌ Ошибка: {ex}"
        except Exception as ex:
            output.value = f"❌ Непредвиденная ошибка: {ex}"
        page.update()

    def clear_output(e=None):
        output.value = ""
        page.update()

    def insert_example(e):
        name = examples_dropdown.value
        if not name:
            return
        editor.value = EXAMPLES.get(name, "")
        page.update()

    def use_list_lib(e):
        # показать доступные stdlib
        lib_name = lib_dropdown.value
        if not lib_name:
            return
        try:
            interp._use_lib(lib_name)
            output.value = f"Библиотека '{lib_name}' загружена."
        except Exception as ex:
            output.value = f"Ошибка при загрузке библиотеки: {ex}"
        page.update()

    def export_project(e):
        name = project_name.value.strip()
        if not name:
            output.value = "Введите имя проекта для экспорта."
            page.update()
            return
        zip_name = ft.file_picker.save_file_dialog(title="Сохранить проект как ZIP", suggested_filename=f"{name}.zip")
        # flet file dialog usage may require different approach; fallback to writing in base dir
        zip_path = os.path.join(pm.base_dir, f"{name}.zip")
        ok = pm.export_zip(name, zip_path)
        if ok:
            output.value = f"Проект экспортирован в {zip_path}"
        else:
            output.value = "Не удалось экспортировать проект (проверьте имя)."
        page.update()

    # UI элементы
    run_btn = ft.ElevatedButton("▶️ Запустить (F5)", on_click=run_code)
    save_btn = ft.ElevatedButton("💾 Сохранить проект", on_click=save_project)
    clear_btn = ft.ElevatedButton("🧹 Очистить вывод", on_click=clear_output)
    examples_dropdown = ft.Dropdown(
        label="Примеры",
        options=[ft.dropdown.Option(k) for k in EXAMPLES.keys()],
        on_change=lambda e: None,
        width=300
    )
    insert_example_btn = ft.ElevatedButton("Вставить пример", on_click=insert_example)

    lib_dropdown = ft.Dropdown(
        label="Стандартные библиотеки (use)",
        options=[ft.dropdown.Option(k) for k in PYTHAGON_STDLIB.keys()],
        width=300
    )
    lib_load_btn = ft.ElevatedButton("use", on_click=use_list_lib)

    left_col = ft.Column(
        width=430,
        controls=[
            ft.Text("Проекты", weight=ft.FontWeight.BOLD),
            project_name,
            save_btn,
            ft.Divider(),
            ft.Text("Сохранённые проекты"),
            projects_list,
            ft.Divider(),
            ft.Row([lib_dropdown, lib_load_btn]),
            ft.Divider(),
            ft.Row([examples_dropdown, insert_example_btn]),
        ]
    )

    right_col = ft.Column(expand=True, controls=[
        ft.Row([run_btn, clear_btn]),
        editor,
        output
    ])

    page.add(ft.Row([left_col, ft.VerticalDivider(), right_col], expand=True))
    load_projects()

    # Горячие клавиши
    page.on_keyboard_event = lambda e: (
        run_code(None) if e.key == "F5" and e.type == "keydown" else None
    )

ft.app(target=main, view=ft.WEB_BROWSER)
