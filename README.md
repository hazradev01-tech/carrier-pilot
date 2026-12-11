# CareerPilot — Flask + SQLite (beginner version)

This version uses **SQLite only**. Firebase has been removed. SQLite is a small database stored in the project file `careerpilot.db`; you do not need to create an online database account or install a database server.

The resume matcher in this starter is a keyword-overlap analyzer, not a trained AI model. It accepts PDF, DOCX and TXT files up to 5 MB. Uploaded files are deleted after analysis; the score and keyword results are stored in SQLite.

## 1. Install Python
Install Python 3.10 or newer. During Windows installation, select **Add Python to PATH**.

## 2. Open the project folder in VS Code
Open the folder that contains `app.py`. Open VS Code Terminal → New Terminal.

## 3. Create a virtual environment (recommended)
Windows:
```powershell
python -m venv venv
venv\Scripts\activate
```
macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

## 4. Install the required packages
```bash
pip install -r requirements.txt
```

## 5. Create your environment file
Copy `.env.example` and name the copy `.env`. Set a long random value for `FLASK_SECRET_KEY`. For your first local test, you can leave `FLASK_DEBUG=true`.

## 6. Start CareerPilot
```bash
python app.py
```
Open http://127.0.0.1:5000 in your browser. The app automatically creates `careerpilot.db` the first time it starts. **Do not create this database file yourself.**

## 7. Create your account
Click Create account and register. Passwords are saved as secure password hashes, not as plain text.

## 8. Make your account the admin
Stop the app with Ctrl+C in the terminal. Run:
```bash
python scripts/make_admin.py
```
Enter the email address you registered with. Start the app again with `python app.py`, log out, and log in. You should now see the admin dashboard.

**Important:** Never give ordinary users admin access. The admin page and its JSON data endpoint check the user's role on the server.

## Files you should know
- `app.py` — Python code for the website, login, registration and database.
- `careerpilot.db` — the SQLite database; created automatically when the app starts.
- `templates/` — HTML pages.
- `static/css/style.css` — website design.
- `static/js/` — small browser scripts, including admin dashboard refresh.
- `uploads/` — temporary resume uploads; files are removed after analysis.

## Notes
- The admin dashboard refreshes every 5 seconds. This is automatic polling, not instant push updates.
- This is a learning/development project. Before putting it on the public internet, add CSRF protection, HTTPS, secure production settings, backups and rate limiting.
- Keep `.env` and `careerpilot.db` private. Do not upload them to a public Git repository.
