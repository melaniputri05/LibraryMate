LibraryMate
Library Management System
LibraryMate adalah aplikasi manajemen perpustakaan berbasis web yang dibuat menggunakan Python Flask dan SQLite. Aplikasi ini dikembangkan untuk memenuhi tugas personal **Secure Containerized Application**.

Fitur Aplikasi
- Login dan logout pengguna.
- Dashboard informasi perpustakaan.
- Pengelolaan data buku.
- Peminjaman buku.
- Pengelolaan pengguna.
- Hak akses berdasarkan role Admin dan User.

Teknologi yang Digunakan
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite
- Docker

Keamanan Aplikasi
Beberapa penerapan keamanan pada LibraryMate:
- Password disimpan dalam bentuk hash.
- Autentikasi pengguna menggunakan sistem login.
- Authorization menggunakan Role-Based Access Control (RBAC).
- Secret key dan password awal menggunakan environment variables.
- Container dijalankan menggunakan user non-root.
- Menggunakan `.dockerignore` untuk mengecualikan file yang tidak diperlukan.

Cara Menjalankan Aplikasi
1. Pastikan Docker Desktop sudah berjalan.
2. Build Docker image:

   `docker build -t librarymate-app .`

3. Jalankan container dengan konfigurasi environment dan volume yang sesuai:

   `docker run -d --name librarymate-container -p 5001:5001 -v librarymate_data:/app/instance --env-file .env librarymate-app`

4. Buka browser:

   `http://localhost:5001`

Tujuan Proyek
Mempelajari proses pembuatan aplikasi web, containerization menggunakan Docker, pengujian keamanan, dan penerapan security hardening sederhana.

Pengembang
Mahasiswa S1 Teknik Informatika
