# TVK Library Management System

A web-based **Library Management System** built using **Python Flask** and **MySQL**.

## Features

- Add and manage books
- Add and manage library members
- Issue books
- Return books
- Calculate book charges
- Track amount paid and outstanding debt
- Search books by title and author
- View transactions
- Reports
- MySQL database integration

## Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS
- Jinja2
- MySQLdb / mysqlclient
- WTForms

## Project Structure

```text
Library-management-system-project/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── books.html
│   ├── add_book.html
│   ├── members.html
│   ├── add_member.html
│   ├── transactions.html
│   ├── issue_book.html
│   ├── return_book.html
│   ├── search_book.html
│   └── ...
└── static/
    ├── css/
    └── images/
```

## Database

Create the MySQL database:

```sql
CREATE DATABASE librarydb;
USE librarydb;
```

Main tables:

- `books`
- `members`
- `transactions`
- `users` (if used)

### Members

Typical fields:

```text
id
name
email
registered_on
outstanding_debt
amount_spent
```

New members should start with:

```text
outstanding_debt = 0.00
amount_spent = 0.00
```

### Books

Typical fields:

```text
id
title
author
category
quantity
available_quantity
per_day_fee
```

### Transactions

Typical fields:

```text
id
book_id
member_id
per_day_fee
borrowed_on
returned_on
total_charge
amount_paid
```

## MySQL Configuration

Update the MySQL settings in `app.py`:

```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_password'
app.config['MYSQL_DB'] = 'librarydb'
```

Do not upload your real database password to GitHub.

## Installation

### 1. Clone the project

```bash
git clone <your-github-repository-url>
cd Library-management-system-project
```

### 2. Create virtual environment

```bash
python -m venv venv
```

Activate on Windows:

```bash
venv\Scripts\activate
```

### 3. Install packages

```bash
pip install -r requirements.txt
```

### 4. Create the database

Open MySQL Workbench and create/import the required tables.

### 5. Run the application

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000/
```

## How It Works

### Issue Book

1. Select a member.
2. Select an available book.
3. Create a transaction.
4. Store the borrowed date.
5. Decrease available quantity.

### Return Book

1. Select the transaction.
2. Calculate borrowed days.
3. Calculate total charge.
4. Enter amount paid.
5. Update outstanding debt.
6. Update amount spent.
7. Increase available quantity.
8. Mark the transaction as returned.

### Charge Calculation

```text
Total Charge = Borrowed Days × Per Day Fee
```

```text
Transaction Debt = Total Charge - Amount Paid
```

## Book Search

Books can be searched using:

- Title
- Author

Example:

```text
Title: Harry Potter
Author: J.K. Rowling
```

## Screenshots

You can add screenshots of the application:

```markdown
![Home Page](screenshots/home.png)
![Books](screenshots/books.png)
![Members](screenshots/members.png)
![Transactions](screenshots/transactions.png)
```

## Future Improvements

- Login and authentication
- Admin and user roles
- Pagination
- Email notifications
- Dashboard
- PDF/CSV reports
- REST API
- Online deployment

## Author

**Mehala**

Library Management System project built using Flask and MySQL.


## Render + TiDB Cloud deployment
See `RENDER_TIDB_DEPLOYMENT.txt` for the exact Render settings and environment variables.
