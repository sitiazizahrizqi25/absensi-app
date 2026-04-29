import pandas as pd

def load_data(file):
    df = pd.read_excel(file, dtype=str)

    df.columns = df.columns.str.strip()
    df['ID Number'] = df['ID Number'].fillna("").astype(str).str.strip()

    df['Date/Time'] = pd.to_datetime(
        df['Date/Time'],
        dayfirst=True,
        errors='coerce'
    )

    df = df.dropna(subset=['Date/Time'])
    df['Tanggal'] = df['Date/Time'].dt.date

    return df


def create_attendance(df, bulan, tahun):
    pegawai = df[['ID Number', 'Name']].drop_duplicates().reset_index(drop=True)

    tanggal_range = pd.date_range(
        start=f"{tahun}-{bulan:02d}-01",
        end=f"{tahun}-{bulan:02d}-31",
        freq='D'
    )

    tabel = pd.DataFrame()
    tabel['NIP'] = pegawai['ID Number']
    tabel['Nama'] = pegawai['Name']

    for tgl in tanggal_range:
        col = str(tgl.day)
        tabel[col] = ""

        hadir = df[df['Tanggal'] == tgl.date()]['Name'].unique()

        for i in tabel.index:
            if tabel.loc[i, 'Nama'] in hadir:
                tabel.loc[i, col] = "H"

    tanggal_cols = [c for c in tabel.columns if c.isdigit()]

    tabel['Total Hadir'] = tabel[tanggal_cols].apply(
        lambda x: sum(1 for v in x if v in ["H", "DL"]),
        axis=1
    )

    tabel.insert(0, "No", range(1, len(tabel)+1))

    return tabel


def save_to_excel(tabel, bulan, tahun, output):
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Border, Side, Alignment, Font
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active

    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    center = Alignment(horizontal='center', vertical='center')
    bold = Font(bold=True)

    for j, col in enumerate(tabel.columns, start=1):
        cell = ws.cell(row=1, column=j, value=col)
        cell.font = bold
        cell.alignment = center
        cell.border = border

    for i in range(len(tabel)):
        for j in range(len(tabel.columns)):
            val = tabel.iloc[i, j]

            cell = ws.cell(row=i+2, column=j+1, value=str(val) if val else "")
            cell.alignment = center
            cell.border = border

            if tabel.columns[j].isdigit():
                if val == "":
                    cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
                elif val == "DL":
                    cell.fill = PatternFill(start_color="FFA500", end_color="FFA500", fill_type="solid")

    for j, col in enumerate(tabel.columns):
        if col.isdigit():
            try:
                tgl = pd.to_datetime(f"{tahun}-{bulan}-{col}")

                if tgl.weekday() == 5:
                    warna = PatternFill(start_color="FFC0CB", end_color="FFC0CB", fill_type="solid")
                elif tgl.weekday() == 6:
                    warna = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                else:
                    continue

                for i in range(len(tabel)+1):
                    ws.cell(row=i+1, column=j+1).fill = warna
            except:
                pass

    for col in ws.columns:
        max_length = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max_length + 2

    wb.save(output)