from openpyxl import load_workbook
from pathlib import Path

FILE = Path(__file__).with_name('master_data.xlsx')
FIELDS = {
    'construction': 'B20', 'life': 'B21', 'fixed': 'B22',
    'private_operating': 'B23', 'rental_storage': 'B26',
    'rental_handling': 'B27', 'turnover': 'B30', 'volume': 'B31',
    'height': 'B32', 'storage_share': 'B33', 'utilization': 'B34',
    'block': 'B35'
}


def read_data():
    book = load_workbook(FILE, data_only=True)
    sheet = book.worksheets[0]
    p = {}
    for name, cell in FIELDS.items():
        p[name] = float(sheet[cell].value)
    monthly = []
    for row in range(3, 15):
        monthly.append([sheet.cell(row, 1).value, sheet.cell(row, 2).value])
    book.close()
    return p, monthly


def read_labels():
    """Labels exactly as written in the master Excel file (column A next to each input)."""
    book = load_workbook(FILE, read_only=True)
    sheet = book.worksheets[0]
    labels = {}
    for name, cell in FIELDS.items():
        text = str(sheet[f'A{cell[1:]}'].value or name).strip()
        labels[name] = f'{text} ({cell})'
    sections = [str(sheet[c].value or '').strip() for c in ('A18', 'A25', 'A29')]
    throughput = str(sheet['B2'].value or 'Throughput').strip()
    book.close()
    return labels, sections, throughput


def save_data(p, monthly, size, cost, rows):
    book = load_workbook(FILE)
    sheet = book.worksheets[0]
    for name, cell in FIELDS.items():
        sheet[cell] = p[name]
    for row, (month, q) in enumerate(monthly, 3):
        sheet.cell(row, 2, q)
    sheet['E19'] = round(size / p['block'])
    for row in range(3, 15):
        sheet[f'I{row}'] = f'=IF(C{row}=0,1,MIN(1,$E$20/C{row}))'
        sheet[f'J{row}'] = f'=1-I{row}'
    for name in ['Results', 'Change Log']:
        if name in book.sheetnames:
            del book[name]
    result = book.create_sheet('Results')
    result.append(['Optimal area', size])
    result.append(['Annual cost', cost])
    result.append(['Month', 'Required area', 'Private area', 'Rental area'])
    for row in rows:
        result.append(row)
    book.save(FILE)
    book.close()
