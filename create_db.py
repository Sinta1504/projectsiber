from app import create_app, db, User, Product

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(
        username="admin",
        email="admin@gmail.com",
        phone_whatsapp="+628123456789",
        is_admin=True
    )
    admin.set_password("admin123")
    admin.set_pin("1234")
    db.session.add(admin)

    sample_products = [
        Product(
            name="Nasi Goreng Spesial",
            price=20000,
            image="nasi_goreng_spesial.jpg",
            description="Nasi goreng enak dengan telur, ayam dan udang."
        ),
        Product(
            name="Ayam Geprek Level 5",
            price=18000,
            image="https://images.unsplash.com/ayam_geprek.png",
            description="Ayam geprek pedas mantap."
        ),
        Product(
            name="Kaos Polos Premium",
            price=35000,
            image="kaos_polos.jpg",
            description="Bahan cotton combed 30s."
        ),
        Product(
            name="Hoodie Oversize Hitam",
            price=120000,
            image="hoodie.jpg",
            description="Hoodie kekinian anak muda."
        ),
        Product(
            name="Minyak Goreng 1 Liter",
            price=14000,
            image="minyak.jpg",
            description="Minyak goreng premium."
        ),
        Product(
            name="Susu Bubuk Anak",
            price=65000,
            image="susu.jpg",
            description="Susu formula lengkap."
        ),
        Product(
            name="Keyboard Gaming RGB",
            price=150000,
            image="keyboard.jpg",
            description="Keyboard mechanical RGB."
        ),
        Product(
            name="Mouse Wireless",
            price=70000,
            image="mouse.jpg",
            description="Mouse wireless nyaman."
        ),
    ]

    db.session.add_all(sample_products)
    db.session.commit()

    print("Database berhasil dibuat dengan gambar!")
