# National Parks Database (CS348 Stage 2), Django version

A web app for managing and reporting on U.S. national parks.
Built with Python and Django. The database is SQLite, which comes with Python, so there is no database server to install.

- **Requirement 1 (insert, update, delete):** `/parks/`
- **Requirement 2 (filter and report):** `/report/`
- **Admin site (all tables):** `/admin/`

---

## 1. What you need

- **Python 3.10 or newer.** Check with `python --version` (Windows) or `python3 --version` (macOS and Linux).
- Nothing else. Django is installed from `requirements.txt`.

---

## 2. Install and set up

Open a terminal in the `nationalparks` folder (the one that contains `manage.py`).

### macOS or Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_parks
```

### Windows (PowerShell)

```powershell
py -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_parks
```

If PowerShell says scripts are disabled, run this once and try the activate command again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Windows (Command Prompt)

```bat
py -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_parks
```

**What these steps do:** `venv` creates a private Python environment for this project. `migrate` creates the database tables in `db.sqlite3`. `seed_parks` loads sample states, parks, facilities, lodging, and features. You can run `seed_parks` again safely, because it does not create duplicates.

**Optional: create an admin login** (used for `/admin/`):

```bash
python manage.py createsuperuser
```

Each time you open a new terminal, activate the environment again before running `python manage.py ...` (the `source` or `Activate` line above).

---

## 3. Run the app

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser. Press `Ctrl+C` in the terminal to stop the server.

| Page | Address |
|---|---|
| Home | http://127.0.0.1:8000/ |
| Manage parks (add, edit, delete, search) | http://127.0.0.1:8000/parks/ |
| Filter and report | http://127.0.0.1:8000/report/ |
| Admin (all tables) | http://127.0.0.1:8000/admin/ |

---

## 4. Run the tests

```bash
python manage.py test parks
```

All 22 tests should pass. The tests create their own temporary database, so your data is not affected.

---

## 5. Reset the database

Stop the server first, then delete the database file and load the sample data again.

```bash
rm db.sqlite3                  # macOS / Linux
del db.sqlite3                 # Windows
python manage.py migrate
python manage.py seed_parks
```

---

## 6. Viewing the database

- **Django shell (no extra software):** `python manage.py shell`, then for example `from parks.models import Park` and `Park.objects.all()`.
- **DB Browser for SQLite (free GUI):** open `db.sqlite3` and browse the tables `parks_park`, `parks_state`, `parks_parkstate`, `parks_facility`, `parks_lodging`, and `parks_parkfeature`.
- **The CREATE TABLE statements:** `python manage.py sqlmigrate parks 0001`

---

## 7. Where things are in the code

| Need | File |
|---|---|
| Tables, primary keys, foreign keys | `parks/models.py` |
| Form validation (park code, states, ranges) | `parks/forms.py` |
| Insert, update, delete, and report logic | `parks/views.py` |
| URLs | `parks/urls.py` |
| HTML pages | `parks/templates/parks/` |
| Park detail page (states, facilities, lodging, features) | `ParkDetailView` in `parks/views.py`, `parks/templates/parks/park_detail.html` |
| Sample data | `parks/management/commands/seed_parks.py` |
| Tests | `parks/tests.py` |
| Settings | `config/settings.py` |

---

## 8. Demo script (about 10 minutes)

1. **Show the tables.** Open DB Browser for SQLite and show `parks_park` (primary key `park_id`) and `parks_parkstate` (the junction table). Show that Yellowstone has three rows there. Then click Yellowstone's name in **Manage parks** to open its detail page, which lists its facilities, lodging, and features.

2. **Requirement 1a, insert.** Go to **Manage parks** and click **Add a park**. Enter code `TEST`, a name, a date, a fee, and a size. Check Arizona and California, then click **Save**. Refresh the DB Browser to show the new rows in `parks_park` and `parks_parkstate`.

3. **Requirement 1a, update.** Click **Edit** on TEST. Change the size and uncheck California. Click **Save**. Show that `parks_parkstate` now has one row for TEST.

4. **Requirement 1a, delete.** Click **Delete** on TEST. The confirmation page lists the linked rows that will also be deleted. Confirm, then read the message at the top of the page.

5. **Requirement 2b, report before and after a change.**
   - Open **Filter and report**. Set the entrance fee from 30 to 36, check **Water**, and click **Run report**. Four parks match: Acadia, Grand Canyon, Yellowstone, and Yosemite. Note the timestamp.
   - Go to **Manage parks**, click **Edit** on Yellowstone, change the fee to 40, and click **Save**.
   - Run the report again. Yellowstone is gone, and the timestamp has changed.
   - Set Yellowstone's fee back to 35 when you finish.

6. **Requirement 2c, dynamic lists.** Open **Admin**, go to **States**, and add Nevada (`NV`, Nevada, West). Return to **Filter and report**. Nevada now appears in the State dropdown, and the park form's state checkboxes show it too. No code changed. Delete Nevada in the admin afterward.

7. **Show the code.** In `parks/views.py`, show `park_report` and `apply_report_filters`, and `ParkCreateView.form_valid` (which uses `transaction.atomic`). In `parks/forms.py`, show the `ParkReportForm.__init__` that builds the feature checkboxes from the database. On the report page, open the "Show the SQL" box.

---

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `python: command not found` | Use `python3` on macOS and Linux, or `py` on Windows. |
| `No module named django` | The virtual environment is not active. Run the activate command from step 2. |
| `Port 8000 is already in use` | Run `python manage.py runserver 8001` and open port 8001. |
| The pages show no parks | Run `python manage.py seed_parks`. |
| After editing `parks/models.py` | Run `python manage.py makemigrations parks`, then `python manage.py migrate`. |

---

## Notes

- Django's ORM passes all user input as query parameters. This protects against SQL injection, which is part of Stage 3.
- Adding, editing, and deleting parks each run inside a transaction (`transaction.atomic` or Django's built-in cascade delete), so a failed save leaves no partial data.
- `DEBUG` is on for development. Set the `DJANGO_SECRET_KEY` environment variable before any shared or public deployment.
