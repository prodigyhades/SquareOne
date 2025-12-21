# Requirements Matrix & Feature Inventory

## 1. Mandatory Requirements (Assignment Compliance)

| Requirement | Implementation Status | Technical Details |
| :--- | :--- | :--- |
| **Create Groups** | ✅ Complete | `Group` model with ManyToMany relation to `User`. |
| **Add Shared Expenses** | ✅ Complete | `TransactionService.create_expense` handles creation + ledger entries. |
| **Equal Split** | ✅ Complete | `SplitStrategy` (EQUAL) automatically handles rounding remainders. |
| **Exact Split** | ✅ Complete | `SplitStrategy` (EXACT) validates sum matches total amount. |
| **Percentage Split** | ✅ Complete | `SplitStrategy` (PERCENT) validates sum equals 100%. |
| **Track Balances** | ✅ Complete | `selectors.get_net_balances` aggregates `LedgerEntry` sums in real-time. |
| **Settle Dues** | ✅ Complete | "Burn Down" strategy: A payment clears earliest `Promise` first. |
| **Simplify Balances** | ✅ Complete | `GraphService.simplify_group_debts` uses Min-Cash-Flow (Greedy Algorithm). |

---

## 2. Core Features (The SquareOne Standard)

| Feature | How It Works |
| :--- | :--- |
| **Promise Protocol** | State machine (`DUE` → `AGREED` → `SETTLED`) tracking the lifecycle of debt, not just the balance. |
| **Double-Entry Ledger** | Every financial action records a `debit_user`, `credit_user`, and `transaction_type` (Expense/Payment). |
| **Authentication** | Standard Django Auth with secure login/logout views. |
| **User Profiles** | Auto-created `Profile` stores Reputation Scores, linked 1-to-1 with `User`. |

---

## 3. Advanced & "Bonus" Features (The "Wow" Factor)

| Feature | Business Value | Implementation |
| :--- | :--- | :--- |
| **Synergy Score** | Quantifies "Social Trust" between two users, preventing global reputation handling from ignoring personal conflicts. | `Relationship` model stores pairwise score (`user_a`, `user_b`). |
| **Repayment Heatmap** | Behavioral reinforcement grid (GitHub-style) to gamify consistency. | `selectors.get_heatmap_data` aggregates payment frequency by date. |
| **Tiered Visibility** | Adjusts UI urgency based on financial health (Spiderman vs. Deadpool). | Template logic: `{% if net_balance < 0 %}text-red-500{% endif %}`. |
| **Integration Sockets** | "Future-Proofing" for Data Science and ML teams. | `RecoveryAdvisor` (Factory Pattern) and `DataMart` (Flattening Service). |
| **The Sybil Damper** | Prevents "Reputation Farming" via wash trading or fake forgiveness. | `ScoringService.calculate_sybil_damper`: `(log(amount) * 10) * (0.5 ^ count)`. |
| **Micro-Interactions** | Enhances perceived performance and delight. | Tailwind `group-hover` effects, `scale-125` on Heatmap hover, and HTMX `pulse`. |
| **Split Validation** | Prevents math errors before database write. | `SplitStrategy` raises `ValueError` if exact amounts don't sum or % != 100. |
| **Mobile Action Bar** | Fitts's Law compliance for mobile users (Thumb Zone). | Fixed bottom bar in `dashboard.html` that slides in when a user is selected. |
| **System Activity Log** | Increases transparency and trust by showing the "Paper Trail." | Sidebar feed powered by `get_recent_transactions`. |
| **Extension Negotiation** | Digitizes the awkward "Can I pay later?" conversation. | `ExtensionService` handles the Accept/Reject logic and Score penalties. |
