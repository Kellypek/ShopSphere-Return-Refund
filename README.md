# ShopSphere – Return & Refund Management System

A Flask-based web application for managing customer return requests and refund operations, with an automated CI/CD pipeline implemented using GitHub Actions.

## Features

**Customer**
- Customer registration and login (including Google Sign-In).
- View products and personal order records.
- Submit return requests with supporting attachments.
- Track return and refund status.
- Manage customer profile.

**Administrator**
- Manage products and order records.
- View customer information.
- Approve or reject return requests.
- Create and manage refunds.

## Technology Stack

- **Backend:** Python 3.12, Flask
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite
- **Authentication:** Flask-Login, Google Identity Services
- **Testing:** Pytest
- **CI/CD:** GitHub Actions

## Project Structure

```text
ShopSphere-Return-Refund/
│
├── .github/
│   └── workflows/
│       └── ci-cd.yml
│
├── instance/
│   ├── shopsphere.db
│   └── return_uploads/
│
├── models/
│   └── user.py
│
├── routes/
│   ├── auth.py
│   ├── customer.py
│   ├── admin.py
│   └── decorators.py
│
├── services/
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── admin/
│   ├── auth/
│   ├── customer/
│   └── base.html
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_customer.py
│   └── test_admin.py
│
├── .gitignore
├── app.py
├── config.py
├── database.py
├── requirements.txt
└── README.md
```

**Folder Description**

| Folder / File | Description |
|---|---|
| `.github/workflows/` | GitHub Actions CI/CD configuration |
| `instance/` | SQLite database and uploaded attachments (local runtime data) |
| `models/` | Database models |
| `routes/` | Authentication, customer and admin routes |
| `services/` | Application service logic |
| `static/` | CSS and JavaScript files |
| `templates/` | HTML templates |
| `tests/` | Automated test cases |
| `app.py` | Main Flask application |
| `config.py` | Application configuration |
| `database.py` | Database connection and initialization |
| `requirements.txt` | Python dependencies |

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/Kellypek/ShopSphere-Return-Refund.git
cd ShopSphere-Return-Refund
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
source .venv/Scripts/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file in the project root:

```env
SECRET_KEY=your-secret-key
GOOGLE_CLIENT_ID=your-google-client-id
```

**5. Initialize the database**

```bash
flask --app app init-db
```

**6. Run the application**

```bash
flask --app app run --debug
```

Open http://127.0.0.1:5000 in your browser.

## Automated Testing

Run the automated test suite:

```bash
python -m pytest -v
```

**Test Results:** 32 tests passed.

## CI/CD Pipeline

The GitHub Actions workflow is located at `.github/workflows/ci-cd.yml`.

- **Trigger:** Push to `main` or pull requests targeting `main`.
- **CI:** Install dependencies and execute automated tests.
- **CD:** Package the application into a ZIP file and publish it as a downloadable GitHub Actions artifact after successful testing.

## Repository

[ShopSphere – GitHub Repository](https://github.com/Kellypek/ShopSphere-Return-Refund)

---
