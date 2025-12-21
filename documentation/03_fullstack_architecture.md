# SquareOne: Fullstack Architecture Report

## 1. The Data Layer (PostgreSQL)

### Schema Design
The relational schema focuses on "Social Financial Objects" rather than just raw transactions.
*   **User & Profile**: Standard Django User extended by a 1-to-1 `Profile` model (auto-created via Signals) to store Reputation Scores (`reliability_rating`, `empathy_index`).
*   **Relationship**: A specialized pairwise model (`user_a`, `user_b`) storing the `synergy_score`. It enforces uniqueness via `unique_together = ('user_a', 'user_b')`.
*   **Promise**: The core state machine entity (`DUE` -> `SETTLED`). It tracks the *lifecycle* of a debt.
*   **Expense & Ledger**: The financial record.

### The "Double-Entry" Ledger
We implemented a strict double-entry system in the `LedgerEntry` model to ensure auditability.
*   **Implementation**: Every movement of money is recorded as a row with a `debit_user` and `credit_user`.
*   **Redundancy**: While `Expense` stores the "intent", `LedgerEntry` stores the "effect". This allows us to reconstruct balances even if the `Expense` definition changes.

---

## 2. The Logic Layer (Django Backend)

### Service Layer (The "Write" Path)
Located in `core/services.py`, this layer acts as the gatekeeper for data mutations.
*   **Atomic Transactions**: We decorate methods like `TransactionService.create_expense` with `@transaction.atomic`. This ensures that if the *Promise creation* fails, the *Ledger Entry* is rolled back, preserving data integrity.
*   **Split Math**: The `SplitStrategy` class handles the division logic (Equal/Percentage) before any database write occurs.

### Selectors (The "Read" Path)
Located in `core/selectors.py`, this layer optimizes data fetching.
*   **Aggregation**: We heavily use `annotate(total=Sum('amount'))` in `get_net_balances` to offload math to the database, preventing Python-side loops over thousands of transactions.

### Signals
We use `core/signals.py` to decouple User creation from Profile initialization.
*   **Hook**: `@receiver(post_save, sender=User)` ensures that every new user immediately gets a `Profile` with default scores (Reliability: 1000).

### Middleware
We utilize `django_htmx.middleware.HtmxMiddleware` in `settings.py`.
*   **Purpose**: It detects the `HX-Request` header, allowing our Views to return partial HTML snippets (e.g., just the updated "Net Position" card) instead of a full page render during interactions.

---

## 3. The Presentation Layer (HTMX & Tailwind)

### Philosophy: Server-Driven UI
We moved state management from the Client (React) to the Server (Django). The frontend is "dumb"; it just swaps HTML.

### Key Components

#### The "Bento Grid"
The Dashboard (`dashboard.html`) uses a CSS Grid system inspired by bento box layouts:
```html
<div class="grid grid-cols-12 gap-4">
    <!-- HUD: Global Actions -->
    <div class="col-span-12 md:col-span-3">...</div>
    <!-- Financial Stat Card -->
    <div class="col-span-12 md:col-span-5">...</div>
     <!-- Heatmap -->
    <div class="col-span-12 md:col-span-4">...</div>
</div>
```
This ensures a responsive, density-rich layout that adapts to mobile (`col-span-12`) vs desktop.

#### Dynamic Interactions (HTMX)
*   **Non-Blocking Forms**: The "New Expense" modal uses `hx-post="{url}" hx-swap="none"`. This submits the data without refreshing, and we use the `hx-on::after-request` event to reload the page only on success.
*   **Action Bar**: The "Settle Up" bottom sheet uses `hx-target="#dashboard-container"` to refresh the main view content after a payment is made.

#### Visual Logic (Tiered Visibility)
We use Django Template Language (DTL) to implement the "Spiderman vs. Deadpool" UI logic directly in HTML:
```django
<div class="{% if net_balance >= 0 %}text-emerald-600{% else %}text-red-600{% endif %}">
    {{ net_balance }}
</div>
```
This conditional formatting provides immediate visual feedback on the user's financial health.
