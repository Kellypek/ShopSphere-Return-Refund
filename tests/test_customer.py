
def test_customer_can_access_dashboard(client, customer):
    response = client.get("/customer/dashboard")

    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_customer_can_access_product_page(client, customer):
    response = client.get("/customer/product")

    assert response.status_code == 200


def test_customer_can_access_order_page(client, customer):
    response = client.get("/customer/order")

    assert response.status_code == 200


def test_customer_can_access_return_request_page(client, customer):
    response = client.get("/customer/return-request")

    assert response.status_code == 200


def test_customer_can_access_refund_page(client, customer):
    response = client.get("/customer/refund")

    assert response.status_code == 200


def test_customer_can_access_profile_page(client, customer):
    response = client.get("/customer/profile")

    assert response.status_code == 200


def test_unauthenticated_user_cannot_access_customer_dashboard(client):
    response = client.get("/customer/dashboard")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_customer_can_submit_return_request(
    client, customer, completed_order, database
):
    response = client.post(
        "/customer/return-request",
        data={
            "order_id": str(completed_order),
            "reason": "Damaged item",
            "description": "The product arrived damaged."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Your return request has been submitted successfully." in response.data

    result = database.execute("""
        SELECT *
        FROM return_requests
        WHERE order_id = ?
    """, (completed_order,)).fetchone()

    assert result is not None
    assert result["user_id"] == customer.id
    assert result["status"] == "pending"


def test_customer_cannot_submit_return_for_invalid_order(
    client, customer
):
    response = client.post(
        "/customer/return-request",
        data={
            "order_id": "99999",
            "reason": "Damaged item",
            "description": "Invalid order test."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please select a valid completed order." in response.data


def test_customer_cannot_submit_return_without_reason(
    client, customer, completed_order
):
    response = client.post(
        "/customer/return-request",
        data={
            "order_id": str(completed_order),
            "reason": "",
            "description": "Missing reason test."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please select a return reason." in response.data
