
import os

from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, abort
)

from flask_sqlalchemy import SQLAlchemy

from flask_login import (
    LoginManager, UserMixin,
    login_user, logout_user,
    login_required, current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from dotenv import load_dotenv


# =====================================
# KONFIGURASI APLIKASI
# =====================================

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
USER_PASSWORD = os.getenv("USER_PASSWORD")

if not SECRET_KEY or not ADMIN_PASSWORD or not USER_PASSWORD:
    raise RuntimeError(
        "Konfigurasi keamanan belum lengkap. Periksa file .env"
    )

app = Flask(__name__)

app.config.update(
    SECRET_KEY=SECRET_KEY,
    SQLALCHEMY_DATABASE_URI="sqlite:///library.db",
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    REMEMBER_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SECURE=False
)

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# =====================================
# PEMBATASAN AKSES ADMIN
# =====================================

def admin_required(function):
    @wraps(function)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != "admin":
            abort(404)

        return function(*args, **kwargs)

    return decorated_function


# =====================================
# MODEL DATABASE
# =====================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(200), nullable=False)
    penulis = db.Column(db.String(150), nullable=False)
    kategori = db.Column(db.String(100), nullable=False)
    stok = db.Column(db.Integer, nullable=False, default=0)


class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    book_id = db.Column(
        db.Integer,
        db.ForeignKey("book.id"),
        nullable=False
    )

    status = db.Column(
        db.String(50),
        nullable=False,
        default="Dipinjam"
    )

    user = db.relationship("User", backref="loans")
    book = db.relationship("Book", backref="loans")


# =====================================
# LOGIN MANAGER
# =====================================

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# =====================================
# INISIALISASI DATABASE DAN AKUN
# =====================================

with app.app_context():
    db.create_all()

    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin = User(
            username="admin",
            password=generate_password_hash(ADMIN_PASSWORD),
            role="admin"
        )
        db.session.add(admin)

    mahasiswa = User.query.filter_by(username="mahasiswa").first()

    if not mahasiswa:
        mahasiswa = User(
            username="mahasiswa",
            password=generate_password_hash(USER_PASSWORD),
            role="user"
        )
        db.session.add(mahasiswa)

    db.session.commit()


# =====================================
# LOGIN
# =====================================

@app.route("/", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)

            flash("Login berhasil. Selamat datang!", "success")

            return redirect(url_for("dashboard"))

        flash("Username atau password salah!", "error")

    return render_template("login.html")


# =====================================
# DASHBOARD
# =====================================

@app.route("/dashboard")
@login_required
def dashboard():
    total_buku = Book.query.count()
    total_peminjaman = Loan.query.count()
    total_user = User.query.count()

    return render_template(
        "dashboard.html",
        total_buku=total_buku,
        total_peminjaman=total_peminjaman,
        total_user=total_user
    )


# =====================================
# DATA BUKU
# =====================================

@app.route("/buku")
@login_required
def buku():
    daftar_buku = Book.query.order_by(Book.id.desc()).all()

    return render_template(
        "buku.html",
        buku=daftar_buku
    )


# =====================================
# TAMBAH BUKU
# =====================================

@app.route("/buku/tambah", methods=["POST"])
@admin_required
def tambah_buku():
    judul = request.form.get("judul", "").strip()
    penulis = request.form.get("penulis", "").strip()
    kategori = request.form.get("kategori", "").strip()

    try:
        stok = int(request.form.get("stok", 0))
    except ValueError:
        flash("Stok harus berupa angka!", "error")
        return redirect(url_for("buku"))

    if not judul or not penulis or not kategori or stok < 0:
        flash("Data buku tidak valid!", "error")
        return redirect(url_for("buku"))

    data = Book(
        judul=judul,
        penulis=penulis,
        kategori=kategori,
        stok=stok
    )

    db.session.add(data)
    db.session.commit()

    flash("Buku berhasil ditambahkan!", "success")

    return redirect(url_for("buku"))


# =====================================
# EDIT BUKU
# =====================================

@app.route("/buku/edit/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_buku(id):
    data = db.session.get(Book, id)

    if not data:
        abort(404)

    if request.method == "POST":
        judul = request.form.get("judul", "").strip()
        penulis = request.form.get("penulis", "").strip()
        kategori = request.form.get("kategori", "").strip()

        try:
            stok = int(request.form.get("stok", 0))
        except ValueError:
            flash("Stok harus berupa angka!", "error")
            return redirect(url_for("edit_buku", id=id))

        if not judul or not penulis or not kategori or stok < 0:
            flash("Data buku tidak valid!", "error")
            return redirect(url_for("edit_buku", id=id))

        data.judul = judul
        data.penulis = penulis
        data.kategori = kategori
        data.stok = stok

        db.session.commit()

        flash("Data buku berhasil diperbarui!", "success")

        return redirect(url_for("buku"))

    return render_template("edit_buku.html", buku=data)


# =====================================
# HAPUS BUKU
# =====================================

@app.route("/buku/hapus/<int:id>", methods=["POST"])
@admin_required
def hapus_buku(id):
    data = db.session.get(Book, id)

    if not data:
        abort(404)

    riwayat = Loan.query.filter_by(book_id=id).first()

    if riwayat:
        flash(
            "Buku tidak dapat dihapus karena memiliki riwayat peminjaman.",
            "error"
        )
        return redirect(url_for("buku"))

    db.session.delete(data)
    db.session.commit()

    flash("Buku berhasil dihapus!", "success")

    return redirect(url_for("buku"))


# =====================================
# PEMINJAMAN BUKU
# =====================================

@app.route("/peminjaman", methods=["GET", "POST"])
@login_required
def peminjaman():
    if request.method == "POST":
        try:
            book_id = int(request.form.get("book_id"))
        except (ValueError, TypeError):
            flash("Pilihan buku tidak valid!", "error")
            return redirect(url_for("peminjaman"))

        data_buku = db.session.get(Book, book_id)

        if not data_buku:
            flash("Buku tidak ditemukan!", "error")
            return redirect(url_for("peminjaman"))

        if data_buku.stok <= 0:
            flash("Stok buku sedang habis!", "error")
            return redirect(url_for("peminjaman"))

        data_buku.stok -= 1

        pinjaman = Loan(
            user_id=current_user.id,
            book_id=data_buku.id,
            status="Dipinjam"
        )

        db.session.add(pinjaman)
        db.session.commit()

        flash("Peminjaman buku berhasil!", "success")

        return redirect(url_for("peminjaman"))

    if current_user.role == "admin":
        daftar_peminjaman = Loan.query.order_by(Loan.id.desc()).all()
    else:
        daftar_peminjaman = Loan.query.filter_by(
            user_id=current_user.id
        ).order_by(Loan.id.desc()).all()

    daftar_buku = Book.query.filter(Book.stok > 0).all()

    return render_template(
        "peminjaman.html",
        peminjaman=daftar_peminjaman,
        buku=daftar_buku
    )


# =====================================
# PENGEMBALIAN BUKU
# =====================================

@app.route("/pengembalian/<int:id>", methods=["POST"])
@login_required
def pengembalian(id):
    pinjaman = db.session.get(Loan, id)

    if not pinjaman:
        abort(404)

    if (
        pinjaman.user_id != current_user.id
        and current_user.role != "admin"
    ):
        abort(404)

    if pinjaman.status == "Dikembalikan":
        flash("Buku sudah dikembalikan!", "error")
        return redirect(url_for("peminjaman"))

    pinjaman.status = "Dikembalikan"
    pinjaman.book.stok += 1

    db.session.commit()

    flash("Buku berhasil dikembalikan!", "success")

    return redirect(url_for("peminjaman"))


# =====================================
# KELOLA PENGGUNA
# =====================================

@app.route("/admin")
@admin_required
def admin():
    users = User.query.order_by(User.id.asc()).all()

    return render_template(
        "admin.html",
        users=users
    )


# =====================================
# EDIT PENGGUNA
# =====================================

@app.route(
    "/admin/pengguna/edit/<int:id>",
    methods=["GET", "POST"]
)
@admin_required
def edit_pengguna(id):
    pengguna = db.session.get(User, id)

    if not pengguna:
        abort(404)

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "").strip().lower()

        if not username:
            flash("Username tidak boleh kosong!", "error")
            return redirect(url_for("edit_pengguna", id=id))

        username_lain = User.query.filter(
            User.username == username,
            User.id != id
        ).first()

        if username_lain:
            flash("Username sudah digunakan!", "error")
            return redirect(url_for("edit_pengguna", id=id))

        if role not in ["admin", "user"]:
            flash("Role tidak valid!", "error")
            return redirect(url_for("edit_pengguna", id=id))

        pengguna.username = username

        if password:
            pengguna.password = generate_password_hash(password)

        if pengguna.id != current_user.id:
            pengguna.role = role

        db.session.commit()

        flash("Data pengguna berhasil diperbarui!", "success")

        return redirect(url_for("admin"))

    return render_template(
        "edit_pengguna.html",
        pengguna=pengguna
    )


# =====================================
# HAPUS PENGGUNA
# =====================================

@app.route(
    "/admin/pengguna/hapus/<int:id>",
    methods=["POST"]
)
@admin_required
def hapus_pengguna(id):
    pengguna = db.session.get(User, id)

    if not pengguna:
        abort(404)

    if pengguna.id == current_user.id:
        flash("Anda tidak dapat menghapus akun sendiri!", "error")
        return redirect(url_for("admin"))

    riwayat = Loan.query.filter_by(user_id=id).first()

    if riwayat:
        flash(
            "Pengguna tidak dapat dihapus karena memiliki riwayat peminjaman.",
            "error"
        )
        return redirect(url_for("admin"))

    db.session.delete(pengguna)
    db.session.commit()

    flash("Pengguna berhasil dihapus!", "success")

    return redirect(url_for("admin"))


# =====================================
# LOGOUT
# =====================================

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Anda berhasil logout.", "success")
    return redirect(url_for("login"))


# =====================================
# MENJALANKAN APLIKASI
# =====================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False
    )
 