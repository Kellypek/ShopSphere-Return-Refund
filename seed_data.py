
from app import app
from database import get_db


# ========================================
# SHOPSPHERE PRODUCT DATA
# ========================================

PRODUCTS = [
    {
        "product_name": "Day Use",
        "category": "Day Use",
        "description": (
            "245mm sanitary pads designed for everyday daytime activities. "
            "Features 0.08cm ultra-thin design and Pro quick absorption. "
            "Package: 10 pads per pack x 4 packs."
        ),
        "price": 35.00
    },
    {
        "product_name": "Heavy Day",
        "category": "Heavy Day",
        "description": (
            "280mm sanitary pads designed for heavier menstrual flow. "
            "Features wider rear coverage and 3D anti-leak guards. "
            "Package: 10 pads per pack x 4 packs."
        ),
        "price": 42.00
    },
    {
        "product_name": "Overnight",
        "category": "Overnight",
        "description": (
            "Available in 350mm and 420mm lengths for overnight protection. "
            "Features 360-degree coverage and an extra-wide rear wing. "
            "Package: 10 pads per pack x 4 packs."
        ),
        "price": 55.00
    },
    {
        "product_name": "Panty Liners",
        "category": "Panty Liners",
        "description": (
            "155mm panty liners suitable for everyday freshness "
            "and use before or after periods. "
            "Features an ultra-thin design and cotton surface. "
            "Package: 20 liners per pack x 4 packs."
        ),
        "price": 26.00
    },
    {
        "product_name": "Day Use Bundle",
        "category": "Value Bundle",
        "description": (
            "A convenient combination of Day Use pads and Panty Liners. "
            "Individual price: RM61.00. "
            "Bundle price: RM55.00. Save RM6.00."
        ),
        "price": 55.00
    },
    {
        "product_name": "Overnight Bundle",
        "category": "Value Bundle",
        "description": (
            "A practical combination of Overnight pads and Heavy Day pads. "
            "Individual price: RM97.00. "
            "Bundle price: RM85.00. Save RM12.00."
        ),
        "price": 85.00
    }
]


# ========================================
# SAMPLE ORDER DATA
# ========================================

SAMPLE_ORDERS = {
    "SS-DEMO-001": {
        "order_date": "2026-12-01 10:30:00",
        "items": [
            ("Day Use", 2),
            ("Panty Liners", 1)
        ]
    },
    "SS-DEMO-002": {
        "order_date": "2026-12-05 14:20:00",
        "items": [
            ("Overnight", 1),
            ("Heavy Day", 1)
        ]
    }
}


# ========================================
# SEED PRODUCTS
# ========================================
def seed_products(db):

    print("\nUpdating ShopSphere products...")

    # Deactivate old products without deleting them.
    # This preserves historical product references.
    db.execute("""
        UPDATE products
        SET is_active = 0
    """)

    for product in PRODUCTS:

        existing = db.execute(
            """
            SELECT id
            FROM products
            WHERE product_name = ?
            """,
            (product["product_name"],)
        ).fetchone()

        if existing:

            db.execute(
                """
                UPDATE products
                SET
                    category = ?,
                    description = ?,
                    price = ?,
                    is_active = 1
                WHERE id = ?
                """,
                (
                    product["category"],
                    product["description"],
                    product["price"],
                    existing["id"]
                )
            )

            print(f"Updated product: {product['product_name']}")

        else:

            db.execute(
                """
                INSERT INTO products (
                    product_name,
                    category,
                    description,
                    price,
                    is_active
                )
                VALUES (?, ?, ?, ?, 1)
                """,
                (
                    product["product_name"],
                    product["category"],
                    product["description"],
                    product["price"]
                )
            )

            print(f"Added product: {product['product_name']}")

    db.commit()

    print("Product catalogue updated successfully!")


# ========================================
# GET PRODUCT INFORMATION
# ========================================

def get_product(db, product_name):

    product = db.execute(
        """
        SELECT id, product_name, price
        FROM products
        WHERE product_name = ?
        AND is_active = 1
        """,
        (product_name,)
    ).fetchone()

    if product is None:
        raise ValueError(f"Product not found: {product_name}")

    return product


# ========================================
# CREATE OR UPDATE SAMPLE ORDERS
# ========================================
def seed_sample_orders(db):

    print("\nCreating or updating sample orders...")

    customer = db.execute(
        """
        SELECT id, name, email
        FROM users
        WHERE role = 'customer'
        ORDER BY id
        LIMIT 1
        """
    ).fetchone()

    if customer is None:
        print("No customer account found.")
        print("Please register a customer account first.")
        return

    print(
        f"Using customer: {customer['name']} "
        f"({customer['email']})"
    )

    for order_number, order_data in SAMPLE_ORDERS.items():

        existing_order = db.execute(
            """
            SELECT id
            FROM orders
            WHERE order_number = ?
            """,
            (order_number,)
        ).fetchone()

        if existing_order:

            order_id = existing_order["id"]

            print(f"Updating existing order: {order_number}")

            # Remove old order items before inserting updated items.
            db.execute(
                """
                DELETE FROM order_items
                WHERE order_id = ?
                """,
                (order_id,)
            )

            # Keep the original order record and its customer.
            db.execute(
                """
                UPDATE orders
                SET user_id = ?,
                    order_date = ?,
                    status = 'completed'
                WHERE id = ?
                """,
                (
                    customer["id"],
                    order_data["order_date"],
                    order_id
                )
            )

        else:

            print(f"Creating new order: {order_number}")

            cursor = db.execute(
                """
                INSERT INTO orders (
                    user_id,
                    order_number,
                    order_date,
                    total_amount,
                    status
                )
                VALUES (?, ?, ?, 0, 'completed')
                """,
                (
                    customer["id"],
                    order_number,
                    order_data["order_date"]
                )
            )

            order_id = cursor.lastrowid

        total_amount = 0

        # Insert updated order items.
        for product_name, quantity in order_data["items"]:

            product = get_product(db, product_name)

            unit_price = product["price"]
            subtotal = unit_price * quantity

            total_amount += subtotal

            db.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    quantity,
                    unit_price
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    order_id,
                    product["id"],
                    quantity,
                    unit_price
                )
            )

        # Update the order total.
        db.execute(
            """
            UPDATE orders
            SET total_amount = ?
            WHERE id = ?
            """,
            (round(total_amount, 2), order_id)
        )

        print(
            f"{order_number} updated successfully. "
            f"Total: RM {total_amount:.2f}"
        )

    db.commit()

    print("Sample orders updated successfully!")


# ========================================
# MAIN
# ========================================

def main():

    with app.app_context():

        db = get_db()

        try:

            seed_products(db)
            seed_sample_orders(db)

            print("\n================================")
            print("ShopSphere data setup completed!")
            print("================================")

        except Exception as error:

            db.rollback()

            print(f"\nError updating ShopSphere data: {error}")

            raise


if __name__ == "__main__":
    main()
