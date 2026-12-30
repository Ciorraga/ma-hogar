"""Extracción local de movimientos de extractos en PDF; no clasifica ni guarda gastos."""
from __future__ import annotations

import io
import re
from datetime import date
from decimal import Decimal

AMOUNT = r'[+-]?(?:\d{1,3}(?:\.\d{3})*|\d+),\d{2}\s*€'
ROW = re.compile(
    rf'^\s*(\d{{1,2}}/\d{{1,2}})\s+(\d{{1,2}}/\d{{1,2}})\s+'
    rf'(.+?)\s+({AMOUNT})\s+({AMOUNT})\s*$'
)


def cents(value: str) -> int:
    return int(Decimal(value.replace('€', '').strip().replace('.', '').replace(',', '.')) * 100)


def pdf_text(raw: bytes) -> str:
    """Reconstruye líneas por posición sin salir del servidor."""
    import pdfplumber
    with pdfplumber.open(io.BytesIO(raw)) as doc:
        if not 0 < len(doc.pages) <= 100:
            raise ValueError('PDF vacío o demasiado largo')
        text = '\n'.join(page.extract_text() for page in doc.pages)
    if not text.strip() or len(text) > 500000:
        raise ValueError('PDF sin texto seleccionable o demasiado largo')
    return text


def parse_pdf(raw: bytes) -> dict:
    """Las filas solo llevan día y mes: el año se deduce de la fecha completa más reciente del documento."""
    try:
        text = pdf_text(raw)
    except Exception as ex:
        raise ValueError('No se puede leer el PDF. Comprueba que no esté protegido, o descarga los movimientos en Excel o CSV.') from ex
    dates = []
    for day, month, year in re.findall(r'\b(\d{2})/(\d{2})/(20\d{2})\b', text):
        try:
            dates.append(date(int(year), int(month), int(day)))
        except ValueError:
            pass
    dates = [d for d in dates if d <= date.today()]
    if not dates:
        raise ValueError('El PDF no indica el año. Descarga los movimientos en Excel o CSV.')
    return parse_text(text, max(dates))


def latest(day_month: str, limit: date) -> date:
    """Última vez que se dio ese día y mes sin pasar de la fecha límite."""
    day, month = map(int, day_month.split('/'))
    for year in range(limit.year, limit.year - 5, -1):
        try:
            found = date(year, month, day)
        except ValueError:
            continue
        if found <= limit:
            return found
    raise ValueError('fecha')


def parse_text(text: str, limit: date) -> dict:
    """Obtiene filas conservando orden y repeticiones, también si el extracto cruza de año.

    Las líneas con aspecto de movimiento que no se pudieron interpretar se devuelven como avisos.
    """
    items, warnings = [], []
    pending = None
    records = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if re.match(r'^\s*\d{2}/\d{2}(?:\s|$)', line):
            if pending:
                records.append(pending)
            pending = (line_number, line.strip())
        elif pending:
            # Solo añadir continuaciones mientras la fila esté incompleta; los pies
            # de página posteriores a una fila completa no forman parte del concepto.
            if ROW.fullmatch(pending[1]):
                records.append(pending)
                pending = None
            elif line.strip():
                pending = (pending[0], pending[1] + ' ' + line.strip())
    if pending:
        records.append(pending)
    for line_number, line in records:
        match = ROW.fullmatch(line)
        if not match:
            warnings.append({'line': line_number, 'message': 'no se ha podido interpretar'})
            continue
        operation, _, concept, amount, _ = match.groups()
        try:
            if value := cents(amount):
                items.append({'operation_date': latest(operation, limit).isoformat(), 'concept': concept.strip()[:500],
                              'amount_cents': value, 'source_line': line_number})
        except (ValueError, ArithmeticError):
            warnings.append({'line': line_number, 'message': 'fecha o importe no válido'})
    return {'items': items, 'warnings': warnings}
