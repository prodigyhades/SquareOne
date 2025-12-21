# SquareOne

**SquareOne** is a social-first debt resolution and expense tracking platform designed to build trust through transparency. Unlike traditional expense splitters, SquareOne introduces a "Dual-Reputation Engine" that gamifies financial reliability and empathy between peers.

## Core Philosophy

Debt isn't just about money; it's about relationships. SquareOne tracks not just *what* you owe, but *how* you settle it.

### The Promise Protocol
A rigid state-machine governing the lifecycle of a debt:
1.  **Due**: The standard state of a new promise.
2.  **Extension Requested**: Debtor asks for more time (affects Reliability score).
3.  **Agreed**: Lender grants time (boosts Empathy score), freezing the "social cost" of delay.
4.  **Settled**: The loop is closed.

### The Reputation Engine
*   **Reliability Score**: Measures a user's punctuality and commitment as a borrower.
*   **Empathy Index**: Rewards lenders for flexibility and forgiveness.
*   **Synergy Score**: A dynamic metric of the financial trust between two specific users.
*   **VWAT (Volume-Weighted Average Time)**: A precision metric tracking how long it takes to settle debts relative to their size.

## Key Features

*   **Smart Expense Splitting**: Support for Equal, Exact Amount, and Percentage splits within groups.
*   **The Sybil Damper**: An algorithmic safeguard that prevents users from "farming" reputation through wash trading or excessive small forgiveness events.
*   **Group Dynamics**: Manage expenses within dedicated circles.
*   **Graph Simplification**: (Beta) Algorithmic reduction of debt cycles within groups to minimize total transaction volume.

## Architecture & Algorithms

### The "Why" - Service Layer Pattern
This project adopts a **Service Layer Architecture** combined with **Selectors** (inspired by GRASP patterns & Django Styleguide) to ensure scalability:
-   **Models**: Lean and focused on data structure.
-   **Service Layer (`services.py`)**: The "Heart" of the application. Encapsulates business logic (Transactions, Scoring) to keep views clean.
-   **Selectors (`selectors.py`)**: Dedicated functions for optimized data fetching.

### Graph Simplification Algorithm
To verify the "Debt Simplification" requirement, we implemented a **Min-Cash-Flow Algorithm** using a Greedy Strategy (O(N \log N)):
1.  **Net Balances**: Calculate credit/debit position for every user.
2.  **Partition**: Separate into Debtors and Creditors.
3.  **Greedy Match**: Pop max debtor and max creditor, settle minimum of `abs(debt)` and `credit`, repeat.


## Tech Stack

*   **Backend**: Django 6.0 (Python)
*   **Frontend**: HTMX + Django Templates
*   **Styling**: TailwindCSS
*   **Database**: SQLite (Dev) / PostgreSQL (Ready)
*   **Architecture**: Service-Selector Pattern (Separation of Business Logic and Data Access)

## Local Setup

1.  **Clone the repository**
    ```bash
    git clone https://github.com/prodigyhades/SquareOne.git
    cd CredResolve
    ```

2.  **Create virtual environment**
    ```bash
    python -m venv myenv
    source myenv/bin/activate  # On Windows: myenv\Scripts\activate
    ```

3.  **Install dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run Migrations**
    ```bash
    cd SquareOne
    python manage.py migrate
    ```

5.  **Start the Server**
    ```bash
    python manage.py runserver
    ```

Access the dashboard at `http://127.0.0.1:8000/`.

## Project Structure

*   `core/`: Main application logic.
    *   `models.py`: Database schema (User, Profile, Promise, Group).
    *   `services.py`: Business logic (Scoring, Transactions, Extensions).
    *   `selectors.py`: Optimized data fetching queries.
    *   `views.py`: HTTP handlers and HTMX partials.
*   `templates/`: HTML templates using Tailwind classes.

## License

Proprietary / Closed Source.
