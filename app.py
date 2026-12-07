"""
app.py - Main Flask application for FoodBridge.

FoodBridge connects food donors (restaurants, events, households) with
receivers (NGOs, shelters, community kitchens) to reduce food waste.
"""

import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

import database

# Standard list of food categories used across forms and filters
FOOD_CATEGORIES = [
    "Cooked Meals",
    "Bakery & Bread",
    "Fruits & Vegetables",
    "Packaged & Dry Goods",
    "Dairy & Beverages",
    "Other",
]


def create_app(db_path=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    # Secret key for signing Flask session cookies
    app.secret_key = os.environ.get("FOODBRIDGE_SECRET_KEY", "foodbridge-college-mini-project-secret-key")

    # Store optional custom DB path (useful for automated testing)
    app.config["DATABASE_PATH"] = db_path or database.DATABASE_PATH

    # Automatically initialize database tables when the app starts
    database.init_db(app.config["DATABASE_PATH"])

    def db():
        """Shortcut to get the configured database path."""
        return app.config["DATABASE_PATH"]

    # ------------------------------------------------------------------
    # Context Processor (variables available in all Jinja2 templates)
    # ------------------------------------------------------------------
    @app.context_processor
    def inject_globals():
        return {
            "food_categories": FOOD_CATEGORIES,
            "current_time": database.current_timestamp(),
            "current_year": datetime.now().year,
        }

    # ------------------------------------------------------------------
    # Authentication and Role-Protection Decorators
    # ------------------------------------------------------------------
    def login_required(view_func):
        """Ensure the user is logged in before accessing a route."""
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("login"))
            return view_func(*args, **kwargs)
        return wrapped_view

    def role_required(required_role):
        """Ensure the logged-in user has the expected role ('donor' or 'receiver')."""
        def decorator(view_func):
            @wraps(view_func)
            def wrapped_view(*args, **kwargs):
                if "user_id" not in session:
                    flash("Please log in to access this page.", "warning")
                    return redirect(url_for("login"))

                user_role = session.get("user_role")
                if user_role != required_role:
                    flash(
                        f"Access denied. Only {required_role} accounts can access that page.",
                        "danger",
                    )
                    if user_role == "donor":
                        return redirect(url_for("donor_dashboard"))
                    if user_role == "receiver":
                        return redirect(url_for("receiver_dashboard"))
                    return redirect(url_for("index"))

                return view_func(*args, **kwargs)
            return wrapped_view
        return decorator

    # ------------------------------------------------------------------
    # 1. Home Route
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        stats = database.get_platform_stats(db())
        recent_available = database.get_available_donations(db_path=db())[:6]
        return render_template(
            "index.html",
            stats=stats,
            recent_available=recent_available,
        )

    # ------------------------------------------------------------------
    # 2. User Registration
    # ------------------------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if "user_id" in session:
            return redirect(
                url_for("donor_dashboard")
                if session.get("user_role") == "donor"
                else url_for("receiver_dashboard")
            )

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")
            role = request.form.get("role", "").strip().lower()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()

            # Validate required fields
            if not all([name, email, password, confirm_password, role, phone, address]):
                flash("All fields are required. Please complete the form.", "danger")
                return render_template("register.html", form_data=request.form)

            if role not in ("donor", "receiver"):
                flash("Please select a valid account role (Donor or Receiver).", "danger")
                return render_template("register.html", form_data=request.form)

            if len(password) < 6:
                flash("Password must be at least 6 characters long.", "danger")
                return render_template("register.html", form_data=request.form)

            if password != confirm_password:
                flash("Passwords do not match. Please try again.", "danger")
                return render_template("register.html", form_data=request.form)

            # Check if email is already registered
            existing_user = database.get_user_by_email(email, db())
            if existing_user:
                flash("An account with this email already exists. Please log in.", "warning")
                return redirect(url_for("login"))

            # Hash the password securely with Werkzeug before storing
            password_hash = generate_password_hash(password)
            database.create_user(name, email, password_hash, role, phone, address, db())

            flash("Registration successful! You can now log in to your account.", "success")
            return redirect(url_for("login"))

        return render_template("register.html", form_data={})

    # ------------------------------------------------------------------
    # 3. User Login and Logout
    # ------------------------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            return redirect(
                url_for("donor_dashboard")
                if session.get("user_role") == "donor"
                else url_for("receiver_dashboard")
            )

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter both email and password.", "danger")
                return render_template("login.html", email=email)

            user = database.get_user_by_email(email, db())
            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Invalid email or password. Please try again.", "danger")
                return render_template("login.html", email=email)

            # Store user details in Flask session
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]
            session["user_role"] = user["role"]
            session["user_address"] = user["address"]

            flash(f"Welcome back, {user['name']}!", "success")
            if user["role"] == "donor":
                return redirect(url_for("donor_dashboard"))
            return redirect(url_for("receiver_dashboard"))

        return render_template("login.html", email="")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out successfully.", "info")
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # 4. Donor Dashboard
    # ------------------------------------------------------------------
    @app.route("/donor/dashboard")
    @login_required
    @role_required("donor")
    def donor_dashboard():
        donor_id = session["user_id"]
        stats = database.get_donor_stats(donor_id, db())
        recent_donations = database.get_donor_donations(donor_id, db_path=db())[:6]
        return render_template(
            "donor_dashboard.html",
            stats=stats,
            recent_donations=recent_donations,
        )

    # ------------------------------------------------------------------
    # 5. Receiver Dashboard
    # ------------------------------------------------------------------
    @app.route("/receiver/dashboard")
    @login_required
    @role_required("receiver")
    def receiver_dashboard():
        receiver_id = session["user_id"]
        stats = database.get_receiver_stats(receiver_id, db())
        available_donations = database.get_available_donations(db_path=db())[:6]
        recent_claims = database.get_receiver_claims(receiver_id, db())[:5]
        return render_template(
            "receiver_dashboard.html",
            stats=stats,
            available_donations=available_donations,
            recent_claims=recent_claims,
        )

    # ------------------------------------------------------------------
    # 6. Add Food Donation (Donor only)
    # ------------------------------------------------------------------
    @app.route("/add-food", methods=["GET", "POST"])
    @login_required
    @role_required("donor")
    def add_food():
        if request.method == "POST":
            food_name = request.form.get("food_name", "").strip()
            category = request.form.get("category", "").strip()
            quantity = request.form.get("quantity", "").strip()
            description = request.form.get("description", "").strip()
            pickup_address = request.form.get("pickup_address", "").strip()
            deadline_raw = request.form.get("deadline", "").strip()

            # Validate all required fields
            if not all([food_name, category, quantity, description, pickup_address, deadline_raw]):
                flash("All donation fields are required.", "danger")
                return render_template("add_food.html", form_data=request.form)

            if category not in FOOD_CATEGORIES:
                flash("Please choose a valid food category.", "danger")
                return render_template("add_food.html", form_data=request.form)

            parsed_deadline = database.parse_deadline(deadline_raw)
            if parsed_deadline is None:
                flash("Please enter a valid collection deadline date and time.", "danger")
                return render_template("add_food.html", form_data=request.form)

            if parsed_deadline <= datetime.now():
                flash("Collection deadline must be in the future.", "danger")
                return render_template("add_food.html", form_data=request.form)

            formatted_deadline = parsed_deadline.strftime("%Y-%m-%d %H:%M")

            database.create_donation(
                donor_id=session["user_id"],
                food_name=food_name,
                category=category,
                quantity=quantity,
                description=description,
                pickup_address=pickup_address,
                deadline=formatted_deadline,
                db_path=db(),
            )

            flash(f"Donation '{food_name}' has been listed successfully!", "success")
            return redirect(url_for("my_donations"))

        default_form = {
            "pickup_address": session.get("user_address", ""),
        }
        return render_template("add_food.html", form_data=default_form)

    # ------------------------------------------------------------------
    # 7 & 8. Browse Available Food & Search by Name and Category
    # ------------------------------------------------------------------
    @app.route("/available-food")
    def available_food():
        search_query = request.args.get("search", "").strip()
        selected_category = request.args.get("category", "All").strip()

        donations = database.get_available_donations(
            search_query=search_query,
            category=selected_category,
            db_path=db(),
        )

        return render_template(
            "available_food.html",
            donations=donations,
            search_query=search_query,
            selected_category=selected_category,
        )

    # ------------------------------------------------------------------
    # 9. Claim Food Donation (Receiver only, Transactional)
    # ------------------------------------------------------------------
    @app.route("/claim-food/<int:donation_id>", methods=["POST"])
    @login_required
    @role_required("receiver")
    def claim_food(donation_id):
        receiver_id = session["user_id"]
        success, message = database.claim_donation_transaction(
            donation_id=donation_id,
            receiver_id=receiver_id,
            db_path=db(),
        )

        if success:
            flash(message, "success")
            return redirect(url_for("my_claims"))

        flash(message, "danger")
        return redirect(url_for("available_food"))

    # ------------------------------------------------------------------
    # 10. Mark Donation as Collected (Donor who created it only)
    # ------------------------------------------------------------------
    @app.route("/mark-collected/<int:donation_id>", methods=["POST"])
    @login_required
    @role_required("donor")
    def mark_collected(donation_id):
        donor_id = session["user_id"]
        success, message = database.mark_donation_collected(
            donation_id=donation_id,
            donor_id=donor_id,
            db_path=db(),
        )

        flash(message, "success" if success else "danger")
        next_page = request.form.get("next") or request.referrer
        if next_page and "/donor/dashboard" in next_page:
            return redirect(url_for("donor_dashboard"))
        return redirect(url_for("my_donations"))

    # ------------------------------------------------------------------
    # 11. View Donation History (Donor: my_donations, Receiver: my_claims)
    # ------------------------------------------------------------------
    @app.route("/my-donations")
    @login_required
    @role_required("donor")
    def my_donations():
        donor_id = session["user_id"]
        status_filter = request.args.get("status", "all").strip().lower()
        if status_filter not in ("all", "available", "claimed", "collected", "expired"):
            status_filter = "all"

        donations = database.get_donor_donations(
            donor_id=donor_id,
            status_filter=status_filter,
            db_path=db(),
        )
        stats = database.get_donor_stats(donor_id, db())

        return render_template(
            "my_donations.html",
            donations=donations,
            stats=stats,
            status_filter=status_filter,
        )

    @app.route("/my-claims")
    @login_required
    @role_required("receiver")
    def my_claims():
        receiver_id = session["user_id"]
        claims = database.get_receiver_claims(receiver_id, db())
        stats = database.get_receiver_stats(receiver_id, db())
        return render_template(
            "my_claims.html",
            claims=claims,
            stats=stats,
        )

    # ------------------------------------------------------------------
    # 12. About Page
    # ------------------------------------------------------------------
    @app.route("/about")
    def about():
        stats = database.get_platform_stats(db())
        return render_template("about.html", stats=stats)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
