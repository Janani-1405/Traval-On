from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename
from sqlalchemy.engine import URL
app = Flask(__name__)

# Secret key from Render environment variables
app.secret_key = os.environ.get("SECRET_KEY")

# Upload folder
app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "uploads"
)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)



app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("TIDB_USER"),
    password=os.getenv("TIDB_PASSWORD"),
    host=os.getenv("TIDB_HOST"),
    port=int(os.getenv("TIDB_PORT", "4000")),
    database=os.getenv("TIDB_DATABASE", "traval_on"),
    query={
        "ssl_verify_cert": "true",
        "ssl_verify_identity": "true"
    }
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
class User(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    password = db.Column(db.String(255), nullable=False)

    photo = db.Column(db.String(255))
class Trip(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    destination = db.Column(db.String(100), nullable=False)

    travel_date = db.Column(db.String(100))

    travelers = db.Column(db.Integer)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
class Booking(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(150))

    details = db.Column(db.String(255))

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))

class Journal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text, nullable=False)
    photo = db.Column(db.String(255))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))




@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        print("REGISTER BUTTON CLICKED")

        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        print("Name:", name)
        print("Email:", email)

        try:
            hashed_password = generate_password_hash(password)

            user = User(
                name=name,
                email=email,
                password=hashed_password
            )

            db.session.add(user)
            db.session.commit()

            print("USER SAVED SUCCESSFULLY")

            return redirect(url_for("login"))

        except Exception as e:
            db.session.rollback()
            print("DATABASE ERROR:", e)
            return f"Database Error: {e}"

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            session["user_id"] = user.id
            session["user_name"] = user.name

            return redirect(url_for("home"))

        return "Invalid email or password"

    return render_template("login.html")


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    if not user:
        session.clear()
        return redirect(url_for("login"))

    return render_template(
        "home.html",
        user=user,
        name=user.name
    )
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

@app.route("/test-db")
def test_db():
    try:
        db.session.execute(db.text("SELECT 1"))
        return "✅ MySQL Database Connected Successfully!"
    except Exception as e:
        return f"❌ Database Connection Failed: {e}"


@app.route("/trips")
def trips():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_trips = Trip.query.filter_by(
        user_id=session["user_id"]
    ).all()

    destinations_count = len(set(
        trip.destination.strip().lower()
        for trip in user_trips
        if trip.destination
    ))

    return render_template(
        "trips.html",
        trips=user_trips,
        destinations_count=destinations_count
    )

@app.route("/add-trip", methods=["POST"])
def add_trip():
    if "user_id" not in session:
        return redirect(url_for("login"))

    destination = request.form["destination"]
    travel_date = request.form["travel_date"]
    travelers = request.form["travelers"]

    new_trip = Trip(
        destination=destination,
        travel_date=travel_date,
        travelers=travelers,
        user_id=session["user_id"]
    )

    db.session.add(new_trip)
    db.session.commit()

    return redirect(url_for("trips")) 

@app.route("/bookings")
def bookings():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_bookings = Booking.query.filter_by(
        user_id=session["user_id"]
    ).all()

    return render_template(
        "bookings.html",
        bookings=user_bookings
    )
@app.route("/add-booking", methods=["POST"])
def add_booking():

    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form["title"]
    details = request.form["details"]

    new_booking = Booking(
        title=title,
        details=details,
        user_id=session["user_id"]
    )

    db.session.add(new_booking)
    db.session.commit()

    return redirect(url_for("bookings"))
@app.route("/expenses")
def expenses():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_expenses = Expense.query.filter_by(
        user_id=session["user_id"]
    ).all()

    total_expense = sum(
        float(expense.amount) for expense in user_expenses
    )

    return render_template(
        "expenses.html",
        expenses=user_expenses,
        total_expense=total_expense
    )

@app.route("/add-expense", methods=["POST"])
def add_expense():

    if "user_id" not in session:
        return redirect(url_for("login"))

    name = request.form.get("name", "").strip()
    amount = request.form.get("amount", type=float)

    if not name or amount is None or amount <= 0:
        return redirect(url_for("expenses"))

    new_expense = Expense(
        name=name,
        amount=amount,
        user_id=session["user_id"]
    )

    db.session.add(new_expense)
    db.session.commit()

    return redirect(url_for("expenses"))
@app.route("/journal")
def journal():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_journals = Journal.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Journal.id.desc()).all()

    return render_template(
        "journal.html",
        journals=user_journals
    )
@app.route("/add-journal", methods=["POST"])
def add_journal():

    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form["title"]
    content = request.form["content"]

    photo = request.files.get("photo")

    filename = None

    if photo and photo.filename:

        filename = secure_filename(photo.filename)

        photo.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

    new_journal = Journal(
        title=title,
        content=content,
        photo=filename,
        user_id=session["user_id"]
    )

    db.session.add(new_journal)
    db.session.commit()

    return redirect(url_for("journal"))

@app.route("/navigation")
def navigation():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("navigation.html")

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    return render_template(
        "profile.html",
        user=user
    )

@app.route("/upload-profile-photo", methods=["POST"])
def upload_profile_photo():

    if "user_id" not in session:
        return redirect(url_for("login"))

    photo = request.files.get("photo")

    if photo and photo.filename:

        filename = secure_filename(photo.filename)

        photo.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

        user = User.query.get(session["user_id"])

        user.photo = filename

        db.session.commit()

    return redirect(url_for("profile"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=False)