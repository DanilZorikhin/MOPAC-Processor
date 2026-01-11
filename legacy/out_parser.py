# out_parser.py
import re
import openpyxl
import os
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Словарь для преобразования 3-буквенных кодов аминокислот в 1-буквенные
AA_3_TO_1 = {
    'Ala': 'A', 'Arg': 'R', 'Asn': 'N', 'Asp': 'D', 'Cys': 'C',
    'Gln': 'Q', 'Glu': 'E', 'Gly': 'G', 'His': 'H', 'Ile': 'I',
    'Leu': 'L', 'Lys': 'K', 'Met': 'M', 'Phe': 'F', 'Pro': 'P',
    'Ser': 'S', 'Thr': 'T', 'Trp': 'W', 'Tyr': 'Y', 'Val': 'V'
}

def convert_aa_name(filename):
    """
    Преобразует название файла в сокращенное обозначение аминокислот.
    Пример: 'Pro-Lys_charged' -> 'PK+'
    """
    # Удаляем расширение файла
    name = os.path.splitext(os.path.basename(filename))[0]
    
    # Обрабатываем суффиксы
    if name.endswith('_charged'):
        name = name[:-8]  # удаляем '_charged'
        suffix = '+'
    elif name.endswith('_neutral'):
        name = name[:-8]  # удаляем '_neutral'
        suffix = ''
    else:
        suffix = ''
    
    # Разделяем на части по дефисам и преобразуем
    parts = name.split('-')
    converted_parts = []
    
    for part in parts:
        # Пробуем найти 3-буквенный код в словаре
        if part in AA_3_TO_1:
            converted_parts.append(AA_3_TO_1[part])
        else:
            # Если не нашли, оставляем как есть
            converted_parts.append(part)
    
    # Собираем результат
    result = ''.join(converted_parts) + suffix
    return result

# Полный список ключей, которые должны вернуться в GUI.
FIELDS = [
    ("compound", "Соединение"),
    ("aa_short_name", "Соединение сокр."),  # НОВАЯ КОЛОНКА
    ("heat_formation", "Heat of formation (kcal/mol)"),
    ("cosmo_volume", "COSMO volume (Å³)"),
    ("ionization_potential", "Ionization potential (eV)"),
    ("homo", "HOMO energy (eV)"),
    ("lumo", "LUMO energy (eV)"),
    ("homo_lumo_gap", "HOMO-LUMO gap (eV)"),
    ("alpha_somo", "Alpha SOMO (eV)"),
    ("alpha_lumo", "Alpha LUMO (eV)"),
    ("alpha_gap", "Alpha gap (eV)"),
    ("beta_somo", "Beta SOMO (eV)"),
    ("beta_lumo", "Beta LUMO (eV)"),
    ("beta_gap", "Beta gap (eV)"),
    ("molecular_weight", "Molecular weight"),
    ("dipole_point_chg_total", "Dipole point-chg"),
    ("dipole_hybrid_total", "Dipole hybrid"),
    ("dipole_sum_total", "Dipole sum"),
]


def parse_out_file(path):
    """
    Парсит MOPAC .out файл.
    Возвращает:
        (True, {dict}) если успешно
        (False, "ошибка") если нет
    """

    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    except Exception as e:
        return False, f"Ошибка чтения файла: {e}"

    data = {}

    # ДОБАВЛЯЕМ ПРЕОБРАЗОВАНИЕ НАЗВАНИЯ АМИНОКИСЛОТ
    data["aa_short_name"] = convert_aa_name(path)

    # -------------------------------
    # 1) FINAL HEAT OF FORMATION
    # -------------------------------
    m = re.search(r"FINAL HEAT OF FORMATION\s+=\s+([-+]?\d*\.\d+)\s+KCAL/MOL", text)
    data["heat_formation"] = float(m.group(1)) if m else None

    # -------------------------------
    # 2) COSMO VOLUME
    # -------------------------------
    m = re.search(r"COSMO VOLUME\s+=\s+([-+]?\d*\.\d+)\s+CUBIC ANGSTROMS", text)
    data["cosmo_volume"] = float(m.group(1)) if m else None

    # -------------------------------
    # 3) IONIZATION POTENTIAL
    # -------------------------------
    m = re.search(r"IONIZATION POTENTIAL\s+=\s+([-+]?\d*\.\d+)\s+EV", text)
    data["ionization_potential"] = float(m.group(1)) if m else None

    # -------------------------------
    # 4) HOMO / LUMO energies
    # -------------------------------
    m = re.search(r"HOMO LUMO ENERGIES \(EV\)\s+=\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)", text)
    if m:
        homo = float(m.group(1))
        lumo = float(m.group(2))
        data["homo"] = homo
        data["lumo"] = lumo
        data["homo_lumo_gap"] = lumo - homo
    else:
        data["homo"] = None
        data["lumo"] = None
        data["homo_lumo_gap"] = None

    # -------------------------------
    # 5) ALPHA / BETA SOMO/LUMO — из eigenvalues
    # -------------------------------
    # ALPHA SOMO LUMO
    alpha_match = re.search(r'ALPHA SOMO LUMO \(EV\)\s+=\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)', text)
    if alpha_match:
        alpha_somo = float(alpha_match.group(1))
        alpha_lumo = float(alpha_match.group(2))
        data["alpha_somo"] = alpha_somo
        data["alpha_lumo"] = alpha_lumo
        data["alpha_gap"] = alpha_lumo - alpha_somo
    else:
        data["alpha_somo"] = None
        data["alpha_lumo"] = None
        data["alpha_gap"] = None

    # BETA SOMO LUMO
    beta_match = re.search(r'BETA  SOMO LUMO \(EV\)\s+=\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)', text)
    if beta_match:
        beta_somo = float(beta_match.group(1))
        beta_lumo = float(beta_match.group(2))
        data["beta_somo"] = beta_somo
        data["beta_lumo"] = beta_lumo
        data["beta_gap"] = beta_lumo - beta_somo
    else:
        data["beta_somo"] = None
        data["beta_lumo"] = None
        data["beta_gap"] = None

    # -------------------------------
    # 6) MOLECULAR WEIGHT
    # -------------------------------
    m = re.search(r"MOLECULAR WEIGHT\s+=\s+([-+]?\d*\.\d+)", text)
    data["molecular_weight"] = float(m.group(1)) if m else None

    # -------------------------------
    # 7) DIPOLE MOMENTS
    # -------------------------------
    dipole_section = re.search(r'DIPOLE\s+X\s+Y\s+Z\s+TOTAL\s+POINT-CHG\.\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+HYBRID\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+SUM\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)\s+([-+]?\d*\.\d+)', text)
    
    if dipole_section:
        data["dipole_point_chg_total"] = float(dipole_section.group(4))
        data["dipole_hybrid_total"] = float(dipole_section.group(8))
        data["dipole_sum_total"] = float(dipole_section.group(12))
    else:
        data["dipole_point_chg_total"] = None
        data["dipole_hybrid_total"] = None
        data["dipole_sum_total"] = None

    # -------------------------------
    # Файл успешно прочитан
    # -------------------------------
    return True, data


def save_results_to_excel(results_data, filename, selected_columns):
    """
    Сохраняет результаты в Excel файл
    """
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "MOPAC Results"
        
        # Стили
        header_font = Font(bold=True, size=12)
        border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                       top=Side(style='thin'), bottom=Side(style='thin'))
        center_align = Alignment(horizontal='center', vertical='center')
        
        # Заголовки
        headers = ["№"] + [name for _, name in selected_columns]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.alignment = center_align
            cell.border = border
        
        # Данные
        row_num = 2
        for i, (compound_name, data) in enumerate(results_data.items(), 1):
            ws.cell(row=row_num, column=1, value=i).border = border
            
            col_num = 2
            for data_key, name in selected_columns:
                if data_key == "compound":
                    value = compound_name
                else:
                    value = data.get(data_key, 'N/A')
                ws.cell(row=row_num, column=col_num, value=value).border = border
                col_num += 1
            
            row_num += 1
        
        # Автоматическая подгонка ширины столбцов
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
        wb.save(filename)
        return True
        
    except Exception as e:
        raise Exception(f"Ошибка при создании Excel файла: {str(e)}")