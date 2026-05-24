import json
import os
from pathlib import Path
from core.parser import ExcelParser

EXCEL_EXTENSIONS = {".csv", ".xls", ".xlsx", ".xlsm"}


def find_excel_files(root_folder: str) -> list[str]:
    result = []
    for dirpath, _, filenames in os.walk(root_folder):
        for fname in filenames:
            if fname.startswith("~$"):
                continue
            ext = Path(fname).suffix.lower()
            if ext in EXCEL_EXTENSIONS:
                result.append(os.path.join(dirpath, fname))
    return result


def export_all(root_folder: str, output_path: str) -> list[tuple[str, str]]:
    files = find_excel_files(root_folder)
    if not files:
        return [("", "未找到任何 Excel 族文件")]
    return _export_files(files, root_folder, output_path)


def export_selected(file_paths: list[str], root_folder: str, output_path: str) -> list[tuple[str, str]]:
    return _export_files(file_paths, root_folder, output_path)


def _export_files(file_paths: list[str], root_folder: str, output_path: str) -> list[tuple[str, str]]:
    errors = []
    os.makedirs(output_path, exist_ok=True)

    for fp in file_paths:
        try:
            parser = ExcelParser(fp)
            data = parser.parse()
            if not data:
                continue

            rel_path = os.path.relpath(fp, root_folder)
            rel_dir = os.path.dirname(rel_path)
            base_name = Path(fp).stem

            if len(data) == 1:
                sheet_name = list(data.keys())[0]
                json_data = data[sheet_name]
                out_dir = os.path.join(output_path, rel_dir)
                os.makedirs(out_dir, exist_ok=True)
                out_file = os.path.join(out_dir, f"{base_name}.json")
                with open(out_file, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
            else:
                out_dir = os.path.join(output_path, rel_dir, base_name)
                os.makedirs(out_dir, exist_ok=True)
                for sheet_name, json_data in data.items():
                    safe_name = _safe_filename(sheet_name)
                    out_file = os.path.join(out_dir, f"{safe_name}.json")
                    with open(out_file, "w", encoding="utf-8") as f:
                        json.dump(json_data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            errors.append((fp, str(e)))

    return errors


def _safe_filename(name: str) -> str:
    invalid = '<>:"/\\|?*'
    for ch in invalid:
        name = name.replace(ch, "_")
    return name
