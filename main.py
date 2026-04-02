import tkinter as tk
from tkinter import filedialog
import os
import tarfile
from datetime import datetime
import sys
import string
import re


# --- функции ---
BACKUP_DIR_DEFAULT = os.path.expanduser("~/backup")


def get_drives():

    return [f"{l}:\\" for l in string.ascii_uppercase if os.path.exists(f"{l}:\\")]


def show_dir(path):
    print(f"\n📁 {path}\n")
    try:
        entries = list(os.scandir(path))
    except PermissionError:
        print("❌ Нет доступа к этой папке")
        return []

    for i, e in enumerate(entries, 1):
        icon = "📁" if e.is_dir() else "📄"
        print(f"{i}) {icon} {e.name}")

    print("\nКоманды:")
    print("  номер номер ...      — добавить выбранные элементы (файлы/папки) или зайти в папку")
    print("  f номер номер ...    — добавить выбранные файлы")
    print("  b                    — добавить текущую папку")
    print("  ..                   — на уровень выше")
    print("  q                    — закончить выбор и перейти к сохранению")
    return entries


def generate_backup_name(items):
    date_str = datetime.now().strftime("%Y-%m-%d_%H-%M")
    if not items:
        base = "backup"
    else:
        base = os.path.basename(items[0])
        base = "".join(c if c.isalnum() else "_" for c in base)
    return f"{base}_{date_str}.tar.gz"


def backup_selected(items, save_path):
    os.makedirs(save_path, exist_ok=True)
    archive_name = generate_backup_name(items)
    archive_path = os.path.join(save_path, archive_name)
    with tarfile.open(archive_path, "w:gz") as tar:
        for item in set(items):
            tar.add(item, arcname=os.path.basename(item))
    print("\n Бэкап создан:")
    print(archive_path)


def choose_save_path():
    """ выбор места для сохранения"""
    print("\nВыберите диск для сохранения бэкапа:")
    drives = get_drives()
    for i, d in enumerate(drives, 1):
        print(f"{i}) {d}")
    print(f"{len(drives)+1}) Ввести путь вручную")

    choice = input("\nНомер диска: ").strip()
    if not choice.isdigit():
        print("Некорректный ввод, используется папка по умолчанию")
        return BACKUP_DIR_DEFAULT

    idx = int(choice) - 1
    if idx < 0 or idx > len(drives):
        print("Некорректный выбор, используется папка по умолчанию")
        return BACKUP_DIR_DEFAULT

    if idx == len(drives):

        path = input("Введите путь: ").strip()
        if not path:
            return BACKUP_DIR_DEFAULT
        return path
    else:
        return drives[idx]

SKIP_EXTENSIONS = {".tmp", ".temp"}
SKIP_FILENAMES = {"Thumbs.db", "desktop.ini"}
SKIP_DIRS = {"System Volume Information", "__pycache__", ".git", "node_modules"}
SKIP_PATTERNS = [r"^~\$.*", r".*\.log$"]

def should_skip(path):
    name = os.path.basename(path)
    if os.path.isdir(path) and name in SKIP_DIRS:
        return True
    if os.path.isfile(path):
        ext = os.path.splitext(name)[1].lower()
        if ext in SKIP_EXTENSIONS or name in SKIP_FILENAMES:
            return True
    return False


# главный цикл
while True:
    # выбор диска для навигации
    drives = get_drives()
    if not drives:
        sys.exit("Диски не найдены")

    print("\nВыберите диск для навигации:")
    for i, d in enumerate(drives, 1):
        print(f"{i}) {d}")

    choice = input("\nНомер диска: ").strip()
    if not choice.isdigit():
        continue
    idx = int(choice) - 1
    if idx < 0 or idx >= len(drives):
        continue

    current_path = drives[idx]
    selected_items = []

    while True:
        entries = show_dir(current_path)
        cmd = input("\n> ").strip()

        if cmd == "q":
            break
        elif cmd == "b":
            selected_items.append(current_path)
            print(f"✅ Папка добавлена: {current_path}")
        elif cmd == "..":
            parent = os.path.dirname(current_path.rstrip("\\"))
            if parent:
                current_path = parent + "\\"
        elif cmd.startswith("f "):
            nums = cmd[2:].split()
            for num in nums:
                if num.isdigit():
                    idx = int(num) - 1
                    if 0 <= idx < len(entries) and entries[idx].is_file():
                        selected_items.append(entries[idx].path)
                        print(f"✅ Файл добавлен: {entries[idx].name}")
                    else:
                        print(f"❌ {num} — это не файл или неверный номер")
        elif all(x.isdigit() for x in cmd.split()):
            for num in cmd.split():
                idx = int(num) - 1
                if 0 <= idx < len(entries):
                    entry = entries[idx]
                    if entry.is_dir():
                        current_path = entry.path
                        print(f"📁 Переход в папку: {entry.name}")
                    elif entry.is_file():
                        selected_items.append(entry.path)
                        print(f"✅ Файл добавлен: {entry.name}")
                else:
                    print(f"❌ {num} — неверный номер")
        else:
            print("❌ Неизвестная команда")

    if not selected_items:
        print("Ничего не выбрано для бэкапа. Начнём заново.")
        continue

    # выбор места сохранения
    save_path = choose_save_path()
    backup_selected(selected_items, save_path)

    again = input("\nСделать ещё один бэкап? (y/n): ").strip().lower()
    if again != "y":
        print("Выход.")
        break