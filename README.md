# Smart Local Water Supply Monitoring & Complaint Management System

Beginner-friendly Python + Streamlit + MySQL project.

## Features
- Resident registration with area selection and role-based login
- Admin adds areas, creates worker accounts and water schedules
- Resident submits complaints; area ID is taken automatically from their account
- Admin views complaints and assigns a worker
- Worker sees assigned work and updates status
- Resident tracks complaint status and submits feedback after completion
- Notification bell, unread count, mark-as-read
- Admin feedback and area-wise reports

## Setup
1. Install Python 3.10+ and MySQL Server. Start the MySQL service.
2. Open MySQL Workbench and run all statements in `schema.sql`.
3. Open `db.py` and set `DB_CONFIG` values to your MySQL host, username, password, database and port. You can instead set environment variables `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT`.
4. Open terminal in this folder and run:
   ```bash
   python -m venv .venv
   ```
   Windows: `.venv\\Scripts\\activate`
5. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
6. Start the site:
   ```bash
   streamlit run app.py
   ```
7. First admin login: username `admin`, password `ChangeMe@123`. Change this password before real use (this starter code does not yet provide a password-change page). Do not expose these demo credentials publicly.
8. Admin adds areas, then creates worker accounts. Residents can then register and choose their area.

## Area mapping
The resident's selected `area_id` is stored in `users`. When they submit a complaint, the app reads that saved `area_id` from their logged-in account and inserts it into `complaints`. Residents only see schedules for their own area.

## GitHub
Create a private GitHub repository. Add `.gitignore` before pushing. Never commit database passwords, real resident data, or `.env` files. Example:
```
.venv/
__pycache__/
.env
.streamlit/secrets.toml
```

## Deployment note
A Streamlit app hosted online needs a reachable hosted MySQL database; your laptop's `localhost` database is not accessible to the hosted app. Configure the deployment's environment variables/secrets with the hosted database credentials. Use HTTPS, strong unique admin credentials, backups, and security review before real public use.

This is an educational starter project. Test using sample data before real use.
