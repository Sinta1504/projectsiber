import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = "rahasia_flask_anda"

    # DATABASE
    SQLALCHEMY_DATABASE_URI = "sqlite:///database.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # EMAIL (GMAIL SMTP)
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "emailkamu@gmail.com"
    MAIL_PASSWORD = "PASSWORD_APLIKASI_GMAIL"
    MAIL_DEFAULT_SENDER = "emailkamu@gmail.com"
    # Twilio (WhatsApp)
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
    TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")  # e.g. "whatsapp:+1415xxxxxxx"

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret-change")
