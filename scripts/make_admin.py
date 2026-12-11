"""Promote an existing CareerPilot account to admin. Run: python scripts/make_admin.py"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parents[1] / "careerpilot.db"
if not db_path.exists():
    print("Database not found. Start the app and register an account first.")
    raise SystemExit(1)
email = input("Enter the email address you registered with: ").strip().lower()
with sqlite3.connect(db_path) as conn:
    cur = conn.execute("UPDATE users SET role='admin' WHERE lower(email)=?", (email,))
    if cur.rowcount:
        print("Success! This account is now an admin. Log out and log in again.")
    else:
        print("No account found with that email. Register first, then run this script.")
