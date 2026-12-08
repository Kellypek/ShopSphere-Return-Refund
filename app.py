
from flask import Flask, render_template, redirect, url_for, request, flash
from werkzeug.utils import secure_filename
from flask_login import LoginManager, login_required, current_user
from werkzeug.security import check_password_hash
from flask import send_from_directory, abort

from config import Config
from database import close_db, init_db, get_db
from models.user import User
from routes.auth import auth
from routes.decorators import role_required

import os
import uuid
import math

login_manager = LoginManager()


def create_app():

    app = Flask(__name__)
    app.config.from_object(Config)

    @app.context_processor
    def inject_google_client_id():
        return {
            "google_client_id": app.config["GOOGLE_CLIENT_ID"]
        }

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    app.teardown_appcontext(close_db)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.get_by_id(int(user_id))
        except (ValueError, TypeError):
            return None

    app.register_blueprint(auth)

    @app.cli.command("init-db")
    def initialize_database():
        init_db()
        print("ShopSphere database initialized successfully.")

    @app.route("/")
    def home():
        return redirect(url_for("auth.login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        if not current_user.password_hash:
            return redirect(url_for("auth.set_password"))

        if current_user.role == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("customer_dashboard"))

    @app.route("/customer/dashboard")
    @role_required("customer")
    def customer_dashboard():

        db = get_db()
        user_id = current_user.id

        # Total Orders
        total_orders = db.execute(
            """
            SELECT COUNT(*)
            FROM orders
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        # Total Return Requests
        total_returns = db.execute(
            """
            SELECT COUNT(*)
            FROM return_requests
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()[0]

        # Pending Return Requests
        pending_returns = db.execute(
            """
            SELECT COUNT(*)
            FROM return_requests
            WHERE user_id = ?
            AND status = 'pending'
            """,
            (user_id,)
        ).fetchone()[0]

        # Total Completed Refunds
        total_refunds = db.execute(
            """
            SELECT COALESCE(SUM(refunds.amount), 0)
            FROM refunds
            JOIN return_requests
                ON refunds.return_request_id = return_requests.id
            WHERE return_requests.user_id = ?
            AND refunds.status = 'completed'
            """,
            (user_id,)
        ).fetchone()[0]

        # Recent Orders
        recent_orders = db.execute(
            """
            SELECT *
            FROM orders
            WHERE user_id = ?
            ORDER BY order_date DESC
            LIMIT 5
            """,
            (user_id,)
        ).fetchall()

        return render_template(
            "customer/dashboard.html",
            total_orders=total_orders,
            total_returns=total_returns,
            pending_returns=pending_returns,
            total_refunds=total_refunds,
            recent_orders=recent_orders
        )
    
    @app.route("/customer/product")
    @role_required("customer")
    def customer_product():

        db = get_db()

        products = db.execute("""
            SELECT *
            FROM products
            WHERE is_active = 1
            ORDER BY
                CASE
                    WHEN category = 'Value Bundle' THEN 2
                    ELSE 1
                END,
                product_name
        """).fetchall()

        return render_template(
            "customer/product.html",
            products=products
        )

    @app.route("/customer/order")
    @role_required("customer")
    def customer_order():
        db = get_db()

        # Get orders belonging to the logged-in customer only
        orders = db.execute("""
            SELECT
                id,
                order_number,
                order_date,
                total_amount,
                status
            FROM orders
            WHERE user_id = ?
            ORDER BY order_date DESC, id DESC
        """, (current_user.id,)).fetchall()

        # Get the products for each order
        orders_with_items = []

        for order in orders:
            items = db.execute("""
                SELECT
                    oi.quantity,
                    oi.unit_price,
                    p.product_name
                FROM order_items oi
                LEFT JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
                ORDER BY oi.id
            """, (order["id"],)).fetchall()

            orders_with_items.append({
                "order": order,
                "items": items
            })

        return render_template(
            "customer/order.html",
            orders=orders_with_items
        )
    
    @app.route("/customer/return-request", methods=["GET", "POST"])
    @role_required("customer")
    def customer_return_request():

        db = get_db()

        upload_folder = os.path.join(
            app.instance_path,
            "return_uploads"
        )

        os.makedirs(upload_folder, exist_ok=True)

        allowed_extensions = {
            "jpg", "jpeg", "png", "webp", "pdf"
        }

        max_file_size = 5 * 1024 * 1024  # 5 MB
        max_files = 3

        if request.method == "POST":

            order_id = request.form.get("order_id")
            reason = request.form.get("reason")
            description = request.form.get("description", "").strip()

            # Verify that the order belongs to this customer
            order = db.execute("""
                SELECT id
                FROM orders
                WHERE id = ? AND user_id = ?
                AND LOWER(status) = 'completed'
            """, (order_id, current_user.id)).fetchone()

            if not order:
                flash("Please select a valid completed order.", "danger")
                return redirect(url_for("customer_return_request"))

            if not reason:
                flash("Please select a return reason.", "danger")
                return redirect(url_for("customer_return_request"))

            # Get uploaded files
            uploaded_files = [
                file for file in request.files.getlist("attachments")
                if file and file.filename.strip()
            ]

            if len(uploaded_files) > max_files:
                flash("You can upload a maximum of 3 files.", "danger")
                return redirect(url_for("customer_return_request"))

            files_to_save = []

            # Validate all files before saving
            for file in uploaded_files:

                original_name = secure_filename(file.filename)

                if not original_name:
                    flash("Invalid filename.", "danger")
                    return redirect(url_for("customer_return_request"))

                extension = original_name.rsplit(".", 1)[-1].lower() \
                    if "." in original_name else ""

                if extension not in allowed_extensions:
                    flash(
                        "Only JPG, JPEG, PNG, WEBP and PDF files are allowed.",
                        "danger"
                    )
                    return redirect(url_for("customer_return_request"))

                file_data = file.stream.read(max_file_size + 1)

                if len(file_data) > max_file_size:
                    flash("Each file must be 5 MB or smaller.", "danger")
                    return redirect(url_for("customer_return_request"))

                files_to_save.append({
                    "original_filename": original_name,
                    "extension": extension,
                    "data": file_data
                })

            # Create return request
            cursor = db.execute("""
                INSERT INTO return_requests
                (order_id, user_id, reason, description)
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                current_user.id,
                reason,
                description
            ))

            return_request_id = cursor.lastrowid

            # Save uploaded attachments
            for uploaded in files_to_save:

                stored_filename = (
                    uuid.uuid4().hex + "." + uploaded["extension"]
                )

                file_path = os.path.join(
                    upload_folder,
                    stored_filename
                )

                with open(file_path, "wb") as destination:
                    destination.write(uploaded["data"])

                db.execute("""
                    INSERT INTO return_attachments
                    (
                        return_request_id,
                        original_filename,
                        stored_filename
                    )
                    VALUES (?, ?, ?)
                """, (
                    return_request_id,
                    uploaded["original_filename"],
                    stored_filename
                ))

            db.commit()

            flash(
                "Your return request has been submitted successfully.",
                "success"
            )

            return redirect(url_for("customer_return_request"))

        # Get customer's completed orders
        orders = db.execute("""
            SELECT id, order_number, order_date, total_amount
            FROM orders
            WHERE user_id = ?
            AND LOWER(status) = 'completed'
            ORDER BY order_date DESC, id DESC
        """, (current_user.id,)).fetchall()

        # Get customer's return requests
        return_requests = db.execute("""
            SELECT
                rr.id,
                rr.reason,
                rr.description,
                rr.status,
                rr.requested_at,
                o.order_number
            FROM return_requests rr
            JOIN orders o ON rr.order_id = o.id
            WHERE rr.user_id = ?
            ORDER BY rr.requested_at DESC, rr.id DESC
        """, (current_user.id,)).fetchall()

        return render_template(
            "customer/return_request.html",
            orders=orders,
            return_requests=return_requests
        )
    
    @app.route("/customer/refund")
    @role_required("customer")
    def customer_refund():

        db = get_db()

        refunds = db.execute(
            """
            SELECT
                r.id,
                r.amount,
                r.status,
                r.reference_number,
                r.processed_at,

                rr.reason,
                rr.requested_at,

                o.order_number,
                o.order_date

            FROM refunds r

            JOIN return_requests rr
                ON r.return_request_id = rr.id

            JOIN orders o
                ON rr.order_id = o.id

            WHERE rr.user_id = ?

            ORDER BY r.id DESC
            """,
            (current_user.id,)
        ).fetchall()

        return render_template(
            "customer/refund.html",
            refunds=refunds
        )

    @app.route("/customer/profile", methods=["GET", "POST"])
    @role_required("customer")
    def customer_profile():

        db = get_db()

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            # Update name
            if not name:
                flash("Name cannot be empty.", "danger")

            elif len(name) > 100:
                flash("Name must not exceed 100 characters.", "danger")

            else:
                db.execute(
                    """
                    UPDATE users
                    SET name = ?
                    WHERE id = ?
                    """,
                    (name, current_user.id)
                )
                db.commit()

                # Change password only when a new password is provided
                if new_password:

                    user = User.get_by_id(current_user.id)

                    if not user.check_password(current_password):
                        flash("Your current password is incorrect.", "danger")

                    elif len(new_password) < 8:
                        flash("New password must contain at least 8 characters.", "danger")

                    elif new_password != confirm_password:
                        flash("New passwords do not match.", "danger")

                    else:
                        User.set_password(current_user.id, new_password)
                        flash("Your profile and password have been updated.", "success")

                else:
                    flash("Your profile has been updated successfully.", "success")

                # Refresh logged-in user information
                refreshed_user = User.get_by_id(current_user.id)

                from flask_login import login_user
                login_user(refreshed_user)

            return redirect(url_for("customer_profile"))

        return render_template("customer/profile.html")

    @app.route("/admin/dashboard")
    @role_required("admin")
    def admin_dashboard():
        db = get_db()

        # Total customers
        total_customers = db.execute("""
            SELECT COUNT(*)
            FROM users
            WHERE role = 'customer'
        """).fetchone()[0]

        # Total orders
        total_orders = db.execute("""
            SELECT COUNT(*)
            FROM orders
        """).fetchone()[0]

        # Total return requests
        total_returns = db.execute("""
            SELECT COUNT(*)
            FROM return_requests
        """).fetchone()[0]

        # Pending return requests
        pending_returns = db.execute("""
            SELECT COUNT(*)
            FROM return_requests
            WHERE status = 'pending'
        """).fetchone()[0]

        # Recent return requests
        recent_returns = db.execute("""
            SELECT
                return_requests.*,
                users.name AS customer_name,
                orders.order_number
            FROM return_requests
            JOIN users ON return_requests.user_id = users.id
            JOIN orders ON return_requests.order_id = orders.id
            ORDER BY return_requests.requested_at DESC
            LIMIT 5
        """).fetchall()

        return render_template(
            "admin/dashboard.html",
            total_customers=total_customers,
            total_orders=total_orders,
            total_returns=total_returns,
            pending_returns=pending_returns,
            recent_returns=recent_returns
        )


    @app.route("/admin/return-request", methods=["GET", "POST"])
    @role_required("admin")
    def admin_return_request():

        db = get_db()

        if request.method == "POST":

            return_request_id = request.form.get("return_request_id")
            action = request.form.get("action")
            admin_note = request.form.get("admin_note", "").strip()

            if action not in ("approve", "reject"):
                flash("Invalid return request action.", "danger")
                return redirect(url_for("admin_return_request"))

            new_status = "approved" if action == "approve" else "rejected"

            result = db.execute("""
                UPDATE return_requests
                SET status = ?,
                    admin_note = ?,
                    reviewed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND status = 'pending'
            """, (
                new_status,
                admin_note,
                return_request_id
            ))

            db.commit()

            if result.rowcount == 0:
                flash(
                    "Return request not found or has already been reviewed.",
                    "warning"
                )
            else:
                flash(
                    f"Return request has been {new_status}.",
                    "success"
                )

            return redirect(url_for("admin_return_request"))

        return_requests = db.execute("""
            SELECT
                rr.id,
                rr.reason,
                rr.description,
                rr.status,
                rr.admin_note,
                rr.requested_at,
                rr.reviewed_at,
                u.name AS customer_name,
                u.email AS customer_email,
                o.order_number,
                o.order_date,
                o.total_amount
            FROM return_requests rr
            JOIN users u ON rr.user_id = u.id
            JOIN orders o ON rr.order_id = o.id
            ORDER BY rr.requested_at DESC, rr.id DESC
        """).fetchall()

        attachments = db.execute("""
            SELECT
                id,
                return_request_id,
                original_filename,
                stored_filename
            FROM return_attachments
            ORDER BY id
        """).fetchall()

        return render_template(
            "admin/return_request.html",
            return_requests=return_requests,
            attachments=attachments
        )

    @app.route("/admin/return-attachment/<int:attachment_id>")
    @role_required("admin")
    def admin_return_attachment(attachment_id):
        db = get_db()

        attachment = db.execute("""
            SELECT stored_filename
            FROM return_attachments
            WHERE id = ?
        """, (attachment_id,)).fetchone()

        if not attachment:
            abort(404)

        upload_folder = os.path.join(
            app.instance_path,
            "return_uploads"
        )

        return send_from_directory(
            upload_folder,
            attachment["stored_filename"],
            as_attachment=False
        )

    @app.route("/admin/refund", methods=["GET", "POST"])
    @role_required("admin")
    def admin_refund():

        db = get_db()

        if request.method == "POST":

            action = request.form.get("action")

            # Create a refund for an approved return request
            if action == "create":

                return_request_id = request.form.get("return_request_id")
                amount = request.form.get("amount", "").strip()
                reference_number = request.form.get(
                    "reference_number", ""
                ).strip()

                try:
                    amount = float(amount)
                except (ValueError, TypeError):
                    amount = 0

                approved_request = db.execute("""
                    SELECT id
                    FROM return_requests
                    WHERE id = ?
                    AND status = 'approved'
                """, (return_request_id,)).fetchone()

                existing_refund = db.execute("""
                    SELECT id
                    FROM refunds
                    WHERE return_request_id = ?
                """, (return_request_id,)).fetchone()

                if not approved_request:
                    flash(
                        "Only approved return requests can receive a refund.",
                        "danger"
                    )

                elif existing_refund:
                    flash(
                        "A refund already exists for this return request.",
                        "warning"
                    )

                elif amount <= 0:
                    flash(
                        "Please enter a valid refund amount.",
                        "danger"
                    )

                else:
                    try:
                        db.execute("""
                            INSERT INTO refunds
                            (
                                return_request_id,
                                amount,
                                status,
                                reference_number
                            )
                            VALUES (?, ?, 'pending', ?)
                        """, (
                            return_request_id,
                            amount,
                            reference_number or None
                        ))

                        db.commit()

                        flash(
                            "Refund record created successfully.",
                            "success"
                        )

                    except Exception:
                        db.rollback()
                        flash(
                            "Unable to create the refund. Please check the details.",
                            "danger"
                        )

            # Update an existing refund status
            elif action == "update_status":

                refund_id = request.form.get("refund_id")
                new_status = request.form.get("status")

                allowed_statuses = {
                    "pending",
                    "processing",
                    "completed"
                }

                if new_status not in allowed_statuses:
                    flash("Invalid refund status.", "danger")

                else:
                    result = db.execute("""
                        UPDATE refunds
                        SET status = ?,
                            processed_at = CASE
                                WHEN ? = 'completed'
                                THEN CURRENT_TIMESTAMP
                                ELSE NULL
                            END
                        WHERE id = ?
                    """, (
                        new_status,
                        new_status,
                        refund_id
                    ))

                    db.commit()

                    if result.rowcount == 0:
                        flash("Refund record not found.", "danger")
                    else:
                        flash(
                            "Refund status updated successfully.",
                            "success"
                        )

            else:
                flash("Invalid refund action.", "danger")

            return redirect(url_for("admin_refund"))

        # All existing refund records
        refunds = db.execute("""
            SELECT
                r.id,
                r.amount,
                r.status,
                r.reference_number,
                r.processed_at,
                rr.id AS return_request_id,
                rr.reason,
                u.name AS customer_name,
                u.email AS customer_email,
                o.order_number
            FROM refunds r
            JOIN return_requests rr
                ON r.return_request_id = rr.id
            JOIN users u
                ON rr.user_id = u.id
            JOIN orders o
                ON rr.order_id = o.id
            ORDER BY r.id DESC
        """).fetchall()

        # Approved return requests that do not have a refund yet
        eligible_returns = db.execute("""
            SELECT
                rr.id,
                rr.reason,
                u.name AS customer_name,
                o.order_number
            FROM return_requests rr
            JOIN users u ON rr.user_id = u.id
            JOIN orders o ON rr.order_id = o.id
            LEFT JOIN refunds r
                ON rr.id = r.return_request_id
            WHERE rr.status = 'approved'
            AND r.id IS NULL
            ORDER BY rr.reviewed_at DESC, rr.id DESC
        """).fetchall()

        return render_template(
            "admin/refund.html",
            refunds=refunds,
            eligible_returns=eligible_returns
        )

    @app.route("/admin/customer")
    @role_required("admin")
    def admin_customer():
        db = get_db()

        customers = db.execute("""
            SELECT
                u.id,
                u.name,
                u.email,
                u.created_at,
                COUNT(DISTINCT o.id) AS total_orders,
                COUNT(DISTINCT rr.id) AS total_returns
            FROM users u
            LEFT JOIN orders o ON u.id = o.user_id
            LEFT JOIN return_requests rr ON u.id = rr.user_id
            WHERE u.role = 'customer'
            GROUP BY u.id
            ORDER BY u.id DESC
        """).fetchall()

        return render_template(
            "admin/customer.html",
            customers=customers
        )

    
    @app.route("/admin/order", methods=["GET", "POST"])
    @role_required("admin")
    def admin_order():
        db = get_db()

        if request.method == "POST":
            action = request.form.get("action")

            # Create a new order
            if action == "create":
                customer_id = request.form.get("customer_id")
                product_ids = request.form.getlist("product_id[]")
                quantities = request.form.getlist("quantity[]")

                customer = db.execute("""
                    SELECT id
                    FROM users
                    WHERE id = ? AND role = 'customer'
                """, (customer_id,)).fetchone()

                if not customer:
                    flash("Please select a valid customer.", "danger")
                    return redirect(url_for("admin_order"))

                if not product_ids or len(product_ids) != len(quantities):
                    flash("Please add at least one valid product.", "danger")
                    return redirect(url_for("admin_order"))

                order_items = []
                total_amount = 0

                for product_id, quantity in zip(product_ids, quantities):
                    try:
                        quantity = int(quantity)
                    except (ValueError, TypeError):
                        quantity = 0

                    product = db.execute("""
                        SELECT id, product_name, price
                        FROM products
                        WHERE id = ? AND is_active = 1
                    """, (product_id,)).fetchone()

                    if not product or quantity <= 0:
                        flash("Please check the selected products and quantities.", "danger")
                        return redirect(url_for("admin_order"))

                    unit_price = float(product["price"])
                    subtotal = unit_price * quantity
                    total_amount += subtotal

                    order_items.append({
                        "product_id": product["id"],
                        "quantity": quantity,
                        "unit_price": unit_price
                    })

                order_number = "SS-" + uuid.uuid4().hex[:8].upper()

                try:
                    cursor = db.execute("""
                        INSERT INTO orders
                        (user_id, order_number, order_date, total_amount, status)
                        VALUES (?, ?, CURRENT_TIMESTAMP, ?, 'completed')
                    """, (customer_id, order_number, total_amount))

                    order_id = cursor.lastrowid

                    for item in order_items:
                        db.execute("""
                            INSERT INTO order_items
                            (order_id, product_id, quantity, unit_price)
                            VALUES (?, ?, ?, ?)
                        """, (
                            order_id,
                            item["product_id"],
                            item["quantity"],
                            item["unit_price"]
                        ))

                    db.commit()
                    flash("Order created successfully.", "success")

                except Exception:
                    db.rollback()
                    flash("Unable to create the order. Please try again.", "danger")

            # Update order status
            elif action == "update_status":
                order_id = request.form.get("order_id")
                new_status = request.form.get("status")

                allowed_statuses = {
                    "pending",
                    "processing",
                    "completed",
                    "cancelled"
                }

                if new_status not in allowed_statuses:
                    flash("Invalid order status.", "danger")
                else:
                    result = db.execute("""
                        UPDATE orders
                        SET status = ?
                        WHERE id = ?
                    """, (new_status, order_id))

                    db.commit()

                    if result.rowcount == 0:
                        flash("Order not found.", "danger")
                    else:
                        flash("Order status updated successfully.", "success")

            else:
                flash("Invalid order action.", "danger")

            return redirect(url_for("admin_order"))

        # Retrieve all orders
        orders = db.execute("""
            SELECT
                o.id,
                o.order_number,
                o.order_date,
                o.total_amount,
                o.status,
                u.name AS customer_name,
                u.email AS customer_email
            FROM orders o
            JOIN users u ON o.user_id = u.id
            WHERE u.role = 'customer'
            ORDER BY o.order_date DESC, o.id DESC
        """).fetchall()

        orders_with_items = []

        for order in orders:
            items = db.execute("""
                SELECT
                    oi.quantity,
                    oi.unit_price,
                    p.product_name
                FROM order_items oi
                LEFT JOIN products p ON oi.product_id = p.id
                WHERE oi.order_id = ?
                ORDER BY oi.id
            """, (order["id"],)).fetchall()

            orders_with_items.append({
                "order": order,
                "items": items
            })

        customers = db.execute("""
            SELECT id, name, email
            FROM users
            WHERE role = 'customer'
            ORDER BY name
        """).fetchall()

        products = db.execute("""
            SELECT id, product_name, price
            FROM products
            WHERE is_active = 1
            ORDER BY product_name
        """).fetchall()

        return render_template(
            "admin/order.html",
            orders=orders_with_items,
            customers=customers,
            products=products
        )
    
    @app.route("/admin/product", methods=["GET", "POST"])
    @role_required("admin")
    def admin_product():

        db = get_db()

        # Product image upload settings
        upload_folder = os.path.join(app.static_folder, "images")
        allowed_extensions = {".png", ".jpg", ".jpeg", ".webp"}
        max_file_size = 5 * 1024 * 1024  # 5 MB

        def save_product_image(uploaded_file):

            if not uploaded_file or not uploaded_file.filename:
                return None

            filename = secure_filename(uploaded_file.filename)
            extension = os.path.splitext(filename)[1].lower()

            if extension not in allowed_extensions:
                raise ValueError("Only PNG, JPG and WEBP images are allowed.")

            if uploaded_file.mimetype not in {
                "image/png",
                "image/jpeg",
                "image/webp"
            }:
                raise ValueError("Invalid image file type.")

            uploaded_file.stream.seek(0, os.SEEK_END)
            file_size = uploaded_file.stream.tell()
            uploaded_file.stream.seek(0)

            if file_size > max_file_size:
                raise ValueError("Image size must not exceed 5 MB.")

            os.makedirs(upload_folder, exist_ok=True)

            unique_filename = f"{uuid.uuid4().hex}{extension}"

            uploaded_file.save(
                os.path.join(upload_folder, unique_filename)
            )

            # Store relative path in database
            return f"images/{unique_filename}"

        if request.method == "POST":

            action = request.form.get("action")

            uploaded_file = request.files.get("product_image")

            # Add a new product
            if action == "create":

                product_name = request.form.get("product_name", "").strip()
                category = request.form.get("category", "").strip()
                description = request.form.get("description", "").strip()
                price = request.form.get("price", "").strip()

                try:
                    price = float(price)
                except (ValueError, TypeError):
                    price = 0

                if not product_name or not category:
                    flash("Product name and category are required.", "danger")

                elif not math.isfinite(price) or price <= 0:
                    flash("Please enter a valid product price.", "danger")

                else:
                    try:
                        image_url = save_product_image(uploaded_file) or ""

                        db.execute("""
                            INSERT INTO products
                            (product_name, category, description, price,
                            image_url, is_active)
                            VALUES (?, ?, ?, ?, ?, 1)
                        """, (
                            product_name,
                            category,
                            description,
                            price,
                            image_url
                        ))

                        db.commit()
                        flash("Product added successfully.", "success")

                    except ValueError as error:
                        flash(str(error), "danger")

            # Update an existing product
            elif action == "update":

                product_id = request.form.get("product_id")
                product_name = request.form.get("product_name", "").strip()
                category = request.form.get("category", "").strip()
                description = request.form.get("description", "").strip()
                price = request.form.get("price", "").strip()

                try:
                    price = float(price)
                except (ValueError, TypeError):
                    price = 0

                existing_product = db.execute("""
                    SELECT *
                    FROM products
                    WHERE id = ?
                """, (product_id,)).fetchone()

                if not existing_product:
                    flash("Product not found.", "danger")

                elif not product_name or not category:
                    flash("Product name and category are required.", "danger")

                elif not math.isfinite(price) or price <= 0:
                    flash("Please enter a valid product price.", "danger")

                else:
                    try:
                        # Keep the existing image if no new image is uploaded
                        image_url = existing_product["image_url"] or ""

                        if uploaded_file and uploaded_file.filename:
                            image_url = save_product_image(uploaded_file)

                        db.execute("""
                            UPDATE products
                            SET product_name = ?,
                                category = ?,
                                description = ?,
                                price = ?,
                                image_url = ?
                            WHERE id = ?
                        """, (
                            product_name,
                            category,
                            description,
                            price,
                            image_url,
                            product_id
                        ))

                        db.commit()
                        flash("Product updated successfully.", "success")

                    except ValueError as error:
                        flash(str(error), "danger")

            # Activate or deactivate a product
            elif action == "toggle":

                product_id = request.form.get("product_id")

                result = db.execute("""
                    UPDATE products
                    SET is_active = CASE
                        WHEN is_active = 1 THEN 0
                        ELSE 1
                    END
                    WHERE id = ?
                """, (product_id,))

                db.commit()

                if result.rowcount == 0:
                    flash("Product not found.", "danger")
                else:
                    flash("Product availability updated successfully.", "success")

            else:
                flash("Invalid product action.", "danger")

            return redirect(url_for("admin_product"))

        # Retrieve all products, including inactive products
        products = db.execute("""
            SELECT *
            FROM products
            ORDER BY id DESC
        """).fetchall()

        return render_template(
            "admin/product.html",
            products=products
        )

    return app


app = create_app()
