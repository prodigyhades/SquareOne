# The SquareOne Journey: From Calculator to Social Engine

## 1. The Spark: It’s Not About the Money
It started with a frustrating realization while staring at a generic expense-splitting app. I saw numbers, "You owe Rs15," "Bob owes Rs50." But the numbers felt sterile. They didn't capture the *tension* of asking a friend for money back, or the *relief* when a reliable friend says, "I got you."

Standard apps are just calculators. I wanted to build something that modeled the **social pressure** of debt.

That’s where the **Promise Protocol** was born. I didn't want a simple boolean `is_paid` flag. I wanted a state machine that mirrored human negotiation: "Can I have more time?" (Extension Request), "Sure, no problem," (Agreed), or the silent tension of a due date passing (Overdue). SquareOne isn't just tracking currency; it's tracking *commitments*.

## 2. The "Deadpool" Problem
As I started designing the user experience, I hit a snag. How do you design an interface for two completely different types of people?
1.   **The "Spiderman"**: Responsible, trusted, friendly neighborhood borrower.
2.  **The "Deadpool"**: Chaotic, unreliable, maybe a bit dangerous to lend to.

If I gave them the same UI, the system would feel fake. A highly reliable user doesn't need to be nagged. A risky user needs guardrails.

I implemented **Tiered Visibility**.
-   **High Trust Users (Spiderman)** see a "Growth" interface: clean lines, blue/green accents, valid stats.
-   **Low Trust Users (Deadpool)** see a "Crisis" interface: red accents, shaking effects on overdue items, and prominent "Resolve Now" buttons.

It wasn't just aesthetic; it was functional psychology. The app changes its "personality" based on *your* behavior.

## 3. The Engineering Pivot: Breaking `models.py`
Early on, I fell into the classic Django trap: Fat Models. My `User` model was exploding with methods like `calculate_score()`, `check_overdue()`, `update_synergy()`. It was a mess.

I hit the brakes and refactored everything into a **Service Layer** architecture (Domain-Driven Design).
-   **Services** (`services.py`) handle the *verbs*: `create_promise`, `settle_debt`, `calculate_reliability`.
-   **Selectors** (`selectors.py`) handle the *queries*: `get_active_debts`, `get_dashboard_stats`.

### The Synergy Breakthrough
The biggest technical "Aha!" moment came with the **Synergy Score**.
I initially thought Trust was a single global number (like a credit score). But I realized: *I might trust Bob with Rs100, but I wouldn't trust Alice with Rs10.* Trust is **pairwise**.

I had to re-architect the scoring engine to track relationships (`User A <-> User B`) independently of global reputation. This added complexity—graph queries are harder than table lookups—but it made the system feel *real*.

## 4. Reflection
Building SquareOne taught me that engineering isn't just about efficient database queries (though the Graph Simplification algorithm was fun to write). It's about designing systems that acknowledge human nature.

Code defines the rules, but the users define the culture. By encoding "empathy" and "reliability" as first-class citizens in the database, I built a system that doesn't just count money—it encourages better behavior.
