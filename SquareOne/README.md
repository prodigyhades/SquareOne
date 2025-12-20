# SquareOne - Design Assignment Submission

## 1. Architecture: The "Why"
This project adopts a **Service Layer Architecture** combined with **Selectors** (inspired by GRASP patterns & Django Styleguide) to ensure scalability, testability, and clear separation of concerns.

- **Models (`models.py`)**: Lean and focused on data structure and relationships. They do not contain complex business logic.
- **Service Layer (`services.py`)**: The "Heart" of the application. All business logic—Transaction creation, Debt Simplification, Promise Lifecycle management, and Scoring algorithms—resides here. This ensures that logic is reusable across Views, APIs, and Tasks.
- **Selectors (`selectors.py` - implied)**: Dedicated functions to fetch and aggregate data (e.g., Net Balances, Active Promises), keeping Views clean and avoiding "Fat Models".
- **Views**: Acts as the interface layer, delegating logic to Services and data fetching to Selectors.

## 2. The Algorithm: Graph Simplification
To satisfy the requirement *"Balances should be simplified"*, we implemented a **Min-Cash-Flow Algorithm** using a Greedy Strategy.

- **Complexity**: $O(N \log N)$ due to heap operations.
- **Mechanism**:
    1.  **Net Balances**: Calculate the net position (Credit - Debit) for every user in the group.
    2.  **Partition**: Separate users into **Debtors** (Negative Balance) and **Creditors** (Positive Balance).
    3.  **Greedy Match**:
        - Pop the max debtor and max creditor.
        - The debtor pays the creditor the minimum of `abs(debt)` and `credit`.
        - Adjust remaining balances and push back to heaps if not settled.
    4.  **Repeat** until all balances are settled.
- **Result**: This minimizes the number of transactions required to settle the group debts, bypassing intermediate transfers (e.g., A -> B -> C becomes A -> C).

## 3. Setup Instructions

### Prerequisites
- Python 3.8+
- Django 4.0+

### Installation
1.  **Clone the repository**:
    ```bash
    git clone <repository_url>
    cd SquareOne
    ```
2.  **Create and activate virtual environment**:
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Linux/Mac
    source venv/bin/activate
    ```
3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
4.  **Database Migration**:
    ```bash
    python manage.py migrate
    ```
5.  **Run Server**:
    ```bash
    python manage.py runserver
    ```

## 4. Features Checklist (Assignment Compliance)

- **Groups & Expenses**:
    - [x] Create Groups and add members.
    - [x] Add Expenses with **Equal**, **Exact**, and **Percentage** splits.
    - [x] Validations ensure splits sum correctly (100% or Total Amount).
    
- **Debt Simplification**:
    - [x] Automatic "Graph Simplification" trigger upon expense creation (`GraphService`).
    - [x] "Burn Down" strategy for payments (Oldest promises settled first).
    
- **Promise Protocol**:
    - [x] State Machine: `DUE` -> `EXTENSION_REQUESTED` -> `AGREED` -> `SETTLED`.
    - [x] Penalties for extensions (Reliability/Empathy score impact).
    
- **Scoring Engine**:
    - [x] **Reliability**: Tracks borrower trustworthiness.
    - [x] **Empathy**: Tracks lender flexibility.
    - [x] **Synergy**: Tracks relationship health.
    - [x] **Sybil Damper**: Diminishing returns on repeated forgiveness to prevent gaming.
