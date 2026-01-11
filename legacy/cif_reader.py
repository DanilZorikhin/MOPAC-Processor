# legacy/cif_reader.py
"""
Чтение файлов .cif с правильным преобразованием координат для любых кристаллических систем
"""

import os
import re
import math
import numpy as np
from typing import List, Tuple, Dict

def fractional_to_cartesian_matrix(
    u: float, v: float, w: float,
    a: float, b: float, c: float,
    alpha: float, beta: float, gamma: float
) -> Tuple[float, float, float]:
    """
    Правильное преобразование дробных координат в декартовы для ЛЮБОЙ кристаллической системы.
    Использует матрицу преобразования на основе метрического тензора.
    """
    # Переводим углы в радианы
    alpha_rad = math.radians(alpha)
    beta_rad = math.radians(beta)
    gamma_rad = math.radians(gamma)
    
    # Вычисляем тригонометрические функции
    cos_alpha = math.cos(alpha_rad)
    cos_beta = math.cos(beta_rad)
    cos_gamma = math.cos(gamma_rad)
    sin_alpha = math.sin(alpha_rad)
    sin_beta = math.sin(beta_rad)
    sin_gamma = math.sin(gamma_rad)
    
    # Вычисляем объем элементарной ячейки
    volume = a * b * c * math.sqrt(
        1 - cos_alpha**2 - cos_beta**2 - cos_gamma**2 + 
        2 * cos_alpha * cos_beta * cos_gamma
    )
    
    # Вычисляем матрицу преобразования (стандартная формула)
    # Матрица A = [[a_x, b_x, c_x],
    #              [a_y, b_y, c_y],
    #              [a_z, b_z, c_z]]
    
    # Для ортогональной системы (alpha=beta=gamma=90°):
    # a_x = a, b_x = 0, c_x = 0
    # a_y = 0, b_y = b, c_y = 0
    # a_z = 0, b_z = 0, c_z = c
    
    # Для общей триклинной системы:
    a_x = a
    a_y = 0
    a_z = 0
    
    b_x = b * cos_gamma
    b_y = b * sin_gamma
    b_z = 0
    
    c_x = c * cos_beta
    c_y = c * (cos_alpha - cos_beta * cos_gamma) / sin_gamma
    c_z = volume / (a * b * sin_gamma)
    
    # Проверка для орторомбической системы (упрощение)
    if alpha == 90 and beta == 90 and gamma == 90:
        b_x = 0
        c_x = 0
        c_y = 0
    
    # Преобразование координат
    x = a_x * u + b_x * v + c_x * w
    y = a_y * u + b_y * v + c_y * w
    z = a_z * u + b_z * v + c_z * w
    
    return x, y, z

def parse_cell_parameters(lines: List[str]) -> Dict[str, float]:
    """
    Парсит ВСЕ параметры элементарной ячейки из .cif файла
    """
    params = {
        'a': 1.0, 'b': 1.0, 'c': 1.0,
        'alpha': 90.0, 'beta': 90.0, 'gamma': 90.0,
        'volume': 1.0
    }
    
    for line in lines:
        stripped = line.strip()
        
        if stripped.startswith('_cell_length_a'):
            try:
                params['a'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_length_b'):
            try:
                params['b'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_length_c'):
            try:
                params['c'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_angle_alpha'):
            try:
                params['alpha'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_angle_beta'):
            try:
                params['beta'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_angle_gamma'):
            try:
                params['gamma'] = float(stripped.split()[1])
            except:
                pass
        elif stripped.startswith('_cell_volume'):
            try:
                params['volume'] = float(stripped.split()[1])
            except:
                pass
    
    return params

def read_cif_atoms(path: str) -> List[Tuple[str, float, float, float]]:
    """
    Основная функция чтения атомов из .cif файла
    """
    atoms = []
    
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        raise ValueError(f"Не удалось прочитать файл {path}: {e}")
    
    # 1. Читаем параметры ячейки
    cell_params = parse_cell_parameters(lines)
    print(f"DEBUG: Параметры ячейки: a={cell_params['a']}, b={cell_params['b']}, c={cell_params['c']}")
    print(f"DEBUG: Углы: alpha={cell_params['alpha']}, beta={cell_params['beta']}, gamma={cell_params['gamma']}")
    
    # 2. Находим и читаем таблицу атомов
    atom_lines = []
    
    # Ищем начало таблицы атомов
    atom_section_start = -1
    for i, line in enumerate(lines):
        if '_atom_site_fract_x' in line or '_atom_site_type_symbol' in line:
            atom_section_start = i
            break
    
    if atom_section_start != -1:
        # Находим конец таблицы атомов (следующий loop_ или конец файла)
        for i in range(atom_section_start, len(lines)):
            line = lines[i].strip()
            if line.startswith('loop_') and i > atom_section_start:
                break
            if line and not line.startswith('_'):
                atom_lines.append(line)
    
    print(f"DEBUG: Найдено строк с атомами: {len(atom_lines)}")
    
    # 3. Обрабатываем найденные атомы
    for line in atom_lines:
        parts = line.split()
        
        if len(parts) >= 5:
            try:
                atom_symbol = parts[1]
                
                # Преобразуем строки в числа
                u = float(parts[2])
                v = float(parts[3])
                w = float(parts[4])
                
                # ВАЖНО: Правильное приведение дробных координат к диапазону [0, 1)
                # Для отрицательных чисел нужно правильно применять modulo
                u = u - math.floor(u)
                v = v - math.floor(v)
                w = w - math.floor(w)
                
                # Альтернативный способ:
                # u = (u % 1.0 + 1.0) % 1.0
                # v = (v % 1.0 + 1.0) % 1.0
                # w = (w % 1.0 + 1.0) % 1.0
                
                print(f"DEBUG: Дробные координаты: {atom_symbol} u={u:.6f}, v={v:.6f}, w={w:.6f}")
                
                # Преобразуем в декартовы координаты
                x, y, z = fractional_to_cartesian_matrix(
                    u, v, w,
                    cell_params['a'], cell_params['b'], cell_params['c'],
                    cell_params['alpha'], cell_params['beta'], cell_params['gamma']
                )
                
                print(f"DEBUG: Декартовы координаты: {atom_symbol} x={x:.6f}, y={y:.6f}, z={z:.6f}")
                
                atoms.append((atom_symbol, x, y, z))
                
            except (ValueError, IndexError) as e:
                print(f"WARNING: Не удалось обработать строку: {line}")
                print(f"         Ошибка: {e}")
                continue
    
    if not atoms:
        raise ValueError(f"Не удалось найти атомные координаты в файле {path}")
    
    print(f"DEBUG: Итоговое количество атомов: {len(atoms)}")
       
    return atoms

def convert_cif_file(
    input_path: str,
    output_dir: str,
    mode: str,
    charge: int,
    include_charge: bool,
    custom_params: str,
    title: str
) -> str:
    """
    Конвертирует .cif файл в .mop файл
    """
    try:
        from legacy.converters import build_header_line, get_coord_flag, generate_mop_text
    except ImportError:
        from converters import build_header_line, get_coord_flag, generate_mop_text
    
    atoms = read_cif_atoms(input_path)
    header = build_header_line(mode, charge, include_charge, custom_params)
    flag = get_coord_flag(mode)
    mop_text = generate_mop_text(atoms, header, title, flag)
    
    basename = os.path.splitext(os.path.basename(input_path))[0]
    out_path = os.path.join(output_dir, basename + ".mop")
    
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(mop_text)
    
    return out_path