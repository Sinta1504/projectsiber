import smtplib
from email.mime.text import MIMEText

# KITA TULIS LANGSUNG DI SINI (JANGAN PAKAI .ENV DULU)
email_pengirim = "sintanurfiamanila@gmail.com"
password_pengirim = "nqypsztgalqqazsh"  # Password App 16 digit Anda

print("\n=== TES KONEKSI LANGSUNG ===")
print(f"Email    : {email_pengirim}")
print(f"Password : {password_pengirim}")

try:
    print("1. Menghubungi Server Gmail...")
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    
    print("2. Mencoba Login...")
    server.login(email_pengirim, password_pengirim)
    
    print("✅ LOGIN BERHASIL! Password App Anda Valid.")
    print("   (Masalah sebelumnya hanya karena file .env belum terbaca)")
    
    server.quit()
    
except smtplib.SMTPAuthenticationError:
    print("\n❌ LOGIN GAGAL (535).")
    print("   Artinya Password 'fcwhqmxsaaindqpb' ini DITOLAK oleh Google.")
    print("   Solusi: Hapus password ini di Google, dan buat App Password baru lagi.")
except Exception as e:
    print(f"\n❌ Error Lain: {e}")