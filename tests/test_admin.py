
def test_admin_can_access_dashboard(client, admin):
    response = client.get("/admin/dashboard")

    assert response.status_code == 200


def test_admin_can_access_return_request_page(client, admin):
    response = client.get("/admin/return-request")

    assert response.status_code == 200


def test_admin_can_access_refund_page(client, admin):
    response = client.get("/admin/refund")

    assert response.status_code == 200


def test_admin_can_access_customer_page(client, admin):
    response = client.get("/admin/customer")

    assert response.status_code == 200


def test_admin_can_access_order_page(client, admin):
    response = client.get("/admin/order")

    assert response.status_code == 200


def test_customer_cannot_access_admin_dashboard(client, customer):
    response = client.get("/admin/dashboard")

    assert response.status_code in (302, 403)


def test_unauthenticated_user_cannot_access_admin_dashboard(client):
    response = client.get("/admin/dashboard")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_can_approve_return_request(
    client, customer, admin, completed_order, database
):
    cursor = database.execute("""
        INSERT INTO return_requests (
            order_id, user_id, reason, description
        )
        VALUES (?, ?, ?, ?)
    """, (
        completed_order,
        customer.id,
        "Damaged item",
        "Product arrived damaged."
    ))

    return_request_id = cursor.lastrowid
    database.commit()

    response = client.post(
        "/admin/return-request",
        data={
            "return_request_id": str(return_request_id),
            "action": "approve",
            "admin_note": "Return approved."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Return request has been approved." in response.data

    result = database.execute("""
        SELECT status, admin_note
        FROM return_requests
        WHERE id = ?
    """, (return_request_id,)).fetchone()

    assert result["status"] == "approved"
    assert result["admin_note"] == "Return approved."


def test_admin_can_reject_return_request(
    client, customer, admin, completed_order, database
):
    cursor = database.execute("""
        INSERT INTO return_requests (
            order_id, user_id, reason, description
        )
        VALUES (?, ?, ?, ?)
    """, (
        completed_order,
        customer.id,
        "Wrong item",
        "Incorrect product received."
    ))

    return_request_id = cursor.lastrowid
    database.commit()

    response = client.post(
        "/admin/return-request",
        data={
            "return_request_id": str(return_request_id),
            "action": "reject",
            "admin_note": "Request does not meet the return policy."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Return request has been rejected." in response.data

    result = database.execute("""
        SELECT status
        FROM return_requests
        WHERE id = ?
    """, (return_request_id,)).fetchone()

    assert result["status"] == "rejected"


def test_admin_cannot_review_same_request_twice(
    client, customer, admin, completed_order, database
):
    cursor = database.execute("""
        INSERT INTO return_requests (
            order_id, user_id, reason, description, status
        )
        VALUES (?, ?, ?, ?, 'approved')
    """, (
        completed_order,
        customer.id,
        "Damaged item",
        "Already reviewed."
    ))

    return_request_id = cursor.lastrowid
    database.commit()

    response = client.post(
        "/admin/return-request",
        data={
            "return_request_id": str(return_request_id),
            "action": "reject",
            "admin_note": "Second review attempt."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Return request not found or has already been reviewed." in response.data

    result = database.execute("""
        SELECT status
        FROM return_requests
        WHERE id = ?
    """, (return_request_id,)).fetchone()

    assert result["status"] == "approved"


def create_return_request(database, customer, completed_order, status="approved"):
    """Create a return request for refund testing."""

    cursor = database.execute("""
        INSERT INTO return_requests (
            order_id, user_id, reason, description, status
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        completed_order,
        customer.id,
        "Damaged item",
        "Product arrived damaged.",
        status
    ))

    database.commit()
    return cursor.lastrowid


def test_admin_can_create_refund(
    client, customer, admin, completed_order, database
):
    return_request_id = create_return_request(
        database, customer, completed_order
    )

    response = client.post(
        "/admin/refund",
        data={
            "action": "create",
            "return_request_id": str(return_request_id),
            "amount": "35.00",
            "reference_number": "REF-TEST-001"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Refund record created successfully." in response.data

    refund = database.execute("""
        SELECT * FROM refunds
        WHERE return_request_id = ?
    """, (return_request_id,)).fetchone()

    assert refund is not None
    assert refund["amount"] == 35.00
    assert refund["status"] == "pending"


def test_admin_cannot_create_refund_for_pending_return(
    client, customer, admin, completed_order, database
):
    return_request_id = create_return_request(
        database, customer, completed_order, status="pending"
    )

    response = client.post(
        "/admin/refund",
        data={
            "action": "create",
            "return_request_id": str(return_request_id),
            "amount": "35.00",
            "reference_number": "REF-TEST-002"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Only approved return requests can receive a refund." in response.data

    refund = database.execute("""
        SELECT * FROM refunds
        WHERE return_request_id = ?
    """, (return_request_id,)).fetchone()

    assert refund is None


def test_admin_cannot_create_duplicate_refund(
    client, customer, admin, completed_order, database
):
    return_request_id = create_return_request(
        database, customer, completed_order
    )

    # Create the first refund.
    database.execute("""
        INSERT INTO refunds (
            return_request_id, amount, status, reference_number
        )
        VALUES (?, ?, 'pending', ?)
    """, (return_request_id, 35.00, "REF-TEST-003"))

    database.commit()

    # Attempt to create another refund for the same request.
    response = client.post(
        "/admin/refund",
        data={
            "action": "create",
            "return_request_id": str(return_request_id),
            "amount": "35.00",
            "reference_number": "REF-TEST-004"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"A refund already exists for this return request." in response.data

    result = database.execute("""
        SELECT COUNT(*) AS total
        FROM refunds
        WHERE return_request_id = ?
    """, (return_request_id,)).fetchone()

    assert result["total"] == 1


def test_admin_can_update_refund_status_to_completed(
    client, customer, admin, completed_order, database
):
    return_request_id = create_return_request(
        database, customer, completed_order
    )

    cursor = database.execute("""
        INSERT INTO refunds (
            return_request_id, amount, status, reference_number
        )
        VALUES (?, ?, 'pending', ?)
    """, (return_request_id, 35.00, "REF-TEST-005"))

    refund_id = cursor.lastrowid
    database.commit()

    response = client.post(
        "/admin/refund",
        data={
            "action": "update_status",
            "refund_id": str(refund_id),
            "status": "completed"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Refund status updated successfully." in response.data

    refund = database.execute("""
        SELECT status, processed_at
        FROM refunds
        WHERE id = ?
    """, (refund_id,)).fetchone()

    assert refund["status"] == "completed"
    assert refund["processed_at"] is not None


def test_admin_cannot_create_refund_with_invalid_amount(
    client, customer, admin, completed_order, database
):
    return_request_id = create_return_request(
        database, customer, completed_order
    )

    response = client.post(
        "/admin/refund",
        data={
            "action": "create",
            "return_request_id": str(return_request_id),
            "amount": "0",
            "reference_number": "REF-TEST-006"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please enter a valid refund amount." in response.data

    refund = database.execute("""
        SELECT * FROM refunds
        WHERE return_request_id = ?
    """, (return_request_id,)).fetchone()

    assert refund is None


def create_test_product(database, product_name="Test Product", is_active=1):
    """Create a product for admin product management tests."""

    cursor = database.execute("""
        INSERT INTO products (
            product_name,
            category,
            description,
            price,
            image_url,
            is_active
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        product_name,
        "Day Use",
        "Test product description.",
        35.00,
        "",
        is_active
    ))

    database.commit()
    return cursor.lastrowid


def test_admin_can_access_product_page(client, admin):
    response = client.get("/admin/product")

    assert response.status_code == 200


def test_customer_cannot_access_admin_product_page(client, customer):
    response = client.get("/admin/product")

    assert response.status_code in (302, 403)


def test_unauthenticated_user_cannot_access_admin_product_page(client):
    response = client.get("/admin/product")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_can_add_product(client, admin, database):
    response = client.post(
        "/admin/product",
        data={
            "action": "create",
            "product_name": "New Test Product",
            "category": "Day Use",
            "description": "A newly added test product.",
            "price": "45.00",
            "image_url": ""
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    product = database.execute("""
        SELECT * FROM products
        WHERE product_name = ?
    """, ("New Test Product",)).fetchone()

    assert product is not None
    assert product["price"] == 45.00
    assert product["is_active"] == 1


def test_admin_cannot_add_product_with_invalid_price(
    client, admin, database
):
    response = client.post(
        "/admin/product",
        data={
            "action": "create",
            "product_name": "Invalid Product",
            "category": "Day Use",
            "description": "Invalid price test.",
            "price": "0",
            "image_url": ""
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    product = database.execute("""
        SELECT * FROM products
        WHERE product_name = ?
    """, ("Invalid Product",)).fetchone()

    assert product is None


def test_admin_can_edit_product(client, admin, database):
    product_id = create_test_product(database)

    response = client.post(
        "/admin/product",
        data={
            "action": "update",
            "product_id": str(product_id),
            "product_name": "Updated Test Product",
            "category": "Overnight",
            "description": "Updated product description.",
            "price": "55.00",
            "image_url": ""
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    product = database.execute("""
        SELECT * FROM products WHERE id = ?
    """, (product_id,)).fetchone()

    assert product["product_name"] == "Updated Test Product"
    assert product["category"] == "Overnight"
    assert product["price"] == 55.00


def test_admin_can_deactivate_product(client, admin, database):
    product_id = create_test_product(database)

    response = client.post(
        "/admin/product",
        data={
            "action": "toggle",
            "product_id": str(product_id)
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    product = database.execute("""
        SELECT is_active FROM products WHERE id = ?
    """, (product_id,)).fetchone()

    assert product["is_active"] == 0


def test_admin_can_reactivate_product(client, admin, database):
    product_id = create_test_product(
        database,
        product_name="Inactive Test Product",
        is_active=0
    )

    response = client.post(
        "/admin/product",
        data={
            "action": "toggle",
            "product_id": str(product_id)
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    product = database.execute("""
        SELECT is_active FROM products WHERE id = ?
    """, (product_id,)).fetchone()

    assert product["is_active"] == 1


def test_inactive_product_is_not_shown_to_customer(
    client, customer, database
):
    create_test_product(
        database,
        product_name="Inactive Catalogue Product",
        is_active=0
    )

    response = client.get("/customer/product")

    assert response.status_code == 200
    assert b"Inactive Catalogue Product" not in response.data
