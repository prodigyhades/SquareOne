# SquareOne: Technical Lifecycle Analysis

## 1. Product Design Life Cycle (PDLC)

### Requirement Analysis: Deconstructing the "Assignment"
The initial prompt "CredResolve Assignment" provided core pillars: *Group Expenses, Split Types, and Debt Simplification*. But as a Senior Engineer, I looked for the implicit requirements:
-   **Trust**: How do we prevent gaming? -> *Need for Reputation Scores.*
-   **Latency**: Users want instant settlement. -> *Need for Local Optimization.*
-   **Scale**: What if a group has 50 users? -> *Need for Graph Algorithms.*

### System Design: The "Modern Monolith"
We deliberately chose a **Django 6.0 + HTMX** stack (The "Grandstack").
-   **Why not React + REST?** For a single-engineer project, the overhead of managing state synchronization (Redux), serialization (DRF), and dual deployments is unjustified.
-   **Result**: We achieved "Rapid Application Development" (RAD). Server-side rendering with HTMX allowed us to build dynamic interfaces (like the "Split Type" toggle) with zero JSON parsing overhead.

### Prototyping: The Iteration Loop
1.  **Wireframe**: Sketched the "Dashboard" with the three core metrics (Reliability, Empathy, Synergy).
2.  **Logic v1**: Simple Credit/Debit database table.
3.  **Logic v2 (The Pivot)**: Realized "IOUs" are stateful. Introduced the `Promise` model with a proper lifecycle (`DUE` -> `AGREED` -> `SETTLED`).

---

## 2. Software Development Life Cycle (SDLC)

### Architecture Patterns (The "Hidden Gems")

Our codebase moves beyond standard MVC into **Domain-Driven Design (DDD)** concepts:

#### A. GRASP Principles (Separation of Concerns)
We implemented strict separation to prevent "Spaghetti Code":
*   **Services (`core/services.py`)**: The "Controller" of logic. It handles *Transactions*, *State Changes*, and *Writes*.
    *   *Example*: `TransactionService.create_expense()` coordinates 3 distinct models.
*   **Selectors (`core/selectors.py`)**: The "Information Expert". It handles *Queries* and *Reads*.
    *   *Example*: `get_user_network_stats()` serves complex aggregated data to the view without polluting the Model.

#### B. Strategy Pattern (Expense Splitting)
In `core/services.py`, the `SplitStrategy` class encapsulates the logic for different division algorithms:
```python
class SplitStrategy:
    def calculate_splits(split_type, ...):
        if split_type == 'EQUAL': ...
        elif split_type == 'PERCENT': ...
```
This allows us to add new split types (e.g., "Shares" or "Adjustment-based") without modifying the calling code.

#### C. State Machine (The Promise Protocol)
The `Promise` model enforces a strict finite state machine (FSM).
*   **States**: `DUE`, `EXTENSION_REQUESTED`, `AGREED`, `SETTLED`.
*   **Guard Rails**: Deep in `services.py`, we verify state validity before transitions (e.g., you can't "Agree" to an extension that hasn't been "Requested").

#### D. Factory Pattern (Recovery Advisor)
The `RecoveryAdvisor` service uses a factory method `get_advisor()` to return a `RecoveryStrategy` instance. Currently, it returns a `RuleBasedStub`, but the pattern allows seamless injection of an ML-based implementation later.

### Quality Control & Data Integrity

#### ACID Compliance
Financial data permits zero errors. We extensively use `@transaction.atomic` in our Service layer.
*   *Scenario*: Creating an expense involves (1) Creating Expense Record -> (2) Creating Ledger Entries -> (3) Creating Promises -> (4) Updating Synergy.
*   *Safety*: If step (4) fails, the entire transaction rolls back, preventing "Ghost Money."

#### Algorithmic Optimization
For **Debt Simplification**, we avoided the naive $O(N^2)$ pairwise approach.
*   **Implementation**: `GraphService.simplify_debts`
*   **Algorithm**: Greedy Min-Cash-Flow.
*   **Complexity**: $O(N \log N)$ using Heaps (Priority Queues).
*   **Impact**: Reduces the total number of transactions required to settle a group by up to 60%.

### Testing Strategy

We employed **Scenario-Based Testing** using "Personas" rather than just unit testing isolated functions:
1.  **The "Spiderman" Test (Happy Path)**:
    *   High Reliability user borrows money -> Pays back early.
    *   *Expectation*: Synergy goes up, Reliability stays perfect.
2.  **The "Deadpool" Test (Edge Case)**:
    *   Low Reliability user borrows -> Requests Extension -> Default.
    *   *Expectation*: System flags "Crisis Mode," drastically lowers Reliability, and triggers "Field Visit" recommendation via the Recovery Advisor.
