from flask import Flask, render_template, flash, redirect, url_for, request, session, g, make_response
from flask_mysqldb import MySQL

from dotenv import load_dotenv
import os

load_dotenv()
from werkzeug.security import generate_password_hash, check_password_hash
from decimal import Decimal
from wtforms import (
    Form,
    validators,
    StringField,
    FloatField,
    IntegerField,
    DateField,
    SelectField
)
from datetime import datetime
import MySQLdb
import urllib
import requests




# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

# Load .env from this file's directory (local development only).
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

if os.getenv("RENDER_EXTERNAL_URL") and not os.getenv("FLASK_SECRET_KEY"):
    raise RuntimeError("FLASK_SECRET_KEY must be set in Render environment variables.")
app.secret_key = os.getenv("FLASK_SECRET_KEY", "local-development-only-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = bool(os.getenv("RENDER_EXTERNAL_URL"))


# =========================================================
# MYSQL CONFIGURATION
# =========================================================

# Local settings come from .env; Render settings come from Environment Variables.
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', 'root')
app.config['MYSQL_PORT'] = int(os.getenv('MYSQL_PORT', '3306'))
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'librarydb')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['MYSQL_CONNECT_TIMEOUT'] = 10
# TiDB Cloud Starter requires TLS. mysqlclient 2.2.4+ treats ssl=True as REQUIRED.
app.config['MYSQL_CUSTOM_OPTIONS'] = {'ssl': True}

mysql = MySQL(app)


def get_cursor():
    """Return a cursor after reconnecting a stale MySQL connection if needed."""
    connection = mysql.connection
    # MySQLdb ping(reconnect=True) revives connections closed by MySQL/server timeout.
    connection.ping(True)
    return connection.cursor()


@app.teardown_appcontext
def safely_close_mysql_connection(exception=None):
    """Close the request connection without masking the original response/error."""
    connection = g.pop('mysql_db', None)
    if connection is not None:
        try:
            connection.close()
        except MySQLdb.Error:
            # The server may already have closed a stale connection.
            pass


@app.route('/favicon.ico')
def favicon():
    # Avoid a noisy 404 when no custom favicon is supplied.
    return make_response('', 204)


# =========================================================
# HOME
# =========================================================

@app.route('/')
def index():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    return redirect(url_for('home'))


@app.route('/home')
def home():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    return render_template('home.html')


# =========================================================
# MEMBERS
# =========================================================

@app.route('/members')
def members():

    cur = get_cursor()

    result = cur.execute(
        "SELECT * FROM members"
    )

    members = cur.fetchall()

    cur.close()

    if result > 0:
        return render_template(
            'members.html',
            members=members
        )

    msg = 'No Members Found'

    return render_template(
        'members.html',
        warning=msg
    )


# =========================================================
# VIEW MEMBER
# =========================================================

@app.route('/member/<string:id>')
def viewMember(id):

    cur = get_cursor()

    result = cur.execute(
        "SELECT * FROM members WHERE id=%s",
        [id]
    )

    member = cur.fetchone()

    cur.close()

    if result > 0:
        return render_template(
            'view_member_details.html',
            member=member
        )

    msg = 'This Member Does Not Exist'

    return render_template(
        'view_member_details.html',
        warning=msg
    )


# =========================================================
# ADD MEMBER FORM
# =========================================================

class AddMember(Form):

    name = StringField(
        'Name',
        [
            validators.Length(
                min=1,
                max=50
            )
        ]
    )

    email = StringField(
        'Email',
        [
            validators.Length(
                min=6,
                max=50
            )
        ]
    )


# =========================================================
# ADD MEMBER
# =========================================================

@app.route('/add_member', methods=['GET', 'POST'])
def add_member():

    form = AddMember(request.form)

    if request.method == 'POST' and form.validate():

        name = form.name.data
        email = form.email.data

        cur = get_cursor()

        cur.execute(
            "INSERT INTO members (name, email) VALUES (%s, %s)",
            (name, email)
        )

        mysql.connection.commit()

        cur.close()

        flash(
            "New Member Added",
            "success"
        )

        return redirect(
            url_for('members')
        )

    return render_template(
        'add_member.html',
        form=form
    )


# =========================================================
# EDIT MEMBER
# =========================================================

@app.route('/edit_member/<string:id>', methods=['GET', 'POST'])
def edit_member(id):

    form = AddMember(request.form)

    if request.method == 'POST' and form.validate():

        name = form.name.data
        email = form.email.data

        cur = get_cursor()

        cur.execute(
            """
            UPDATE members
            SET name=%s, email=%s
            WHERE id=%s
            """,
            (
                name,
                email,
                id
            )
        )

        mysql.connection.commit()

        cur.close()

        flash(
            "Member Updated",
            "success"
        )

        return redirect(
            url_for('members')
        )

    cur = get_cursor()

    cur.execute(
        "SELECT name,email FROM members WHERE id=%s",
        [id]
    )

    member = cur.fetchone()

    cur.close()

    return render_template(
        'edit_member.html',
        form=form,
        member=member
    )


# =========================================================
# DELETE MEMBER
# =========================================================

@app.route('/delete_member/<string:id>', methods=['POST'])
def delete_member(id):

    cur = get_cursor()

    try:

        cur.execute(
            "DELETE FROM members WHERE id=%s",
            [id]
        )

        mysql.connection.commit()

    except (MySQLdb.Error, MySQLdb.Warning) as e:

        print(e)

        flash(
            "Member could not be deleted",
            "danger"
        )

        flash(
            str(e),
            "danger"
        )

        return redirect(
            url_for('members')
        )

    finally:

        cur.close()

    flash(
        "Member Deleted",
        "success"
    )

    return redirect(
        url_for('members')
    )


# =========================================================
# BOOKS
# =========================================================

@app.route('/books')
def books():

    cur = get_cursor()

    result = cur.execute(
        """
        SELECT
            id,
            title,
            author,
            category,
            total_quantity,
            available_quantity,
            rented_count
        FROM books
        ORDER BY id DESC
        """
    )

    books = cur.fetchall()

    cur.close()

    if result > 0:

        return render_template(
            'books.html',
            books=books
        )

    msg = 'No Books Found'

    return render_template(
        'books.html',
        warning=msg
    )


# =========================================================
# VIEW BOOK
# =========================================================

@app.route('/book/<string:id>')
def viewBook(id):

    cur = get_cursor()

    result = cur.execute(
        "SELECT * FROM books WHERE id=%s",
        [id]
    )

    book = cur.fetchone()

    cur.close()

    if result > 0:

        return render_template(
            'view_book_details.html',
            book=book
        )

    msg = 'This Book Does Not Exist'

    return render_template(
        'view_book_details.html',
        warning=msg
    )


# =========================================================
# ADD BOOK FORM
# =========================================================

class AddBook(Form):

    id = StringField(
        'Book ID',
        [
            validators.Length(
                min=1,
                max=11
            )
        ]
    )

    title = StringField(
        'Title',
        [
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    author = StringField(
        'Author(s)',
        [
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    category = SelectField(
        'Category',
        choices=[
            ('Tamil Kavithai', 'Tamil Kavithai'),
            ('Wizard / Fantasy', 'Wizard / Fantasy'),
            ('Tamil Novels', 'Tamil Novels'),
            ('Romance', 'Romance'),
            ('Mystery / Thriller', 'Mystery / Thriller'),
            ('Science', 'Science'),
            ('History', 'History'),
            ('Other', 'Other')
        ],
        validators=[
            validators.InputRequired()
        ]
    )

    average_rating = FloatField(
        'Average Rating',
        [
            validators.NumberRange(
                min=0,
                max=5
            )
        ]
    )

    isbn = StringField(
        'ISBN',
        [
            validators.Length(
                min=10,
                max=10
            )
        ]
    )

    isbn13 = StringField(
        'ISBN13',
        [
            validators.Length(
                min=13,
                max=13
            )
        ]
    )

    language_code = StringField(
        'Language',
        [
            validators.Length(
                min=1,
                max=3
            )
        ]
    )

    num_pages = IntegerField(
        'No. of Pages',
        [
            validators.NumberRange(
                min=1
            )
        ]
    )

    ratings_count = IntegerField(
        'No. of Ratings',
        [
            validators.NumberRange(
                min=0
            )
        ]
    )

    text_reviews_count = IntegerField(
        'No. of Text Reviews',
        [
            validators.NumberRange(
                min=0
            )
        ]
    )

    publication_date = DateField(
        'Publication Date',
        [
            validators.InputRequired()
        ]
    )

    publisher = StringField(
        'Publisher',
        [
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    total_quantity = IntegerField(
        'Total No. of Books',
        [
            validators.NumberRange(
                min=1
            )
        ]
    )


# =========================================================
# ADD BOOK
# =========================================================

@app.route('/add_book', methods=['GET', 'POST'])
def add_book():

    form = AddBook(request.form)
    if request.method == 'POST':

        print("POST received")

        if not form.validate():
            print("FORM ERRORS:", form.errors)
            return render_template(
                'add_book.html',
                form=form,
                error=str(form.errors)
            )

        cur = get_cursor()

        # Check duplicate ID

        cur.execute(
            "SELECT id FROM books WHERE id=%s",
            [form.id.data]
        )

        book = cur.fetchone()

        if book:

            error = 'Book with that ID already exists'

            cur.close()

            return render_template(
                'add_book.html',
                form=form,
                error=error
            )

        # Insert book

        cur.execute(
            """
            INSERT INTO books
            (
                id,
                title,
                author,
                category,
                average_rating,
                isbn,
                isbn13,
                language_code,
                num_pages,
                ratings_count,
                text_reviews_count,
                publication_date,
                publisher,
                total_quantity,
                available_quantity,
                rented_count
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                form.id.data,
                form.title.data,
                form.author.data,
                form.category.data,
                form.average_rating.data,
                form.isbn.data,
                form.isbn13.data,
                form.language_code.data,
                form.num_pages.data,
                form.ratings_count.data,
                form.text_reviews_count.data,
                form.publication_date.data,
                form.publisher.data,
                form.total_quantity.data,
                form.total_quantity.data,
                0
            )
        )

        mysql.connection.commit()

        cur.close()

        flash(
            "New Book Added",
            "success"
        )

        return redirect(
            url_for('books')
        )

    return render_template(
        'add_book.html',
        form=form
    )


# =========================================================
# IMPORT BOOK FORM
# =========================================================

class ImportBooks(Form):

    no_of_books = IntegerField(
        'No. of Books*',
        [
            validators.NumberRange(min=1)
        ]
    )

    quantity_per_book = IntegerField(
        'Quantity Per Book*',
        [
            validators.NumberRange(min=1)
        ]
    )

    title = StringField(
        'Title',
        [
            validators.Optional(),
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    author = StringField(
        'Author(s)',
        [
            validators.Optional(),
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    isbn = StringField(
        'ISBN',
        [
            validators.Optional(),
            validators.Length(
                min=10,
                max=10
            )
        ]
    )

    publisher = StringField(
        'Publisher',
        [
            validators.Optional(),
            validators.Length(
                min=2,
                max=255
            )
        ]
    )


# =========================================================
# IMPORT BOOKS FROM FRAPPE API
# =========================================================

@app.route('/import_books', methods=['GET', 'POST'])
def import_books():

    form = ImportBooks(request.form)

    if request.method == 'POST' and form.validate():

        api_url = (
            'https://frappe.io/api/method/frappe-library?'
        )

        parameters = {
            'page': 1
        }

        if form.title.data:
            parameters['title'] = form.title.data

        if form.author.data:
            parameters['author'] = form.author.data

        if form.isbn.data:
            parameters['isbn'] = form.isbn.data

        if form.publisher.data:
            parameters['publisher'] = form.publisher.data

        cur = get_cursor()

        no_of_books_imported = 0

        repeated_book_ids = []

        while no_of_books_imported != form.no_of_books.data:

            r = requests.get(
                api_url +
                urllib.parse.urlencode(parameters)
            )

            res = r.json()

            if not res.get('message'):
                break

            for book in res['message']:

                cur.execute(
                    "SELECT id FROM books WHERE id=%s",
                    [book['bookID']]
                )

                book_found = cur.fetchone()

                if not book_found:

                    # API books get Other category
                    # because API does not provide our
                    # custom category.

                    cur.execute(
                        """
                        INSERT INTO books
                        (
                            id,
                            title,
                            author,
                            category,
                            average_rating,
                            isbn,
                            isbn13,
                            language_code,
                            num_pages,
                            ratings_count,
                            text_reviews_count,
                            publication_date,
                            publisher,
                            total_quantity,
                            available_quantity,
                            rented_count
                        )
                        VALUES
                        (
                            %s, %s, %s, %s,
                            %s, %s, %s, %s,
                            %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                        """,
                        (
                            book['bookID'],
                            book['title'],
                            book['authors'],
                            'Other',
                            book['average_rating'],
                            book['isbn'],
                            book['isbn13'],
                            book['language_code'],
                            book['  num_pages'],
                            book['ratings_count'],
                            book['text_reviews_count'],
                            book['publication_date'],
                            book['publisher'],
                            form.quantity_per_book.data,
                            form.quantity_per_book.data,
                            0
                        )
                    )

                    no_of_books_imported += 1

                    if (
                        no_of_books_imported ==
                        form.no_of_books.data
                    ):
                        break

                else:

                    repeated_book_ids.append(
                        book['bookID']
                    )

            parameters['page'] += 1

        mysql.connection.commit()

        cur.close()

        msg = (
            str(no_of_books_imported)
            + "/"
            + str(form.no_of_books.data)
            + " books have been imported. "
        )

        msg_type = 'success'

        if no_of_books_imported != form.no_of_books.data:

            msg_type = 'warning'

            if len(repeated_book_ids) > 0:

                msg += (
                    str(len(repeated_book_ids))
                    + " books were found with already "
                    "existing IDs."
                )

            else:

                msg += (
                    str(
                        form.no_of_books.data -
                        no_of_books_imported
                    )
                    + " matching books were not found."
                )

        flash(
            msg,
            msg_type
        )

        return redirect(
            url_for('books')
        )

    return render_template(
        'import_books.html',
        form=form
    )


# =========================================================
# EDIT BOOK
# =========================================================

@app.route('/edit_book/<string:id>', methods=['GET', 'POST'])
def edit_book(id):

    form = AddBook(request.form)

    cur = get_cursor()

    # Get current book

    cur.execute(
        "SELECT * FROM books WHERE id=%s",
        [id]
    )

    book = cur.fetchone()

    if not book:

        cur.close()

        flash(
            "Book not found",
            "danger"
        )

        return redirect(
            url_for('books')
        )

    # POST

    if request.method == 'POST' and form.validate():

        # Check duplicate ID

        if str(form.id.data) != str(id):

            cur.execute(
                "SELECT id FROM books WHERE id=%s",
                [form.id.data]
            )

            existing_book = cur.fetchone()

            if existing_book:

                error = (
                    'Book with that ID already exists'
                )

                cur.close()

                return render_template(
                    'edit_book.html',
                    form=form,
                    error=error,
                    book=book
                )

        # Calculate available quantity

        available_quantity = (
            book['available_quantity']
            +
            (
                form.total_quantity.data
                -
                book['total_quantity']
            )
        )

        if available_quantity < 0:
            available_quantity = 0

        # Update book

        cur.execute(
            """
            UPDATE books
            SET
                id=%s,
                title=%s,
                author=%s,
                category=%s,
                average_rating=%s,
                isbn=%s,
                isbn13=%s,
                language_code=%s,
                num_pages=%s,
                ratings_count=%s,
                text_reviews_count=%s,
                publication_date=%s,
                publisher=%s,
                total_quantity=%s,
                available_quantity=%s
            WHERE id=%s
            """,
            (
                form.id.data,
                form.title.data,
                form.author.data,
                form.category.data,
                form.average_rating.data,
                form.isbn.data,
                form.isbn13.data,
                form.language_code.data,
                form.num_pages.data,
                form.ratings_count.data,
                form.text_reviews_count.data,
                form.publication_date.data,
                form.publisher.data,
                form.total_quantity.data,
                available_quantity,
                id
            )
        )

        mysql.connection.commit()

        cur.close()

        flash(
            "Book Updated",
            "success"
        )

        return redirect(
            url_for('books')
        )

    cur.close()

    return render_template(
        'edit_book.html',
        form=form,
        book=book
    )


# =========================================================
# DELETE BOOK
# =========================================================

@app.route('/delete_book/<string:id>', methods=['POST'])
def delete_book(id):

    cur = get_cursor()

    try:

        cur.execute(
            "DELETE FROM books WHERE id=%s",
            [id]
        )

        mysql.connection.commit()

    except (MySQLdb.Error, MySQLdb.Warning) as e:

        print(e)

        flash(
            "Book could not be deleted",
            "danger"
        )

        flash(
            str(e),
            "danger"
        )

        return redirect(
            url_for('books')
        )

    finally:

        cur.close()

    flash(
        "Book Deleted",
        "success"
    )

    return redirect(
        url_for('books')
    )


# =========================================================
# TRANSACTIONS
# =========================================================

@app.route('/transactions')
def transactions():

    cur = get_cursor()

    result = cur.execute(
        "SELECT * FROM transactions"
    )

    transactions = cur.fetchall()

    cur.close()

    # Replace NULL values

    for transaction in transactions:

        for key, value in transaction.items():

            if value is None:
                transaction[key] = "-"

    if result > 0:

        return render_template(
            'transactions.html',
            transactions=transactions
        )

    msg = 'No Transactions Found'

    return render_template(
        'transactions.html',
        warning=msg
    )


# =========================================================
# ISSUE BOOK FORM
# =========================================================

class IssueBook(Form):

    book_id = SelectField(
        'Book ID',
        choices=[]
    )

    member_id = SelectField(
        'Member ID',
        choices=[]
    )

    per_day_fee = FloatField(
        'Per Day Renting Fee',
        [
            validators.NumberRange(
                min=1
            )
        ]
    )


# =========================================================
# ISSUE BOOK
# =========================================================

@app.route('/issue_book', methods=['GET', 'POST'])
def issue_book():

    form = IssueBook(request.form)

    cur = get_cursor()

    # Books

    cur.execute(
        "SELECT id, title FROM books"
    )

    books_data = cur.fetchall()

    book_ids_list = []

    for book in books_data:

        book_ids_list.append(
            (
                str(book['id']),
                book['title']
            )
        )

    # Members

    cur.execute(
        "SELECT id, name FROM members"
    )

    members_data = cur.fetchall()

    member_ids_list = []

    for member in members_data:

        member_ids_list.append(
            (
                str(member['id']),
                member['name']
            )
        )

    form.book_id.choices = book_ids_list

    form.member_id.choices = member_ids_list

    if request.method == 'POST' and form.validate():

        cur.execute(
            """
            SELECT available_quantity
            FROM books
            WHERE id=%s
            """,
            [form.book_id.data]
        )

        result = cur.fetchone()

        if not result:

            cur.close()

            flash(
                "Book not found",
                "danger"
            )

            return redirect(
                url_for('issue_book')
            )

        available_quantity = (
            result['available_quantity']
        )

        if available_quantity < 1:

            error = (
                'No copies of this book are '
                'available to be rented'
            )

            cur.close()

            return render_template(
                'issue_book.html',
                form=form,
                error=error
            )

        # Create transaction

        cur.execute(
            """
            INSERT INTO transactions
            (
                book_id,
                member_id,
                per_day_fee
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                form.book_id.data,
                form.member_id.data,
                form.per_day_fee.data
            )
        )

        # Update book quantity

        cur.execute(
            """
            UPDATE books
            SET
                available_quantity =
                    available_quantity - 1,
                rented_count =
                    rented_count + 1
            WHERE id=%s
            """,
            [
                form.book_id.data
            ]
        )

        mysql.connection.commit()

        cur.close()

        flash(
            "Book Issued",
            "success"
        )

        return redirect(
            url_for('transactions')
        )

    cur.close()

    return render_template(
        'issue_book.html',
        form=form
    )


# =========================================================
# RETURN BOOK FORM
# =========================================================

class ReturnBook(Form):

    amount_paid = FloatField(
        'Amount Paid',
        [
            validators.NumberRange(
                min=0
            )
        ]
    )


# =========================================================
# RETURN BOOK
# =========================================================
from decimal import Decimal
from datetime import datetime


@app.route(
    '/return_book/<string:transaction_id>',
    methods=['GET', 'POST']
)
def return_book(transaction_id):

    # Get form data
    form = ReturnBook(request.form)

    # Create cursor
    cur = get_cursor()

    # Get transaction details
    cur.execute(
        """
        SELECT *
        FROM transactions
        WHERE id=%s
        """,
        [transaction_id]
    )

    transaction = cur.fetchone()

    # Transaction not found
    if not transaction:
        cur.close()

        flash(
            "Transaction not found",
            "danger"
        )

        return redirect(
            url_for('transactions')
        )

    # -----------------------------------
    # Calculate total charge
    # -----------------------------------

    date = datetime.now()

    difference = (
        date -
        transaction['borrowed_on']
    )

    difference = difference.days

    # Convert per_day_fee to Decimal
    per_day_fee = Decimal(
        str(transaction['per_day_fee'])
    )

    total_charge = (
        Decimal(difference) *
        per_day_fee
    )

    # -----------------------------------
    # POST request
    # -----------------------------------

    if request.method == 'POST' and form.validate():

        # Convert amount paid to Decimal
        amount_paid = Decimal(
            str(form.amount_paid.data)
        )

        # Calculate transaction debt
        transaction_debt = (
            total_charge -
            amount_paid
        )

        # -----------------------------------
        # Get member details
        # -----------------------------------

        cur.execute(
            """
            SELECT
                outstanding_debt,
                amount_spent
            FROM members
            WHERE id=%s
            """,
            [
                transaction['member_id']
            ]
        )

        result = cur.fetchone()

        if not result:
            cur.close()

            flash(
                "Member not found",
                "danger"
            )

            return redirect(
                url_for('transactions')
            )

        # Convert MySQL Decimal values
        outstanding_debt = Decimal(
            str(result['outstanding_debt'] or 0)
        )

        amount_spent = Decimal(
            str(result['amount_spent'] or 0)
        )

        # -----------------------------------
        # Check outstanding debt limit
        # -----------------------------------

        new_outstanding_debt = (
            outstanding_debt +
            transaction_debt
        )

        if new_outstanding_debt > Decimal('500'):
            error = (
                'Outstanding Debt Cannot '
                'Exceed Rs.500'
            )

            cur.close()

            return render_template(
                'return_book.html',
                form=form,
                error=error,
                transaction=transaction,
                total_charge=total_charge,
                difference=difference
            )

        # -----------------------------------
        # Update transaction
        # -----------------------------------

        cur.execute(
            """
            UPDATE transactions
            SET
                returned_on=%s,
                total_charge=%s,
                amount_paid=%s
            WHERE id=%s
            """,
            (
                date,
                total_charge,
                amount_paid,
                transaction_id
            )
        )

        # -----------------------------------
        # Update member
        # -----------------------------------

        new_amount_spent = (
            amount_spent +
            amount_paid
        )

        cur.execute(
            """
            UPDATE members
            SET
                outstanding_debt=%s,
                amount_spent=%s
            WHERE id=%s
            """,
            (
                new_outstanding_debt,
                new_amount_spent,
                transaction['member_id']
            )
        )

        # -----------------------------------
        # Update book quantity
        # -----------------------------------

        cur.execute(
            """
            UPDATE books
            SET
                available_quantity =
                    available_quantity + 1
            WHERE id=%s
            """,
            [
                transaction['book_id']
            ]
        )

        # -----------------------------------
        # Commit changes
        # -----------------------------------

        mysql.connection.commit()

        cur.close()

        flash(
            "Book returned successfully",
            "success"
        )

        return redirect(
            url_for('transactions')
        )

    # -----------------------------------
    # GET request
    # -----------------------------------

    cur.close()

    # Calculate amount due for display
    amount_due = total_charge

    return render_template(
        'return_book.html',
        form=form,
        transaction=transaction,
        total_charge=total_charge,
        difference=difference,
        amount_due=amount_due
    )
    mysql.connection.commit()

    cur.close()

    flash(
        "Book Returned",
        "success"
    )

    return redirect(
        url_for('transactions')
    )

    cur.close()

    return render_template(
        'return_book.html',
        form=form,
        total_charge=total_charge,
        difference=difference,
        transaction=transaction
    )


# =========================================================
# REPORTS
# =========================================================

@app.route('/reports')
def reports():
    members = []
    books = []
    warnings = []

    try:
        cur = get_cursor()
        try:
            cur.execute(
                """
                SELECT id, name, amount_spent
                FROM members
                ORDER BY amount_spent DESC
                LIMIT 5
                """
            )
            members = cur.fetchall() or []

            cur.execute(
                """
                SELECT id, title, author, category,
                       total_quantity, available_quantity, rented_count
                FROM books
                ORDER BY rented_count DESC
                LIMIT 5
                """
            )
            books = cur.fetchall() or []
        finally:
            cur.close()

        if not members:
            warnings.append('No Members Found.')
        if not books:
            warnings.append('No Books Found.')
    except MySQLdb.Error as exc:
        app.logger.exception('Unable to load reports from MySQL')
        warnings.append(
            'Reports could not be loaded because the database connection failed. '
            'Check that MySQL is running and your .env credentials are correct.'
        )

    return render_template(
        'reports.html',
        members=members,
        books=books,
        warning=' '.join(warnings)
    )


# =========================================================
# SEARCH BOOK FORM
# =========================================================

class SearchBook(Form):

    title = StringField(
        'Title',
        [
            validators.Length(
                min=2,
                max=255
            )
        ]
    )

    author = StringField(
        'Author(s)',
        [
            validators.Length(
                min=2,
                max=255
            )
        ]
    )


# =========================================================
# SEARCH BOOK
# =========================================================

@app.route('/search_book', methods=['GET', 'POST'])
def search_book():

    form = SearchBook(request.form)
    cur = get_cursor()

    # Populate native autocomplete dropdowns from the live books table.
    cur.execute("SELECT DISTINCT title FROM books WHERE title IS NOT NULL AND title <> '' ORDER BY title")
    title_suggestions = [row['title'] for row in cur.fetchall()]

    cur.execute("SELECT DISTINCT author FROM books WHERE author IS NOT NULL AND author <> '' ORDER BY author")
    author_suggestions = [row['author'] for row in cur.fetchall()]

    if request.method == 'POST' and form.validate():

        title = '%' + form.title.data.strip() + '%'
        author = '%' + form.author.data.strip() + '%'

        result = cur.execute(
            """
            SELECT *
            FROM books
            WHERE title LIKE %s
            OR author LIKE %s
            """,
            [title, author]
        )

        books = cur.fetchall()
        cur.close()

        if result <= 0:
            return render_template(
                'search_book.html',
                form=form,
                warning='No Results Found',
                title_suggestions=title_suggestions,
                author_suggestions=author_suggestions
            )

        flash("Results Found", "success")
        return render_template(
            'search_book.html',
            form=form,
            books=books,
            title_suggestions=title_suggestions,
            author_suggestions=author_suggestions
        )

    cur.close()
    return render_template(
        'search_book.html',
        form=form,
        title_suggestions=title_suggestions,
        author_suggestions=author_suggestions
    )


# =========================================================
# LOGIN
# =========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        cur = None

        try:
            cur = get_cursor()

            cur.execute(
                "SELECT * FROM users WHERE email=%s",
                (email,)
            )

            user = cur.fetchone()

            if user and check_password_hash(user['password'], password):
                session.clear()
                session['user_id'] = user['id']
                session['user_email'] = user['email']

                flash("Login successful!", "success")
                return redirect(url_for('home'))

            flash("Invalid email or password.", "danger")

        except Exception:
            app.logger.exception("LOGIN FAILED")
            flash("Unable to login. Please try again.", "danger")

        finally:
            if cur:
                cur.close()

    return render_template('login.html')

# =========================================================
# DEMO FORGOT PASSWORD (NO OTP / NO EMAIL)
# =========================================================

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not email:
            flash("Please enter your registered email.", "danger")
            return redirect(url_for('forgot_password'))

        if len(new_password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for('forgot_password'))

        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for('forgot_password'))

        cur = get_cursor()

        try:
            cur.execute(
                "SELECT id FROM users WHERE email=%s",
                (email,)
            )

            user = cur.fetchone()

            if not user:
                flash("Email address not registered.", "danger")
                return redirect(url_for('forgot_password'))

            password_hash = generate_password_hash(new_password)

            cur.execute(
                "UPDATE users SET password=%s WHERE id=%s",
                (password_hash, user['id'])
            )

            mysql.connection.commit()

            flash("Password changed successfully! Please login.", "success")
            return redirect(url_for('login'))

        except Exception:
            mysql.connection.rollback()
            app.logger.exception("Forgot password failed")
            flash("Unable to update password. Please try again.", "danger")

        finally:
            cur.close()

    return render_template('forgot_password.html')


# =========================================================
# LOGOUT
# =========================================================

@app.route('/logout')
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for('login')
    )


# =========================================================
# SIGNUP
# =========================================================

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for('signup'))

        cur = get_cursor()
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        existing_user = cur.fetchone()
        if existing_user:
            cur.close()
            flash("Email already registered!", "danger")
            return redirect(url_for('signup'))

        password_hash = generate_password_hash(password)
        cur.execute(
            "INSERT INTO users (email, password) VALUES (%s, %s)",
            (email, password_hash)
        )
        mysql.connection.commit()
        cur.close()

        flash("Account created successfully! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == '__main__':

    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False)