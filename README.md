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
│   └── decorators.py
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── admin/
│   ├── auth/
│   ├── customer/
│   ├── _google_button.html
│   └── base.html
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_customer.py
│   └── test_admin.py
│
├── .gitignore
├── app.py
├── config.py
├── create_admin.py
├── seed_data.py
├── database.py
├── requirements.txt
└── README.md
```

### Folder Description

| Folder / File | Description |
|---|---|
| `.github/workflows/` | GitHub Actions CI/CD workflow configuration. |
| `instance/` | Stores the SQLite database and uploaded attachments. |
| `models/` | Contains database models and user-related logic. |
| `routes/` | Handles authentication and access control. |
| `static/` | Contains CSS and JavaScript files. |
| `templates/` | Contains HTML templates for admin, customer and authentication pages. |
| `tests/` | Contains automated test cases and test configuration. |
| `app.py` | Main Flask application. |
| `config.py` | Application configuration and environment settings. |
| `create_admin.py` | Script for creating an administrator account. |
| `seed_data.py` | Script for inserting sample data. |
| `database.py` | Handles database connections and initialization. |
| `requirements.txt` | Lists the required Python dependencies. |
| `README.md` | Project documentation and setup instructions. |
| `.gitignore` | Specifies files and folders excluded from Git tracking. |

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
