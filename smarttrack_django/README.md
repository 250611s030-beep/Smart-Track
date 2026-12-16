# Smart Track – Logistics & Delivery Management (Django + MySQL)

Stack: HTML5, CSS3, JavaScript, Bootstrap 5, Python, Django, MySQL, Chart.js, Leaflet.js.

## Setup
1. Install Python 3.10+ and MySQL (XAMPP's MySQL works). Create the database:
   `CREATE DATABASE smart_track CHARACTER SET utf8mb4;`
2. In this folder:
   ```
   python -m venv venv
   venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   ```
   If `mysqlclient` fails to install on Windows, run `pip install pymysql` and add these two lines at the top of `smart_track/__init__.py`:
   `import pymysql; pymysql.install_as_MySQLdb()`
3. Database user/password: edit `DATABASES` in `smart_track/settings.py`, or set the environment variables `DB_USER`, `DB_PASSWORD`, `DB_HOST`.
4. Create tables, sample data and the admin account:
   ```
   python manage.py makemigrations tracking
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver
   ```
5. Open http://127.0.0.1:8000/ . Admin login: `admin@smart_track.in` / `admin123`.

No MySQL yet? Run once with `USE_SQLITE=1` (Windows: `set USE_SQLITE=1`) to try the project with a local file database.

## Pages
| Page | URL | Who |
|---|---|---|
| Home, About Us, Contact Us | `/`, `/about/`, `/contact/` | everyone |
| Track Parcel | `/track/?id=ST10001` | everyone |
| Login, Register, Forgot password | `/login/`, `/register/`, `/password-reset/` | everyone |
| Tracking Map | `/map/` | logged in (customers see only parcels assigned to their account) |
| Dashboard, Shipments, Reports | `/dashboard/`, `/shipments/`, `/reports/` | admin |
| Django admin panel | `/admin/` | admin |

Reports can be exported as Excel (`openpyxl`) and PDF (`reportlab`).

## Folder map
- `tracking/models.py` – City, Shipment, ShipmentEvent (delivery history)
- `tracking/views.py` – all pages, stats for charts, map JSON, exports
- `tracking/forms.py`, `urls.py`, `admin.py`
- `templates/` – Bootstrap 5 pages; `static/` – CSS and images
- `tracking/management/commands/seed_demo.py` – sample data

## Notes
- Forgot-password emails print in the terminal (console email backend). Change `EMAIL_BACKEND` in settings to send real mail.
- To give a customer a parcel on their map, pick their account in the "Customer account" field of the shipment form.
- Before deploying: set `DEBUG=0`, a real `SECRET_KEY`, and `ALLOWED_HOSTS`.
