# STORVANTA — Smart Inventory and Business Analytics System

STORVANTA is a web-based inventory management and business analytics system built with **Django**, **PostgreSQL**, **Bootstrap 5**, and **Chart.js**. It centralizes product, supplier, purchase, and sales tracking with role-based access control and an interactive analytics dashboard.

## Tech Stack
- **Backend:** Python, Django, `django-crispy-forms`, `crispy-bootstrap5`
- **Database:** PostgreSQL (`psycopg2`)
- **Frontend:** HTML, CSS, Bootstrap 5, Bootstrap Icons, JavaScript, Chart.js

## User Roles
| Role | Capabilities |
| :--- | :--- |
| **Admin** | Full access to all inventory, sales, analytics, and user management (create, enable/disable, or delete accounts) |
| **Inventory Manager** | Manage categories, suppliers, products, stock movements, purchase recording/cancellation, and CSV exports |
| **Sales Staff** | View live stock availability, record/cancel sales, print/save PDF sale receipts, and export sales CSV |

## Key Features
- **Interactive Analytics Dashboard:** KPI summary cards, timeframe filter (Last 30 Days, Last 6 Months, All Time), Monthly Sales vs. Purchases chart, Products by Category chart, Top 5 Selling Products chart, Stock Health breakdown, and Low-Stock Alerts with one-click restocking.
- **Atomic Stock Management:** Purchases automatically increase stock and Sales automatically deduct stock inside `transaction.atomic()`, blocking overselling on the server.
- **Safe Transaction Cancellation:** Cancelling a purchase or sale safely reverses the stock change.
- **Search, Filters & Exports:** Product search (name, SKU, category, supplier), CSV exports (Sales, Purchases, Low-Stock), and printable Sales Receipts.
- **Authentication:** Custom `Login` (`AbstractUser`) model with role-checking decorators and built-in password change.

## Local Setup

1. **Clone the repository**
   ```bash
   git clone [https://github.com/IncurseRed-004/STORVANTA.git](https://github.com/IncurseRed-004/STORVANTA.git)
   cd STORVANTA