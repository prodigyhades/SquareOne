# Algorithms & Mathematical Models

## 1. Debt Simplification Algorithm
To satisfy the requirement of minimizing transaction volume within a group, we implemented a **Min-Cash-Flow Algorithm** using a Greedy Strategy.

*   **Implementation**: `core.services.GraphService.simplify_debts`
*   **Time Complexity**: $O(N \log N)$ (due to Heap operations).

### The Logic (Step-by-Step)
1.  **Net Balance Calculation**: We iterate through all promises in the group to calculate the net position ($Balance = Credit - Debit$) for every user.
2.  **Partitioning**: Users are split into two Heaps (Priority Queues):
    *   **Debtors Coarse**: Users with negative balance (Max Heap by absolute value).
    *   **Creditors Coarse**: Users with positive balance (Max Heap).
3.  **Greedy Matching**:
    *   Extract the largest Debtor ($D$) and largest Creditor ($C$).
    *   Determine the transaction amount: $x = \min(|Balance_D|, Balance_C)$.
    *   Record a transaction $D \to C$ for amount $x$.
    *   Update balances:
        *   $Balance_D' = Balance_D + x$
        *   $Balance_C' = Balance_C - x$
    *   If a user's balance is not yet 0, push them back into the Heap.
4.  **Result**: This resolves the graph with the minimum number of edges required to satisfy the net flow.

---

## 2. Reputation & Reliability Scoring
Reputation in SquareOne isn't arbitrary; it's a calculated function of consistency.

### Reliability Score
*   **Initial Value**: 1000.0 (Perfect Score)
*   **Active Penalty Logic (ExtensionService)**:
    *   When an Extension is **Accepted**: `Reliability -= 10.0` (Flat Penalty).
    *   *Note*: A more complex decay formula `penalty * (days_overdue ^ 1.5)` is defined in `ScoringService` for future background tasks but is not currently triggered by the manual extension flow.

### Empathy Index
*   **Initial Value**: 50.0
*   **Reward Logic**:
    *   When **Accepting** an extension: `Empathy += 5.0`.
    *   When **Forgiving** debt: `Empathy += Impact * 0.1` (See Sybil Damper).
*   **Penalty Logic**:
    *   When **Rejecting** an extension: `Empathy -= 0.5`.

---

## 3. Synergy Score (Social Capital)
Synergy measures the specific financial trust between two users ($A \leftrightarrow B$).

*   **Range**: 0.0 to 100.0 (Default: 50.0).
*   **Formula (Extension Acceptance)**:
    $$Synergy_{new} = \min(100, Synergy_{old} + 2.0)$$
*   **Formula (Forgiveness)**:
    $$Synergy_{new} = \min(100, Synergy_{old} + SybilImpact)$$

### The Sybil Damper
To prevent users from "farming" synergy by repeatedly forgiving small amounts ($1), we apply a damping function.

$$Impact = (\log_{10}(Amount) \times 10) \times (0.5^{ForgivenessCount})$$

*   **Logarithmic Scale**: Forgiving $100 is 2x more valuable than $10 (not 10x).
*   **Exponential Decay**: The $k$-th forgiveness event is half as effective as the $(k-1)$-th. This effectively halts reputation farming after 3-4 spam transactions.

---

## 4. Financial Analytics (VWAT)
**Volume-Weighted Average Time (VWAT)** measures how efficiently a borrower clears debt, weighted by the principal amount.

### The Formula
$$VWAT = \frac{1}{N} \sum_{i=1}^{N} \left( \frac{TimeToSettle_i}{Amount_i} \right)$$
*(Note: Implementation is currently "Time Per Dollar" average, ensuring that taking a long time to pay back \$1 hurts more than taking a long time to pay back \$1000).*

---

## 5. Split Validation Math
We ensure strict financial conservation during Expense Creation (`SplitStrategy`).

### The "Penny Problem"
When splitting an amount into `EQUAL` parts (e.g., $100 / 3 = 33.333...$):
1.  **Base Share**: Calculated as `round(Total / Count, 2)` $\to 33.33$.
2.  **Remainder**: `Diff = Total - (Base \times Count)` $\to 100 - 99.99 = 0.01$.
3.  **Adjustment**: The first user in the list absorbs the remainder.
    *   User A: $33.34$
    *   User B: $33.33$
    *   User C: $33.33$
