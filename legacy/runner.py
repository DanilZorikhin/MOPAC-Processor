# legacy/runner.py
"""
Запуск MOPAC с возможностью остановки и проверкой завершения
"""

import os
import subprocess
import platform
import time
from typing import Tuple

class MOPACRunner:
    def __init__(self):
        self.current_process = None
        self.stop_flag = False
    
    def run_mopac_file(self, path: str) -> Tuple[bool, str]:
        """
        Запускает MOPAC для указанного файла с возможностью остановки.
        """
        self.stop_flag = False
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            return False, f"Файл не найден: {path}"

        if not path.lower().endswith('.mop'):
            return False, "Файл должен иметь расширение .mop"

        out_file = os.path.splitext(path)[0] + '.out'
        
        # Если выходной файл уже существует, удаляем его
        if os.path.exists(out_file):
            try:
                os.remove(out_file)
            except Exception as e:
                return False, f"Не удалось удалить старый .out файл: {e}"

        system = platform.system()

        try:
            if system == "Windows":
                # Флаги для скрытия окна на Windows
                CREATE_NO_WINDOW = 0x08000000
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
                self.current_process = subprocess.Popen(
                    ["mopac", path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    startupinfo=startupinfo,
                    creationflags=CREATE_NO_WINDOW
                )
            else:
                self.current_process = subprocess.Popen(
                    ["mopac", path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )

            # Ожидание завершения с проверкой флага остановки
            while True:
                if self.stop_flag:
                    self.current_process.terminate()
                    return False, "Остановлено пользователем"
                
                return_code = self.current_process.poll()
                if return_code is not None:
                    break
                
                time.sleep(0.05)
            
            # Проверяем результат
            if return_code != 0:
                stderr_output = ""
                try:
                    stderr_output = self.current_process.stderr.read().decode('utf-8', errors='ignore')[:200]
                except:
                    pass
                return False, f"MOPAC завершился с ошибкой (код {return_code}): {stderr_output}"

            if not os.path.exists(out_file):
                return False, "Выходной файл .out не создан"

            # Проверяем КОНЕЦ файла на наличие "== MOPAC DONE =="
            try:
                # Читаем только последние 200 байт файла
                with open(out_file, 'rb') as f:
                    f.seek(-200, 2)  # Перемещаемся к концу файла
                    content_end = f.read().decode('utf-8', errors='ignore')
                
                if "== MOPAC DONE ==" in content_end:
                    return True, "Расчет успешно завершен"
                else:
                    return False, "Расчет не завершился корректно (отсутствует маркер завершения MOPAC)"
                    
            except Exception as e:
                return False, f"Ошибка при чтении выходного файла: {e}"

        except FileNotFoundError:
            return False, "MOPAC не найден. Убедитесь, что MOPAC установлен и добавлен в PATH"
        except Exception as e:
            return False, f"Не удалось запустить MOPAC: {e}"
        finally:
            self.current_process = None
    
    def stop_current_process(self):
        """Останавливает текущий процесс MOPAC"""
        self.stop_flag = True
        if self.current_process:
            try:
                self.current_process.terminate()
                # Даем процессу немного времени на завершение
                for _ in range(10):  # Максимум 0.5 секунды ожидания
                    if self.current_process.poll() is not None:
                        break
                    time.sleep(0.05)
                
                # Если процесс все еще жив, принудительно убиваем его
                if self.current_process.poll() is None:
                    self.current_process.kill()
            except:
                pass