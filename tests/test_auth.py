
def test_register_customer_successfully(client):
    response = client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Registration successful" in response.data


def test_register_with_existing_email(client):
    client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    response = client.post(
        "/register",
        data={
            "name": "Another Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    assert response.status_code == 200
    assert b"Email is already registered." in response.data


def test_register_with_short_password(client):
    response = client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "123",
            "confirm_password": "123"
        }
    )

    assert response.status_code == 200
    assert b"Password must contain at least 8 characters." in response.data


def test_register_with_mismatched_passwords(client):
    response = client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "different123"
        }
    )

    assert response.status_code == 200
    assert b"Passwords do not match." in response.data


def test_login_successfully(client):
    client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    response = client.post(
        "/login",
        data={
            "email": "testcustomer@example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 302
    assert "/customer/dashboard" in response.headers["Location"]


def test_login_with_incorrect_password(client):
    response = client.post(
        "/login",
        data={
            "email": "testcustomer@example.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 200
    assert b"Invalid email or password." in response.data


def test_logout_successfully(client):
    client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "testcustomer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    client.post(
        "/login",
        data={
            "email": "testcustomer@example.com",
            "password": "password123"
        }
    )

    response = client.get("/logout", follow_redirects=True)

    assert response.status_code == 200
    assert b"You have been logged out." in response.data
