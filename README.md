# FoodBridge - Community Food Donation & Rescue Platform

## Project Introduction

**FoodBridge** is a full-stack web application designed to reduce edible food waste and combat hunger by connecting **Food Donors** (restaurants, bakeries, hostels, caterers, and households) with **Food Receivers** (NGOs, shelters, and community kitchens). Donors can post surplus food with pickup locations and collection deadlines, while receivers can search, filter, and claim available food safely in real time.

## Features

- **Role-Based Authentication:** Secure registration and login with password hashing (`Werkzeug`) and session management (`Flask`) for two roles: `donor` and `receiver`.
- **Protected Dashboards:** Separate, role-protected dashboards for donors and receivers with live summary statistics cards.
- **Food Donation Management:** Donors can publish surplus food with name, category, quantity, description, pickup address, and collection deadline.
- **Search & Category Filtering:** Receivers and visitors can browse available food and filter listings by food name and category.
- **Atomic Claim Transactions:** Uses SQLite `BEGIN IMMEDIATE` transactions and `UNIQUE` constraints so two receivers cannot claim the same donation simultaneously.
- **Expiration & Ownership Rules:** Expired donations cannot be claimed, claimed donations disappear from the available feed, and only the creator donor can mark a donation as collected.
- **Donation & Claim History:** Dedicated history views (`My Donations` and `My Claims`) to track the complete lifecycle from listing to collection.
- **Responsive UI:** Built with Bootstrap 5, Bootstrap Icons, and a custom Forest Green, Cream, White, and Soft Orange theme.

## Technologies Used

- **Backend:** Python 3, Flask 3, Werkzeug Security
- **Database:** SQLite 3 (`sqlite3` standard library)
- **Frontend:** HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Bootstrap Icons
- **Templating:** Jinja2

## Installation Steps

1. **Navigate to the project folder:**
   ```powershell
   cd "c:\Users\ACER\OneDrive\Desktop\food mini proj"
   ```

2. **Activate the existing Python virtual environment (Windows PowerShell):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   *(If using Command Prompt, run `venv\Scripts\activate.bat`.)*

3. **Verify or install dependencies from `requirements.txt`:**
   ```powershell
   pip install -r requirements.txt
   ```

## Running Instructions

1. **(Optional) Initialize the database manually:**
   The application automatically initializes `foodbridge.db` on startup, or you can initialize it directly with:
   ```powershell
   python database.py
   ```

2. **Start the Flask development server:**
   ```powershell
   python app.py
   ```

3. **Open the application in your browser:**
   Visit [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Folder Structure

```text
food mini proj/
├── app.py                  # Flask routes, session auth, and business rules
├── database.py             # SQLite schema, initialization, and transactional queries
├── requirements.txt        # Python dependencies
├── README.md               # Project overview and setup instructions
├── REPORT.md               # Complete college mini project report
├── VIVA.md                 # Viva questions and answers
├── .gitignore              # Ignored files for Git
├── templates/
│   ├── base.html           # Shared navbar, alerts, and footer layout
│   ├── index.html          # Home page with hero, stats, and recent donations
│   ├── login.html          # User login page
│   ├── register.html       # Donor/Receiver registration page
│   ├── donor_dashboard.html
│   ├── receiver_dashboard.html
│   ├── add_food.html       # Form to publish a food donation
│   ├── available_food.html # Browse, search, filter, and claim food
│   ├── my_donations.html   # Donor donation history and Mark Collected action
│   ├── my_claims.html      # Receiver claim history
│   └── about.html          # About FoodBridge and food safety rules
└── static/
    ├── css/
    │   └── style.css       # Custom Forest Green, Cream, White, Soft Orange styles
    └── js/
        └── script.js       # Client-side validation, toggles, and countdowns
```
