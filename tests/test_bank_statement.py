from datetime import date
import pytest
from backend import bank_statement
from backend.bank_statement import parse_text

END = date(2025, 12, 31)


def test_extract_preserves_signs_dates_and_identical_rows():
    text = '''Fecha operación Fecha valor Concepto Importe Saldo total
Saldo inicial 2.000,00 €
01/09 02/09 Pago TIENDA -1,70 € 1.998,30 €
01/09 02/09 Pago TIENDA -1,70 € 1.996,60 €
Pie de página sin movimientos
02/09 02/09 Transferencia recibida 20,00 € 2.016,60 €
Saldo final 2.016,60 €'''
    result = parse_text(text, END)
    assert result['warnings'] == []
    assert len(result['items']) == 3
    assert result['items'][0]['amount_cents'] == -170
    assert result['items'][2]['amount_cents'] == 2000
    assert result['items'][0]['operation_date'] == '2025-09-01'


def test_warns_about_unparseable_rows():
    result = parse_text('01/09 01/09 Pago DATOS INCOMPLETOS', END)
    assert not result['items']
    assert result['warnings'][0]['line'] == 1


def test_multiline_rows_and_footer_keep_original_line_numbers():
    text = '''01/09 01/09 Pago TIENDA -2,00 € 10,00 €
Pie de página
05/09 05/09 Pago MERCADONA -1,50
€ 8,50
€
05/09 05/09 Pago MERCADONA -1,50
€ 7,00
€
06/09 06/09 Transferencia recibida 2,00
€ 9,00
€'''
    result = parse_text(text, END)
    assert result['warnings'] == []
    assert [x['source_line'] for x in result['items']] == [1, 3, 6, 9]
    assert [x['amount_cents'] for x in result['items']] == [-200, -150, -150, 200]


def test_incomplete_multiline_row_is_not_silently_dropped():
    result = parse_text('01/09 01/09 Pago INCOMPLETO -2,00\n€\n02/09 02/09 Pago X -1,00 € 9,00 €', END)
    assert result['warnings'][0]['line'] == 1
    assert len(result['items']) == 1


def test_balance_mismatch_does_not_block_reading():
    result = parse_text('01/09 01/09 Pago A -1,00 € 9,00 €\n02/09 02/09 Pago B -1,00 € 2,00 €', END)
    assert result['warnings'] == []
    assert len(result['items']) == 2


def test_statement_crossing_the_year_gets_both_years(monkeypatch):
    monkeypatch.setattr(bank_statement, 'pdf_text', lambda raw: """Periodo 15/12/2024 - 14/01/2025
20/12 20/12 Pago A -1,00 € 9,00 €
10/01 10/01 Pago B -1,00 € 8,00 €""")
    assert [x['operation_date'] for x in bank_statement.parse_pdf(b'')['items']] == ['2024-12-20', '2025-01-10']


def test_pdf_without_year_is_rejected(monkeypatch):
    monkeypatch.setattr(bank_statement, 'pdf_text', lambda raw: '20/12 20/12 Pago A -1,00 € 9,00 €')
    with pytest.raises(ValueError, match='año'):
        bank_statement.parse_pdf(b'')


def make_pdf(*lines):
    """PDF mínimo con una línea de texto por renglón."""
    content = b''.join(b'BT /F1 10 Tf 40 %d Td (%s) Tj ET\n' % (800 - 16 * i, x.encode('cp1252')) for i, x in enumerate(lines))
    objects = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>',
               b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>',
               b'<</Length %d>>stream\n%sendstream' % (len(content), content),
               b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>']
    out, offsets = b'%PDF-1.4\n', []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n%s\nendobj\n' % (number, body)
    table = b''.join(b'%010d 00000 n \n' % x for x in offsets)
    return out + b'xref\n0 6\n0000000000 65535 f \n%strailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % (table, len(out))


def test_real_pdf_is_read_line_by_line():
    result = bank_statement.parse_pdf(make_pdf('Extracto del 01/09/2025 al 30/09/2025',
                                               '02/09 02/09 Pago TIENDA -1,70 € 998,30 €',
                                               '03/09 03/09 Recibo LUZ -40,00 € 958,30 €'))
    assert result['warnings'] == []
    assert [(x['operation_date'], x['concept'], x['amount_cents']) for x in result['items']] == [
        ('2025-09-02', 'Pago TIENDA', -170), ('2025-09-03', 'Recibo LUZ', -4000)]
