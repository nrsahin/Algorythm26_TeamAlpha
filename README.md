# AlphaMandi Fullstack

A full-stack web application featuring a Python-based backend (ready for PythonAnywhere deployment) and a clean HTML/CSS/JavaScript frontend.

---

## 📁 Project Structure

```text
Algorythm26_TeamAlpha-main/
├── README.md
├── index.html
├── assets/
│   ├── css/
│   │   └── styles.css
│   └── js/
│       ├── app.js
│       └── config.js
└── backend/
    ├── app.py
    ├── app1.py
    ├── ca.pem
    ├── db.py
    ├── requirements.txt
    ├── schema.sql
    ├── seed_db.py
    └── wsgi_pythonanywhere.py
```

*(Note: macOS metadata files under `__MACOSX/` generated during zip compression are excluded from the structure above.)*

---

## 🛠️ Tech Stack

* **Frontend:** HTML5, CSS3, Vanilla JavaScript
* **Backend:** Python (WSGI-compatible web framework, e.g., Flask)
* **Database:** Relational SQL Database (configured via `schema.sql` and `db.py`)
* **Deployment:** PythonAnywhere WSGI support

---

## 🚀 Getting Started

### Prerequisites

* Python 3.8+
* `pip` (Python package manager)
* A compatible SQL database server (SQLite, MySQL, or PostgreSQL depending on `db.py` / `requirements.txt`)

### 1. Backend Setup

1. Navigate to the `backend` directory:
   ```bash
   cd alphamandi_fullstack-5/backend
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and fill in your database credentials, secret keys, and environment settings.

5. Initialize and seed the database:
   * Apply `schema.sql` to your database instance.
   * Run the seed script to populate initial data:
     ```bash
     python seed_db.py
     ```

6. Start the backend server:
   ```bash
   python app.py
   ```

---

### 2. Frontend Setup

1. Navigate to the `frontend/assets/js/` directory and check `config.js` to ensure the API base URL points to your running backend server (e.g., `http://127.0.0.1:5000`).
2. Serve the `frontend/` directory using any local static server (such as VS Code Live Server or Python's built-in HTTP server):
   ```bash
   cd alphamandi_fullstack-5/frontend
   python -m http.server 8000
   ```
3. Open your browser and visit `http://localhost:8000`.

---

## ☁️ Deployment (PythonAnywhere)

This repository includes `backend/wsgi_pythonanywhere.py` to streamline deployment on PythonAnywhere:

1. Upload the project files to your PythonAnywhere account.
2. Set up a virtual environment and install packages from `backend/requirements.txt`.
3. Configure your environment variables in `backend/.env`.
4. Point your PythonAnywhere Web App's WSGI configuration file to `backend/wsgi_pythonanywhere.py`.
5. Host the `frontend/` directory as static files or on a static hosting provider, updating `frontend/assets/js/config.js` with your live PythonAnywhere API domain.
