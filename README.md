# Food Waste Management System

A Streamlit web app backed by an Oracle database that connects food providers with receivers (NGOs, shelters) to reduce food waste.

## Features
- Explore food listings, filtered by city, food type and meal type
- Contact directory for providers and receivers
- Create claims, update their status and track remaining quantity
- Add, edit and delete providers, receivers and food listings
- Analytics: claims by status and food quantity by city

## Tech Stack
Python, Streamlit, Pandas, Oracle Database (`python-oracledb`), SQL

## Project Structure
```
app.py                  Streamlit application
requirements.txt        Python dependencies
database/
  schema.sql            Tables and sample data (fresh database)
  existing_db_setup.sql For a database that already has the tables
  crud/                 SQL Developer insert, update and delete scripts
  views/                Queries to view each table
```

## Setup
**1. Requirements:** Python 3.10+, Oracle Database (for example Oracle Database Free) and SQL Developer.

**2. Create the tables:** connect to your schema in SQL Developer, open `database/schema.sql` and press F5.
If the tables already exist, run `database/existing_db_setup.sql` instead.
The app adds the `CLAIMED_QUANTITY` column to `CLAIMS` on first run.

**3. Install dependencies:**
```bash
pip install -r requirements.txt
```

**4. Set the connection details (PowerShell):**
```powershell
$env:ORACLE_USER="your_username"
$env:ORACLE_PASSWORD="your_password"
$env:ORACLE_DSN="localhost:1521/FREEPDB1"
```

**5. Run the app:**
```bash
python -m streamlit run app.py
```

## Note
Sample organisations and contact numbers are fictional demo data.
