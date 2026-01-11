# main.py
"""
Главный файл приложения MOPAC Processor
Обновленная модульная структура
"""

import os
import sys

# Добавляем текущую директорию в путь для импортов
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
import tkinter as tk

def main():
    """Точка входа в приложение"""
    try:
        root = tk.Tk()
        app = MainWindow(root)
        root.mainloop()
    except Exception as e:
        print(f"Ошибка запуска приложения: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()