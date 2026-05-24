import csv
import json
from pathlib import Path


class ExcelParser:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.ext = Path(file_path).suffix.lower()

    def parse(self) -> dict[str, list[dict]]:
        rows_by_sheet = self._read_rows()
        result = {}
        for sheet_name, rows in rows_by_sheet.items():
            parsed = self._parse_sheet(rows)
            if parsed:
                result[sheet_name] = parsed
        return result

    def _read_rows(self) -> dict[str, list[list]]:
        if self.ext == ".csv":
            return self._read_csv()
        elif self.ext == ".xls":
            return self._read_xls()
        else:
            return self._read_xlsx()

    def _read_csv(self) -> dict[str, list[list]]:
        sheet_name = Path(self.file_path).stem
        rows = []
        for encoding in ("utf-8", "gbk", "utf-8-sig"):
            try:
                with open(self.file_path, "r", encoding=encoding, newline="") as f:
                    reader = csv.reader(f)
                    rows = [list(row) for row in reader]
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        return {sheet_name: rows}

    def _read_xls(self) -> dict[str, list[list]]:
        import xlrd

        result = {}
        wb = xlrd.open_workbook(self.file_path)
        for i in range(wb.nsheets):
            ws = wb.sheet_by_index(i)
            rows = []
            for r in range(ws.nrows):
                row = []
                for c in range(ws.ncols):
                    cell = ws.cell(r, c)
                    row.append(cell.value if cell.value != "" else None)
                rows.append(row)
            result[ws.name] = rows
        return result

    def _read_xlsx(self) -> dict[str, list[list]]:
        import openpyxl

        result = {}
        wb = openpyxl.load_workbook(self.file_path, data_only=True)
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = []
            for row in ws.iter_rows(
                min_row=1, max_row=ws.max_row, max_col=ws.max_column, values_only=True
            ):
                rows.append(list(row))
            result[sheet_name] = rows
        wb.close()
        return result

    def _parse_sheet(self, rows: list[list]) -> list[dict]:
        if not rows:
            return []

        # Phase 1: Scan rows to build schema and identify data start
        schema_builder = SchemaBuilder()
        data_start = schema_builder.process_header(rows)

        if data_start < 0:
            return []

        schema = schema_builder.schema

        # Phase 2: Process data rows
        result = []
        for row_idx in range(data_start, len(rows)):
            row = rows[row_idx]

            # Skip fully empty rows
            if self._is_empty_row(row):
                continue

            obj = {}
            for entry in schema:
                obj[entry.key] = self._build_value(row, entry)
            result.append(obj)

        return result

    def _build_value(self, row: list, entry) -> object:
        if entry.sub_schema:
            sub_obj = {}
            for sub_entry in entry.sub_schema:
                col = sub_entry.col_idx
                raw = row[col] if col < len(row) else None
                sub_obj[sub_entry.key] = self._convert_value(raw, sub_entry.type_str)
            return sub_obj
        else:
            raw = row[entry.col_idx] if entry.col_idx < len(row) else None
            return self._convert_value(raw, entry.type_str)

    @staticmethod
    def _convert_value(value, type_str: str):
        if value is None:
            return None

        s = str(value).strip()

        if not s:
            return None

        if type_str in ("int", "float", "number"):
            try:
                return float(s) if "." in s else int(s)
            except ValueError:
                return None

        elif type_str == "bool":
            low = s.lower()
            if low in ("1", "true", "yes"):
                return True
            elif low in ("0", "false", "no"):
                return False
            else:
                return None

        else:
            return s

    @staticmethod
    def _is_empty_row(row: list) -> bool:
        if not row:
            return True
        return all(c is None or str(c).strip() == "" for c in row)


class SchemaEntry:
    def __init__(self, col_idx: int, key: str, type_str: str = "string"):
        self.col_idx = col_idx
        self.key = key
        self.type_str = type_str
        self.sub_schema: list[SchemaEntry] = []


class SchemaBuilder:
    def __init__(self):
        self.schema: list[SchemaEntry] = []
        self._rows: list[list] = []
        self._cursor = 0

    def process_header(self, rows: list[list]) -> int:
        self._rows = rows
        self._cursor = 0

        # Find first ##key row
        first_key_row = self._find_first_key_row()
        if first_key_row < 0:
            return -1

        self._cursor = first_key_row
        self._parse_level(1)
        return self._cursor

    def _find_first_key_row(self) -> int:
        for i, row in enumerate(self._rows):
            if self._is_comment_row(row) and not self._is_key_row(row):
                continue
            if self._is_key_row(row):
                return i
        return -1

    def _parse_level(self, start_col: int):
        """Parse key/type pairs at current level, starting from start_col."""
        level_entries = []
        seen_keys = set()

        while self._cursor < len(self._rows):
            row = self._rows[self._cursor]

            if self._is_key_row(row):
                if level_entries:
                    level_entries.clear()

                entries = self._read_key_row(row, start_col, seen_keys)
                for e in entries:
                    level_entries.append(e)
                self._cursor += 1

                # Look for corresponding ##type row, skip consecutive ##key and comment rows
                type_map = {}
                while self._cursor < len(self._rows):
                    look_row = self._rows[self._cursor]
                    if self._is_type_row(look_row):
                        type_map = self._read_type_row(look_row, start_col)
                        self._cursor += 1
                        break
                    elif self._is_key_row(look_row):
                        self._cursor += 1
                    elif self._is_comment_row(look_row):
                        self._cursor += 1
                    else:
                        break

                # Assign types
                for e in level_entries:
                    if e.col_idx in type_map:
                        e.type_str = type_map[e.col_idx]

                # Handle struct types
                for e in level_entries:
                    if e.type_str == "struct" and self._cursor < len(self._rows):
                        if self._is_key_row(self._rows[self._cursor]):
                            saved_cursor = self._cursor
                            sub_builder = SchemaBuilder()
                            sub_builder._rows = self._rows
                            sub_builder._cursor = self._cursor
                            sub_builder._parse_level(e.col_idx)
                            e.sub_schema = sub_builder.schema
                            self._cursor = sub_builder._cursor

                self.schema.extend(level_entries)
                self._skip_trailing_garbage()
                return

            elif self._is_type_row(row):
                self._cursor += 1
                continue

            elif self._is_comment_row(row):
                self._cursor += 1
                continue

            else:
                return

    def _skip_trailing_garbage(self):
        while self._cursor < len(self._rows):
            row = self._rows[self._cursor]
            fc = self._first_cell(row)
            if fc.startswith("##"):
                self._cursor += 1
            elif all(c is None or str(c).strip() == "" for c in row):
                self._cursor += 1
            else:
                break

    def _read_key_row(self, row: list, start_col: int, seen_keys: set) -> list:
        entries = []
        for col_idx in range(start_col, len(row)):
            val = row[col_idx]
            if val is None:
                continue
            key = str(val).strip()
            if not key:
                continue
            if key in seen_keys:
                continue
            seen_keys.add(key)
            entries.append(SchemaEntry(col_idx, key))
        # Remove duplicate consecutive entries via seen_keys already handles dedup
        return entries

    def _read_type_row(self, row: list, start_col: int) -> dict:
        type_map = {}
        for col_idx in range(start_col, len(row)):
            val = row[col_idx]
            if val is None:
                continue
            type_str = str(val).strip().lower()
            if not type_str:
                continue
            type_map[col_idx] = type_str
        return type_map

    @staticmethod
    def _first_cell(row: list) -> str:
        if not row:
            return ""
        val = row[0]
        if val is None:
            return ""
        return str(val).strip().lower()

    @classmethod
    def _is_key_row(cls, row: list) -> bool:
        return cls._first_cell(row) == "##key"

    @classmethod
    def _is_type_row(cls, row: list) -> bool:
        return cls._first_cell(row) == "##type"

    @classmethod
    def _is_comment_row(cls, row: list) -> bool:
        fc = cls._first_cell(row)
        return fc.startswith("##")
