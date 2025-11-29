from flask import Flask
import models 
from models import db

app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False





# Initialize the database
db.init_app(app)





# Create all tables automatically
with app.app_context():
    db.create_all()

    # Check if admin exists
    admin = models.User.query.filter_by(role="admin").first()

    # If no admin exists → create one
    if not admin:
        new_admin = models.User(
            username="admin",
            email="admin@gmail.com",
            password="admin123",
            role="admin"
        )
        db.session.add(new_admin)
        db.session.commit()






@app.route('/')
def home():
    return "Hospital Management System Backend is Running!"



if __name__ == '__main__':
    app.run(debug=True)
