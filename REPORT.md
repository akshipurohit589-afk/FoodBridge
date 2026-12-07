# FoodBridge: Surplus Food Donation & Community Rescue System

**Second-Year College Mini Project Report**

---

## 1. Abstract

Food waste and hunger remain two interconnected global challenges. Every day, large amounts of safe, edible food from restaurants, college canteens, bakeries, events, and households are discarded due to the lack of a quick coordination channel with nearby shelters and NGOs. **FoodBridge** is a lightweight, beginner-friendly web application built using Python Flask, SQLite, HTML, CSS, JavaScript, and Bootstrap 5. It provides separate role-based workflows for **Donors** and **Receivers**. Donors can list surplus food items along with quantity, category, pickup location, and collection deadline, while receivers can search, filter, and claim available donations in real time. Using parameterized SQLite queries and atomic database transactions (`BEGIN IMMEDIATE`), the system guarantees data integrity, prevents duplicate claims, blocks expired food pickups, and tracks each donation through collection.

---

## 2. Problem Statement

In local communities, surplus food often spoils before charitable organizations even learn it is available. Existing informal methods (phone calls, messaging groups, or manual spreadsheets) suffer from several problems:

1. **Delayed Communication:** Surplus food has a short shelf life and requires immediate pickup.
2. **Double Booking Conflicts:** Two volunteers or NGOs may try to pick up the same donation simultaneously.
3. **Lack of Tracking:** Donors do not always know whether food was picked up, and receivers lack structured pickup details and deadlines.
4. **Expired Food Risks:** Without explicit collection deadlines, outdated food listings can create food safety hazards.

---

## 3. Objectives

- To build a simple, accessible web platform linking surplus food donors with local receivers.
- To enforce role-based access control separating donor operations (adding food, marking collected) from receiver operations (browsing and claiming food).
- To prevent race conditions and duplicate claims using SQLite database transactions.
- To enforce food freshness rules by validating collection deadlines and hiding/blocking expired donations.
- To provide clean dashboards, live statistics, and complete donation/claim history logs.

---

## 4. Methodology

The project follows an iterative **Software Development Life Cycle (SDLC)** model:

1. **Requirement Analysis:** Identified the core user roles (`donor`, `receiver`), donation lifecycle (`available` → `claimed` → `collected`), and food safety rules.
2. **Database Design:** Designed a normalized three-table SQLite schema (`users`, `donations`, `claims`) with primary keys, foreign keys, and `CHECK` / `UNIQUE` constraints.
3. **Backend Implementation:** Developed `database.py` for parameterized SQL operations and `app.py` with Flask routes, Werkzeug password hashing, session management, and `@login_required` / `@role_required` decorators.
4. **Frontend Development:** Built responsive templates using Jinja2, Bootstrap 5, custom CSS (Forest Green, Cream, White, Soft Orange theme), and vanilla JavaScript for form validation and user confirmations.
5. **Testing & Validation:** Executed automated end-to-end tests covering registration, login, adding donations, claiming, collection confirmation, expired food rejection, duplicate claim blocking, and unauthorized role access.

---

## 5. System Modules

### 5.1 Authentication & User Management Module
- Handles user registration (`/register`), login (`/login`), and logout (`/logout`).
- Hashes passwords with `werkzeug.security.generate_password_hash` and verifies with `check_password_hash`.
- Stores authenticated session state (`user_id`, `user_name`, `user_role`) in Flask's signed session cookie.

### 5.2 Donor Module
- **Donor Dashboard (`/donor/dashboard`):** Displays total, available, pending pickup, and collected counts alongside recent donations.
- **Add Food (`/add-food`):** Validates all required fields (`food_name`, `category`, `quantity`, `description`, `pickup_address`, `deadline`) and ensures the deadline is in the future.
- **My Donations (`/my-donations`):** Displays complete donation history with status filters (`All`, `Available`, `Claimed`, `Collected`, `Expired`) and receiver contact details.
- **Mark Collected (`/mark-collected/<id>`):** Allows only the donor who created the donation to confirm handover.

### 5.3 Receiver Module
- **Receiver Dashboard (`/receiver/dashboard`):** Displays live available counts, claimed totals, pending pickups, and recent claims.
- **Available Food & Search (`/available-food`):** Lists unexpired available donations with search by food name and filtering by category.
- **Claim Food (`/claim-food/<id>`):** Executes an atomic transaction to claim a donation once and redirects to claim history.
- **My Claims (`/my-claims`):** Shows donor contact information, pickup address, and collection status for claimed items.

### 5.4 Public Information Module
- **Home Page (`/`):** Hero overview, platform statistics cards, "How It Works" guide, and recent available donations.
- **About Page (`/about`):** Explains the project's mission, food safety rules, and participant roles.

---

## 6. Database Design

FoodBridge uses SQLite (`foodbridge.db`) with foreign key enforcement (`PRAGMA foreign_keys = ON;`).

### Table 1: `users`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique user identifier |
| `name` | TEXT | NOT NULL | Full name or organization name |
| `email` | TEXT | UNIQUE NOT NULL | Login email address |
| `password_hash` | TEXT | NOT NULL | Salted Werkzeug password hash |
| `role` | TEXT | NOT NULL, CHECK(`role` IN ('donor', 'receiver')) | Account role |
| `phone` | TEXT | NOT NULL | Contact phone number |
| `address` | TEXT | NOT NULL | Default address |
| `created_at` | TEXT | NOT NULL | Account creation timestamp |

### Table 2: `donations`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique donation ID |
| `donor_id` | INTEGER | NOT NULL, FOREIGN KEY → `users(id)` | Creator donor user ID |
| `food_name` | TEXT | NOT NULL | Name of the food item |
| `category` | TEXT | NOT NULL | Food category |
| `quantity` | TEXT | NOT NULL | Quantity / servings |
| `description` | TEXT | NOT NULL | Freshness and handling notes |
| `pickup_address` | TEXT | NOT NULL | Address for pickup |
| `deadline` | TEXT | NOT NULL | Collection deadline (`YYYY-MM-DD HH:MM`) |
| `status` | TEXT | NOT NULL, DEFAULT `'available'`, CHECK(`status` IN ('available','claimed','collected')) | Lifecycle status |
| `created_at` | TEXT | NOT NULL | Listing timestamp |

### Table 3: `claims`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique claim ID |
| `donation_id` | INTEGER | UNIQUE NOT NULL, FOREIGN KEY → `donations(id)` | Claimed donation (unique enforces single claim) |
| `receiver_id` | INTEGER | NOT NULL, FOREIGN KEY → `users(id)` | Receiver user ID |
| `claimed_at` | TEXT | NOT NULL | Claim timestamp |
| `collected_at` | TEXT | NULL | Handover timestamp |

---

## 7. Advantages

1. **Prevents Race Conditions:** `BEGIN IMMEDIATE` transactions ensure two receivers cannot claim the same food item simultaneously.
2. **Beginner-Friendly & Maintainable:** Clean separation between `database.py`, `app.py`, `templates/`, and `static/` without unnecessary complexity.
3. **Strong Security Basics:** Uses parameterized SQL queries (preventing SQL injection) and Werkzeug password hashing (protecting credentials).
4. **Zero Cost & Self-Contained:** Runs locally using Python's built-in SQLite database without external paid APIs.
5. **Responsive Design:** Bootstrap 5 layout works smoothly on desktop, tablet, and mobile screens.

---

## 8. Limitations

1. **No Real-Time Push Notifications:** Receivers must refresh the page to see newly posted food donations.
2. **No Geolocation / Map Integration:** Distances between donor and receiver are not automatically calculated.
3. **Manual Verification:** User organizations (NGOs/restaurants) are self-registered without external document verification.
4. **Single-Server SQLite:** Ideal for mini projects and local communities, though high-traffic production deployments would eventually migrate to PostgreSQL.

---

## 9. Future Scope

- Integrate interactive maps (e.g., Leaflet/OpenStreetMap) to display nearby food pickup locations.
- Add email or SMS alerts when new surplus food is posted in a receiver's area.
- Support food photo uploads and automatic expiry reminders.
- Add an Admin verification panel to approve NGOs and restaurant partners.
- Generate monthly food-rescue analytics reports (kg of food saved).
