from fpdf import FPDF
from datetime import datetime

class LaporanPDF(FPDF):
    def header(self):
        self.set_fill_color(26, 115, 232)
        self.rect(0, 0, 210, 30, 'F')
        self.set_font('Helvetica', 'B', 16)
        self.set_text_color(255, 255, 255)
        self.set_xy(0, 8)
        self.cell(210, 8, 'LAPORAN REKOMENDASI PC', align='C')
        self.set_font('Helvetica', '', 10)
        self.set_xy(0, 18)
        self.cell(210, 6, 'Sistem Pendukung Keputusan - Metode TOPSIS', align='C')
        self.set_text_color(0, 0, 0)
        self.ln(20)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'SPK Pemilihan PC - STMIK DCI 2026 | Halaman {self.page_no()}', align='C')


def generate_pdf(hasil, bobot, kriteria, kategori='Custom'):
    pdf = LaporanPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=20)

    # ── INFO LAPORAN ──────────────────────────────
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(0, 8, 'INFORMASI LAPORAN', ln=True, fill=True)
    pdf.ln(2)

    pdf.set_font('Helvetica', '', 10)
    tanggal = datetime.now().strftime('%d %B %Y, %H:%M')
    pdf.cell(50, 7, 'Kategori Kebutuhan')
    pdf.cell(5,  7, ':')
    pdf.cell(0,  7, kategori, ln=True)
    pdf.cell(50, 7, 'Tanggal')
    pdf.cell(5,  7, ':')
    pdf.cell(0,  7, tanggal, ln=True)
    pdf.cell(50, 7, 'Total PC Dianalisis')
    pdf.cell(5,  7, ':')
    pdf.cell(0,  7, str(len(hasil)) + ' laptop', ln=True)
    pdf.ln(5)

    # ── BOBOT KRITERIA ────────────────────────────
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(0, 8, 'BOBOT KRITERIA YANG DIGUNAKAN', ln=True, fill=True)
    pdf.ln(2)

    # Header tabel bobot
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_fill_color(26, 115, 232)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(10,  7, 'No',      border=1, align='C', fill=True)
    pdf.cell(70,  7, 'Kriteria', border=1, align='C', fill=True)
    pdf.cell(25,  7, 'Tipe',    border=1, align='C', fill=True)
    pdf.cell(25,  7, 'Bobot',   border=1, align='C', fill=True)
    pdf.cell(60,  7, 'Visualisasi', border=1, align='C', fill=True)
    pdf.ln()

    pdf.set_text_color(0, 0, 0)
    pdf.set_font('Helvetica', '', 9)
    for i, (k, b) in enumerate(zip(kriteria, bobot), 1):
        fill = i % 2 == 0
        pdf.set_fill_color(248, 248, 248) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.cell(10, 6, str(i),   border=1, align='C', fill=fill)
        pdf.cell(70, 6, k[2],     border=1, fill=fill)
        tipe_label = 'Cost (-)' if k[3] == 'cost' else 'Benefit (+)'
        pdf.cell(25, 6, tipe_label, border=1, align='C', fill=fill)
        pdf.cell(25, 6, str(b),   border=1, align='C', fill=fill)
        # Bar visualisasi
        x = pdf.get_x()
        y = pdf.get_y()
        bar_max = 55
        bar_w   = int((b / 5) * bar_max) if b > 0 else 0
        pdf.set_fill_color(26, 115, 232)
        pdf.rect(x + 2, y + 1.5, bar_w, 3, 'F')
        pdf.set_fill_color(220, 220, 220)
        pdf.rect(x + 2 + bar_w, y + 1.5, bar_max - bar_w, 3, 'F')
        pdf.cell(60, 6, '', border=1, fill=False)
        pdf.ln()

    pdf.ln(5)

    # ── HASIL RANGKING ────────────────────────────
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(0, 8, 'HASIL PERANGKINGAN PC', ln=True, fill=True)
    pdf.ln(2)

    medals = ['🥇', '🥈', '🥉']

    for rank, (laptop, skor) in enumerate(hasil, 1):
        # Warna card berdasarkan ranking
        if rank == 1:
            pdf.set_fill_color(255, 215, 0)    # gold
        elif rank == 2:
            pdf.set_fill_color(192, 192, 192)  # silver
        elif rank == 3:
            pdf.set_fill_color(205, 127, 50)   # bronze
        else:
            pdf.set_fill_color(240, 240, 240)  # abu

        # Header card
        pdf.set_font('Helvetica', 'B', 10)
        label = f'#{rank}  {laptop[1]} {laptop[2]}'
        pdf.cell(0, 8, label, ln=True, fill=True, border=1)

        # Isi card
        pdf.set_font('Helvetica', '', 9)
        pdf.set_fill_color(255, 255, 255)

        # Baris 1: Skor + Harga
        skor_pct = round(skor * 100, 1)
        harga_fmt = f"Rp {laptop[3]:,.0f}".replace(',', '.')
        pdf.cell(95, 6, f'  Skor TOPSIS : {skor:.4f} ({skor_pct}%)', border='LR', fill=True)
        pdf.cell(95, 6, f'  Harga       : {harga_fmt}', border='LR', fill=True, ln=True)

        # Progress bar skor
        x = pdf.get_x()
        y = pdf.get_y()
        bar_w = int(skor * 180)
        pdf.set_fill_color(26, 115, 232)
        pdf.rect(x + 5, y + 1, bar_w, 3, 'F')
        pdf.set_fill_color(220, 220, 220)
        pdf.rect(x + 5 + bar_w, y + 1, 180 - bar_w, 3, 'F')
        pdf.cell(0, 5, '', border='LR', ln=True, fill=False)

        # Baris spesifikasi
        pdf.set_fill_color(255, 255, 255)
        pdf.cell(95, 6, f'  Processor   : {laptop[4]}', border='LR', fill=True)
        pdf.cell(95, 6, f'  GPU         : {laptop[5]}', border='LR', fill=True, ln=True)
        pdf.cell(95, 6, f'  RAM         : {laptop[6]}', border='LR', fill=True)
        pdf.cell(95, 6, f'  Storage     : {laptop[7]}', border='LR', fill=True, ln=True)
        pdf.cell(95, 6, f'  Layar       : {laptop[8]}', border='LR', fill=True)
        pdf.cell(95, 6, f'  Baterai     : {laptop[9]}', border='LR', fill=True, ln=True)
        pdf.cell(0,  2, '', border='LRB', fill=True, ln=True)
        pdf.ln(2)

    # ── CATATAN ───────────────────────────────────
    pdf.ln(3)
    pdf.set_font('Helvetica', 'I', 8)
    pdf.set_text_color(128, 128, 128)
    pdf.multi_cell(0, 5,
        'Catatan: Hasil rekomendasi ini dihasilkan secara otomatis menggunakan metode TOPSIS '
        '(Technique for Order Preference by Similarity to Ideal Solution). '
        'Skor TOPSIS berkisar antara 0-1, semakin tinggi skor maka semakin direkomendasikan.')

    return bytes(pdf.output())