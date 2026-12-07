
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from models import user
from models.user import User
from database import get_db

from flask import current_app, jsonify
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

auth = Blueprint("auth", __name__)

@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please complete all required fields.", "danger")

        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")

        elif password != confirm_password:
            flash("Passwords do not match.", "danger")

        elif User.get_by_email(email):
            flash("Email is already registered.", "danger")

        else:
            User.create(name, email, password, "customer")

            flash("Registration successful. Please log in.", "success")

            return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.get_by_email(email)

        if user and user.check_password(password):

            login_user(user)

            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("customer_dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html")


@auth.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))

@auth.route("/google", methods=["POST"])
def google_login():
    data = request.get_json(silent=True) or {}
    credential = data.get("credential")

    if not credential:
        return jsonify({
            "success": False,
            "message": "Google credential is missing."
        }), 400

    client_id = current_app.config.get("GOOGLE_CLIENT_ID")

    if not client_id:
        return jsonify({
            "success": False,
            "message": "Google Sign-In is not configured."
        }), 500

    try:
        google_user = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            client_id
        )

        google_id = google_user.get("sub")
        email = google_user.get("email", "").strip().lower()
        email_verified = google_user.get("email_verified", False)
        name = google_user.get("name") or email.split("@")[0]

        if not google_id or not email or email_verified is not True:
            return jsonify({
                "success": False,
                "message": "Google account verification failed."
            }), 401

        user = User.get_by_google_id(google_id)

        if user is None:
            existing_user = User.get_by_email(email)

            if existing_user:
                return jsonify({
                    "success": False,
                    "message": (
                        "An account with this email already exists. "
                        "Please sign in using your password first."
                    )
                }), 409

            user = User.create_google_user(
                name=name,
                email=email,
                google_id=google_id
            )

        if user.role != "customer":
            return jsonify({
                "success": False,
                "message": "This Google login is not available for admin accounts."
            }), 403

        login_user(user)

        if not user.password_hash:
            redirect_url = url_for("auth.set_password")
        else:
            redirect_url = url_for("customer_dashboard")

        return jsonify({
            "success": True,
            "redirect": redirect_url
        })

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Invalid or expired Google credential."
        }), 401

@auth.route("/set-password", methods=["GET", "POST"])
@login_required
def set_password():
    # Only Google users without a password can use this page
    if current_user.password_hash:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

        elif password != confirm_password:
            flash(
                "Passwords do not match.",
                "danger"
            )

        else:
            User.set_password(current_user.id, password)

            flash(
                "Registration successful! Your password has been set.",
                "success"
            )

            return redirect(url_for("dashboard"))

    return render_template("set_password.html")