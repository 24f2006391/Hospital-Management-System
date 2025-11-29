from flask import Flask
from models import db, User
from routes import routes  # blueprint with all routes

app = Flask(__name__)

# Secret key for sessions
app.secret_key = "mysecretkey123"   # change later

# Database configuration
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hospital.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize the database with this app
db.init_app(app)

# Register blueprint
app.register_blueprint(routes)

# Create tables and default admin
with app.app_context():
    db.create_all()

    admin = User.query.filter_by(role="admin").first()
    if not admin:
        admin = User(
            username="admin",
            email="admin@gmail.com",
            password="admin123",  # plain text for now
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: admin / admin123")


if __name__ == "__main__":
    app.run(debug=True)
