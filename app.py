from flask import Flask, render_template, request, redirect, session, jsonify 
from flask_mysqldb import MySQL
from proses.topsis import hitung_topsis
import config
import os 
from werkzeug.utils import secure_filename  # <-- TAMBAHKAN INI
import uuid   

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# Konfigurasi MySQL
app.config['MYSQL_HOST']     = config.MYSQL_HOST
app.config['MYSQL_USER']     = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB']       = config.MYSQL_DB
app.config['MYSQL_CHARSET'] = 'utf8mb4'
mysql = MySQL(app)

# KONFIGURASI UPLOAD GAMBAR
UPLOAD_FOLDER = 'static/images'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Pastikan folder images ada
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ========================
# HALAMAN BERANDA
# ========================
@app.route('/')
def index():
    return render_template('index.html')

# ========================
# HALAMAN REKOMENDASI
# ========================
@app.route('/rekomendasi', methods=['GET','POST'])
def rekomendasi():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM kriteria")
    kriteria = cur.fetchall()

    preset_id = request.args.get('kebutuhan', 0, type=int)
    bobot_preset = {}

    if preset_id > 0:
        cur.execute("SELECT kriteria_id, bobot FROM bobot_preset WHERE preset_id=%s", (preset_id,))
        rows = cur.fetchall()
        print(f"DEBUG preset_id={preset_id}, rows={rows}")  # debug
        for row in rows:
            bobot_preset[int(row[0])] = int(row[1])
    
    print(f"DEBUG bobot_preset={bobot_preset}")  # debug

    cur.execute("SELECT * FROM preset_kebutuhan")
    presets = cur.fetchall()

    return render_template('rekomendasi.html',
                           kriteria=kriteria,
                           bobot_preset=bobot_preset,
                           presets=presets,
                           preset_id=preset_id)

# ========================
# PROSES HITUNG TOPSIS
# ========================
@app.route('/hitung', methods=['POST'])
def hitung():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM kriteria")
    kriteria_list = cur.fetchall()

    bobot     = []
    tipe_list = []
    for k in kriteria_list:
        b = int(request.form.get(f'bobot_{k[0]}', 1))
        bobot.append(b)
        tipe_list.append(k[3])

    print(f"DEBUG HITUNG bobot={bobot}")
    print(f"DEBUG form data={dict(request.form)}")

    # Ambil budget maksimal (hanya aktif di mode Custom)
    budget_str = request.form.get('budget_max', '').strip()
    budget_max = int(budget_str) if budget_str.isdigit() else 0
    print(f"DEBUG budget_max={budget_max}")

    # Ambil laptop — filter budget kalau diisi
    if budget_max > 0:
        cur.execute("SELECT * FROM laptop WHERE harga <= %s ORDER BY harga ASC", (budget_max,))
    else:
        cur.execute("SELECT * FROM laptop")
    laptops = cur.fetchall()

    # Kalau tidak ada PC yang sesuai budget
    if not laptops:
        if budget_max > 0:
            budget_fmt = f"Rp {budget_max:,.0f}".replace(',', '.')
            error_msg  = f"Tidak ada PC yang sesuai budget {budget_fmt}. Coba naikkan budget kamu!"
        else:
            error_msg = "Belum ada data PC!"
        return render_template('hasil.html',
            hasil=[], bobot=bobot, kriteria=kriteria_list,
            kategori_nama=request.form.get('kategori_nama', 'Custom'),
            budget_max=budget_max,
            error=error_msg)

    # Ambil nilai tiap laptop per kriteria
    nilai_matrix = []
    for laptop in laptops:
        nilai_row = []
        for k in kriteria_list:
            cur.execute("SELECT nilai FROM nilai_laptop WHERE laptop_id=%s AND kriteria_id=%s",
                        (laptop[0], k[0]))
            hasil_db = cur.fetchone()
            nilai_row.append(float(hasil_db[0]) if hasil_db else 3.0)
        nilai_matrix.append(nilai_row)

    # Hitung TOPSIS
    skor = hitung_topsis(nilai_matrix, bobot, tipe_list)

    # Gabungkan + urutkan
    hasil = list(zip(laptops, skor))
    hasil.sort(key=lambda x: x[1], reverse=True)

    # Simpan ke histori
    import json
    kategori_nama = request.form.get('kategori_nama', 'Custom')
    cur.execute("INSERT INTO histori (kebutuhan, bobot_digunakan, hasil_rangking) VALUES (%s,%s,%s)",
                (kategori_nama, json.dumps(bobot),
                 json.dumps([h[0][1]+' '+h[0][2] for h in hasil])))
    mysql.connection.commit()

    return render_template('hasil.html',
        hasil=hasil,
        bobot=bobot,
        kriteria=kriteria_list,
        kategori_nama=kategori_nama,
        budget_max=budget_max)

# ========================
# DAFTAR LAPTOP
# ========================
@app.route('/daftar-laptop')
def daftar_laptop():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM laptop")
    laptops = cur.fetchall()
    return render_template('daftar_laptop.html', laptops=laptops)

# ========================
# ADMIN LOGIN
# ========================
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s AND password=MD5(%s)",
                    (username, password))
        user = cur.fetchone()
        if user:
            session['admin'] = username
            return redirect('/admin/dashboard')
        else:
            return render_template('admin/login.html', error='Username/password salah!')
    return render_template('admin/login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM laptop")
    jml_laptop = cur.fetchone()[0]
    return render_template('admin/dashboard.html', jml_laptop=jml_laptop)

@app.route('/admin/logout')
def logout():
    session.pop('admin', None)
    return redirect('/admin/login')

# ========================
# KELOLA LAPTOP
# ========================
@app.route('/admin/kelola-laptop')
def kelola_laptop():
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM laptop")
    laptops = cur.fetchall()
    cur.execute("SELECT * FROM kriteria")
    kriteria = cur.fetchall()
    pesan = request.args.get('pesan', '')
    return render_template('admin/kelola_laptop.html',
                           laptops=laptops, kriteria=kriteria, pesan=pesan)

@app.route('/admin/tambah-laptop', methods=['POST'])
def tambah_laptop():
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    
    # ===== HANDLE UPLOAD GAMBAR =====
    gambar = None
    if 'gambar' in request.files:
        file = request.files['gambar']
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            unique_name = f"{uuid.uuid4().hex}_{filename}"
            filepath = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(filepath)
            gambar = unique_name
    
    # Insert laptop DENGAN KOLOM GAMBAR
    cur.execute("""INSERT INTO laptop (merk,seri,harga,processor,gpu,ram,storage,layar,baterai,berat,gambar)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (
        request.form['merk'], request.form['seri'],
        request.form['harga'], request.form['processor'],
        request.form['gpu'], request.form['ram'],
        request.form['storage'], request.form['layar'],
        request.form['baterai'], request.form['berat'],
        gambar
    ))
    mysql.connection.commit()
    laptop_id = cur.lastrowid

    # Insert nilai kriteria (SAMA SEPERTI SEBELUMNYA)
    cur.execute("SELECT * FROM kriteria")
    kriteria = cur.fetchall()
    for k in kriteria:
        nilai = request.form.get(f'nilai_{k[0]}', 3)
        cur.execute("INSERT INTO nilai_laptop (laptop_id, kriteria_id, nilai) VALUES (%s,%s,%s)",
                    (laptop_id, k[0], nilai))
    mysql.connection.commit()

    return redirect('/admin/kelola-laptop?pesan=PC berhasil ditambahkan!')

@app.route('/admin/hapus-laptop/<int:id>')
def hapus_laptop(id):
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    
    # ===== AMBIL NAMA GAMBAR UNTUK DIHAPUS =====
    cur.execute("SELECT gambar FROM laptop WHERE id=%s", (id,))
    result = cur.fetchone()
    if result and result[0]:
        filepath = os.path.join(UPLOAD_FOLDER, result[0])
        if os.path.exists(filepath):
            os.remove(filepath)
    
    cur.execute("DELETE FROM nilai_laptop WHERE laptop_id=%s", (id,))
    cur.execute("DELETE FROM laptop WHERE id=%s", (id,))
    mysql.connection.commit()
    return redirect('/admin/kelola-laptop?pesan=PC berhasil dihapus!')

# ========================
# GET LAPTOP (UNTUK PREVIEW GAMBAR DI EDIT)
# ========================
@app.route('/admin/get-laptop/<int:laptop_id>')
def get_laptop(laptop_id):
    if 'admin' not in session:
        return redirect('/admin/login')
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, merk, seri, harga, processor, gpu, ram, storage, layar, baterai, berat, gambar FROM laptop WHERE id=%s", (laptop_id,))
    laptop = cur.fetchone()
    
    if laptop:
        result = {
            'id': laptop[0],
            'merk': laptop[1],
            'seri': laptop[2],
            'harga': laptop[3],
            'processor': laptop[4],
            'gpu': laptop[5],
            'ram': laptop[6],
            'storage': laptop[7],
            'layar': laptop[8],
            'baterai': laptop[9],
            'berat': laptop[10],
            'gambar': laptop[11]
        }
        return jsonify(result)
    return jsonify({'error': 'Pc tidak ditemukan'}), 404

# ========================
# GET NILAI KRITERIA UNTUK EDIT
# ========================
@app.route('/admin/get-nilai-laptop/<int:laptop_id>')
def get_nilai_laptop(laptop_id):
    if 'admin' not in session:
        return redirect('/admin/login')
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT kriteria_id, nilai FROM nilai_laptop WHERE laptop_id=%s", (laptop_id,))
    nilai = cur.fetchall()
    
    import json
    result = []
    for n in nilai:
        result.append({
            'kriteria_id': n[0],
            'nilai': n[1]
        })
    
    from flask import jsonify
    return jsonify(result)

# ========================
# KELOLA KRITERIA
# ========================
@app.route('/admin/kelola-kriteria')
def kelola_kriteria():
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM kriteria")
    kriteria = cur.fetchall()
    pesan = request.args.get('pesan', '')
    return render_template('admin/kelola_kriteria.html', kriteria=kriteria, pesan=pesan)

@app.route('/admin/edit-laptop', methods=['POST'])
def edit_laptop():
    if 'admin' not in session:
        return redirect('/admin/login')
    cur = mysql.connection.cursor()
    
    laptop_id = request.form['id']
    
    # ===== CEK GAMBAR LAMA =====
    cur.execute("SELECT gambar FROM laptop WHERE id=%s", (laptop_id,))
    result = cur.fetchone()
    old_gambar = result[0] if result else None
    
    # ===== HANDLE UPLOAD GAMBAR BARU =====
    gambar = old_gambar
    if 'gambar' in request.files:
        file = request.files['gambar']
        if file and file.filename != '' and allowed_file(file.filename):
            # Hapus gambar lama jika ada
            if old_gambar:
                old_path = os.path.join(UPLOAD_FOLDER, old_gambar)
                if os.path.exists(old_path):
                    os.remove(old_path)
            
            # Upload gambar baru
            filename = secure_filename(file.filename)
            unique_name = f"{uuid.uuid4().hex}_{filename}"
            filepath = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(filepath)
            gambar = unique_name
    
    # Update laptop DENGAN KOLOM GAMBAR
    cur.execute("""UPDATE laptop SET 
                   merk=%s, seri=%s, harga=%s, processor=%s,
                   gpu=%s, ram=%s, storage=%s, layar=%s,
                   baterai=%s, berat=%s, gambar=%s
                   WHERE id=%s""", (
        request.form['merk'],
        request.form['seri'],
        request.form['harga'],
        request.form['processor'],
        request.form['gpu'],
        request.form['ram'],
        request.form['storage'],
        request.form['layar'],
        request.form['baterai'],
        request.form['berat'],
        gambar,
        laptop_id
    ))
    mysql.connection.commit()
    
    # Update nilai kriteria (SAMA SEPERTI SEBELUMNYA)
    cur.execute("DELETE FROM nilai_laptop WHERE laptop_id=%s", (laptop_id,))
    cur.execute("SELECT id FROM kriteria")
    kriteria_list = cur.fetchall()
    for k in kriteria_list:
        nilai = request.form.get(f'nilai_{k[0]}', 3)
        cur.execute("INSERT INTO nilai_laptop (laptop_id, kriteria_id, nilai) VALUES (%s,%s,%s)",
                    (laptop_id, k[0], nilai))
    
    mysql.connection.commit()
    return redirect('/admin/kelola-laptop?pesan=PC berhasil diperbarui!')

@app.route('/download-pdf', methods=['POST'])
def download_pdf():
    if 'admin' not in session:
        pass  # boleh diakses publik

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM kriteria")
    kriteria_list = cur.fetchall()

    # Ambil bobot dari form
    bobot = []
    for k in kriteria_list:
        b = int(request.form.get(f'bobot_{k[0]}', 1))
        bobot.append(b)

    # Ambil semua laptop
    cur.execute("SELECT * FROM laptop")
    laptops = cur.fetchall()

    # Ambil nilai tiap laptop
    nilai_matrix = []
    tipe_list = [k[3] for k in kriteria_list]
    for laptop in laptops:
        nilai_row = []
        for k in kriteria_list:
            cur.execute("SELECT nilai FROM nilai_laptop WHERE laptop_id=%s AND kriteria_id=%s",
                        (laptop[0], k[0]))
            hasil = cur.fetchone()
            nilai_row.append(float(hasil[0]) if hasil else 3.0)
        nilai_matrix.append(nilai_row)

    # Hitung TOPSIS
    from proses.topsis import hitung_topsis
    skor = hitung_topsis(nilai_matrix, bobot, tipe_list)

    hasil = list(zip(laptops, skor))
    hasil.sort(key=lambda x: x[1], reverse=True)

    # Ambil nama kategori
    kategori = request.form.get('kategori', 'Custom')

    # Generate PDF
    from pdf_generator import generate_pdf
    pdf_bytes = generate_pdf(hasil, bobot, kriteria_list, kategori)

    from flask import Response
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={
            'Content-Disposition': 'attachment; filename=Rekomendasi_Laptop.pdf'
        }
    )

# ========================
# UPDATE KRITERIA
# ========================
@app.route('/admin/update-kriteria', methods=['POST'])
def update_kriteria():
    if 'admin' not in session:
        return redirect('/admin/login')
    
    cur = mysql.connection.cursor()
    
    # Ambil semua kriteria yang ada
    cur.execute("SELECT id FROM kriteria")
    kriteria_list = cur.fetchall()
    
    for k in kriteria_list:
        kriteria_id = k[0]
        nama = request.form.get(f'nama_{kriteria_id}')
        tipe = request.form.get(f'tipe_{kriteria_id}')
        bobot = request.form.get(f'bobot_{kriteria_id}')
        
        if nama:  # Update jika ada data
            cur.execute("""
                UPDATE kriteria 
                SET nama=%s, tipe=%s, bobot_default=%s 
                WHERE id=%s
            """, (nama, tipe, bobot, kriteria_id))
    
    mysql.connection.commit()
    return redirect('/admin/kelola-kriteria?pesan=Kriteria berhasil diperbarui!')

# ========================
# TAMBAH KRITERIA
# ========================
@app.route('/admin/tambah-kriteria', methods=['POST'])
def tambah_kriteria():
    if 'admin' not in session:
        return redirect('/admin/login')
    
    kode = request.form.get('kode')
    nama = request.form.get('nama')
    tipe = request.form.get('tipe')
    bobot = request.form.get('bobot', 3)
    
    cur = mysql.connection.cursor()
    
    # Cek apakah kode sudah ada
    cur.execute("SELECT id FROM kriteria WHERE kode=%s", (kode,))
    if cur.fetchone():
        return redirect('/admin/kelola-kriteria?pesan=Kode kriteria sudah ada!')
    
    cur.execute("""
        INSERT INTO kriteria (kode, nama, tipe, bobot_default) 
        VALUES (%s, %s, %s, %s)
    """, (kode, nama, tipe, bobot))
    mysql.connection.commit()
    
    return redirect('/admin/kelola-kriteria?pesan=Kriteria berhasil ditambahkan!')

# ========================
# HAPUS KRITERIA
# ========================
@app.route('/admin/hapus-kriteria/<int:id>')
def hapus_kriteria(id):
    if 'admin' not in session:
        return redirect('/admin/login')
    
    cur = mysql.connection.cursor()
    
    # Hapus nilai kriteria dari laptop terlebih dahulu
    cur.execute("DELETE FROM nilai_laptop WHERE kriteria_id=%s", (id,))
    
    # Hapus kriteria
    cur.execute("DELETE FROM kriteria WHERE id=%s", (id,))
    
    mysql.connection.commit()
    return redirect('/admin/kelola-kriteria?pesan=Kriteria berhasil dihapus!')

if __name__ == '__main__':
    app.run(debug=True)