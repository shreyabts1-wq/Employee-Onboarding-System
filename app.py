from flask import Flask, render_template, request, redirect, send_from_directory
from werkzeug.utils import secure_filename
import sqlite3
import os
import uuid

app = Flask(__name__)

# APPLICATION CONFIGURATION
UPLOAD_FOLDER = 'uploads'
DATABASE = 'eos.db'

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# DATABASE CONNECTION
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# DATABASE INITIALIZATION
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            employee_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            department TEXT,
            designation TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_type TEXT NOT NULL,
            filename TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    ''')

    conn.commit()
    conn.close()


init_db()


# 1. HOME PAGE
@app.route('/')
def home():
    return render_template('index.html')


# 2. EMPLOYEE LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        email = request.form.get('email')
        password = request.form.get('password')

        if email == 'employee@gmail.com' and password == '12345':
            return redirect('/dashboard')

        return 'Invalid email or password. Please try again.'

    return render_template('login.html')


# 3. EMPLOYEE DASHBOARD
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


# 4. EMPLOYEE PROFILE
@app.route('/profile', methods=['GET', 'POST'])
def profile():

    if request.method == 'POST':

        name = request.form.get('name')
        employee_id = request.form.get('employee_id')
        email = request.form.get('email')
        phone = request.form.get('phone')
        department = request.form.get('department')
        designation = request.form.get('designation')

        if not all([name, employee_id, email]):
            return 'Please fill in all required fields.'

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT OR REPLACE INTO employees
                (employee_id, name, email, phone, department, designation)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                employee_id,
                name,
                email,
                phone,
                department,
                designation
            ))

            conn.commit()
            message = 'Employee Profile Saved Successfully!'

        except sqlite3.Error:
            message = 'Unable to save employee profile.'

        conn.close()

        return f'''
            <h2>{message}</h2>
            <a href="/dashboard">Back to Dashboard</a>
        '''

    return render_template('profile.html')


# 5. DOCUMENT UPLOAD
@app.route('/upload', methods=['GET', 'POST'])
def upload():

    if request.method == 'POST':

        file = request.files.get('document')
        document_type = request.form.get('document_type')

        if not file or not file.filename or not document_type:
            return 'Please select a document and document type.'

        original_filename = secure_filename(file.filename)

        if not original_filename:
            return 'Invalid filename.'

        filename = str(uuid.uuid4()) + '_' + original_filename

        file.save(
            os.path.join(app.config['UPLOAD_FOLDER'], filename)
        )

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO documents
            (document_type, filename, status)
            VALUES (?, ?, ?)
        ''', (document_type, filename, 'Pending'))

        conn.commit()
        conn.close()

        return '''
            <h2>Document Uploaded Successfully!</h2>
            <p>Your document is awaiting HR verification.</p>
            <a href="/dashboard">Back to Dashboard</a>
        '''

    return render_template('upload.html')


# 6. HR DASHBOARD
@app.route('/hr')
def hr_dashboard():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM documents ORDER BY id DESC')
    documents = cursor.fetchall()

    conn.close()

    return render_template(
        'hr_dashboard.html',
        documents=documents
    )


# 7. HR DOCUMENT APPROVAL AND REJECTION
@app.route('/verify/<int:document_id>', methods=['POST'])
def verify_document(document_id):

    status = request.form.get('status')

    if status not in ['Approved', 'Rejected']:
        return 'Invalid document status.'

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        'UPDATE documents SET status = ? WHERE id = ?',
        (status, document_id)
    )

    conn.commit()
    conn.close()

    return redirect('/hr')


# 8. VIEW UPLOADED DOCUMENT
@app.route('/view_document/<filename>')
def view_document(filename):

    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        filename,
        as_attachment=False
    )


# 9. EMPLOYEE TASKS
@app.route('/tasks')
def tasks():
    return render_template('tasks.html')


# 10. TRAINING RESOURCES
@app.route('/training')
def training():
    return render_template('training.html')


# 11. ONBOARDING PROGRESS
@app.route('/progress')
def progress():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM employees')
    employee_count = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM documents')
    document_count = cursor.fetchone()[0]

    cursor.execute('''
        SELECT COUNT(*) FROM documents
        WHERE status = 'Approved'
    ''')
    approved_count = cursor.fetchone()[0]

    conn.close()

    return render_template(
        'progress.html',
        employee_count=employee_count,
        document_count=document_count,
        approved_count=approved_count
    )


# RUN APPLICATION
if __name__ == '__main__':
    app.run(debug=True)
