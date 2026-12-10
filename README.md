# Restoran-Fintech — Restaurant Web Application

A web application built with **Django** for managing a restaurant's digital menu, branches, staff, shopping cart, and customer orders with instant **Telegram** notifications.

---

## Key Features

- **Digital Menu & Categories:** Browse dishes organized by active categories with images, descriptions, and discounts.
- **Shopping Cart (`Savat`):** Add menu items to the cart, manage quantities, and place orders online.
- **Branches (`Filiallar`):** View restaurant locations, operating hours (including 24/7 branches), and add new branch records.
- **Staff Directory (`Xodimlar`):** Showcase restaurant team members and chefs assigned to specific branches.
- **Telegram Integration:** Automated order and contact form alerts delivered directly via the Telegram Bot API.
- **Admin Dashboard:** Manage categories, menu items, branches, staff, and orders through the Django admin panel.

---

## Tech Stack

- **Backend:** Python, Django
- **Database:** SQLite (`db.sqlite3`)
- **Frontend:** Django Templates, HTML5, CSS3
- **Integrations:** Telegram Bot API

---

## Project Structure

````text
Restoran-Fintech/
├── core/               # Project settings, root URLs, ASGI/WSGI configuration
├── main/               # Main app (models, views, URLs, admin, Telegram utils)
├── media/              # Uploaded menu and staff images
├── templates/          # HTML templates and shared navbar partial
├── .env.example        # Environment variables template
├── .gitignore          # Git ignore rules
├── manage.py           # Django management entry point
└── requirements.txt    # Python dependencies
---

## Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/vtxnfod/Restoran-Fintech.git
cd Restoran-Fintech
````

### 2. Create and activate a virtual environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root (next to `manage.py`) based on `.env.example` and add your Telegram Bot API token:

```env
TG_TOKEN=your_telegram_bot_token_here
```

### 5. Apply migrations and create a superuser

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. Run the development server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` to view the site, or `http://127.0.0.1:8000/admin/` to access the admin panel.
