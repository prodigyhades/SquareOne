# Official Demo Video: Script & Cheat Sheet

## Part 1: Sample Data Cheat Sheet

**Print this out or keep it on a second monitor.**

### 1. The Protagonist (YOU create this manually)
*   **Name:** Antman (Scott Lang)
*   **Email:** `scott@avengers.com`
*   **Password:** `Avengers@2025!`

### 2. The Supporting Cast (Created by `seed_data`)
*   **Spiderman (Peter Parker):** Reliability 950 (High Trust / "Growth" UI).
    *   *Role:* The reliable friend you pay back.
*   **Deadpool (Wade Wilson):** Reliability 200 (Low Trust / "Crisis" UI).
    *   *Role:* The risky friend who owes everyone.
*   **Hawkeye (Clint Barton):** Reliability 500 (Neutral).
    *   *Role:* Filler for group logic.

### 3. Groups
*   **"Infinity War":** Spiderman, Hawkeye. (*Excludes Antman*).
*   **"Endgame":** Spiderman, Hawkeye, Deadpool. (*You will create this or join it*).

### 4. Demo Flow Transactions
*   **Scenario A:** You (Antman) buy "Quantum Tunnel Parts" for the "Endgame" group.
    *   **Cost:** $300.
    *   **Split:** Percentage (You: 0%, Spiderman: 50%, Deadpool: 50%).
    *   **Goal:** Show that Deadpool now owes you $150.
*   **Scenario B:** Spiderman requests an extension on a $15 debt to you.
    *   **Action:** You Approve it.
    *   **Result:** Synergy Score increases.

---

## Part 2: The Script

**Constraint Checklist & Confidence Score:**
1. Sample Data? Yes.
2. Users/Groups? Yes.
3. Scenarios? Yes.
4. Tone? Energetic/Humble.
5. Sybil Attack mentioned? Yes.
6. Integration Architecture mentioned? Yes.

Confidence Score: 5/5

---

### Scene 1: The Intro & The Story
*(Camera: Face Cam / High-quality Webcam)*

"Hi, I'm Venkatesh.

Most expense splitting apps are just glorified calculators. They tell you *who* owes *what*. But they miss the human element. They don't capture the awkwardness of asking for money back, or the trust you build when someone pays on time.

I wanted to build a **'Trust Engine'**.

I started with a simple question: How do you design a system for both 'Spiderman' (the guy who always pays back) and 'Deadpool' (the guy who... forgets)?

That problem led me to build **SquareOne**. It's a relationship-first finance platform built on **Django 6 and HTMX**. I chose this 'Modern Monolith' stack because it gave me development speed without sacrificing the power of a robust Python backend."

### Scene 2: The Blueprint (Documentation)
*(Screen Share: VS Code -> `documentation/` folder)*

"Good engineering starts with documentation, not code. Let me show you how I architected this.

*(Open: `00_integration_architecture.md`)*

I know I'm not working in a silo. I built SquareOne to be **Team-Ready** from Day 1.
Here, you can see the **'Recovery Advisor'**. It's an AI Socket I designed so the Data Science team can plug in their inference models later without breaking my backend.
And here is the **'Data Mart'**. It flattens our complex graph data into JSON structures so the Analytics team can pull reports without fighting my ORM.

*(Open: `05_algorithms_and_math.md`)*

And for the math nerds—like me—I implemented a **Min-Cash-Flow Algorithm** that runs in $O(N \log N)$ to simplify group debts, and a **VWAT (Volume Weighted Average Time)** formula to track repayment speed.

And because I followed **12-Factor App methodology**, moving this to Production is seamless. I just swap the `DATABASE_URL` environment variable to point to PostgreSQL and spin up a Gunicorn worker. No code changes required."

### Scene 3: The Setup (Live Coding)
*(Screen Share: Terminal)*

"Okay, let's get the system running. I've written a custom management command to seed our simulation."

*(Run: `python manage.py seed_data`)*
*(Output: "Created Spiderman... Created Deadpool... Seeding Trust Scores... Done.")*

*(Action: Switch to Browser -> Django Admin)*
"I use the **Django Admin** as my control center.
*(Show the panel headers: Core, Auth, etc)*
You can see the `Core` app models here: `Promises`, `Profiles`, `Relationships`. It gives me a quick way to sanity check the simulation state without writing SQL. You can see Spiderman and Deadpool are created, but *I* am not in the system yet."

*(Action: Switch to VS Code -> Database/SQLite Viewer)*
"Let's look under the hood. I'm using SQLite for this local demo.
*(Show Table List: `auth_user`, `core_promise`, `core_relationship`)*
Here is the schema in action.
*   **`core_promise`**: Links `borrower_id` and `proposer_id` to `auth_user`.
*   **`core_relationship`**: This is where the Graph Logic lives. It takes the 'Friend Request' concept and turns it into a 'Financial Trust Link'.
This proved to be efficient for the $O(N \log N)$ graph simplification I mentioned earlier."

### Scene 4: The Mandatory Features
*(Screen Share: Browser -> Sign Up Page)*

"Let's sign up as **Antman**."
*(Type: Scott Lang / scott@avengers.com / Avengers@2025!)*
*(Click: Sign Up)*

"So, I'm entering the 'Endgame'. Let's create that group."
*(Action: Create Group "Endgame". Add Spiderman, Deadpool, Hawkeye.)*

"Now, let's say I bought parts for the Quantum Tunnel. Cost: $300."
*(Action: Add Expense. Description: "Quantum Tunnel Parts". Amount: 300.)*
*(Action: Split by **Percentage**. Antman: 0%, Spiderman: 50%, Deadpool: 50%.)*

"SquareOne creates the `Promise` objects in the background. If I go to the dashboard, I can see the **Simplify Debts** graph has already reduced the edges."
*(Action: Settle a small due if available, or just point to the 'Settle' button).*

"Calculators do this. But here is where SquareOne gets interesting."

### Scene 5: The "SquareOne" Specials (USP)
*(Action: Navigate to 'My Promises' or Dashboard)*

**1. The Promise Protocol**
"Real life happens. Sometimes you can't pay. Instead of just leaving a debt 'Unpaid', SquareOne has a **Promise Protocol**.
I can 'Request Extension'. It triggers a State Machine transition from `DUE` to `AGREED`. It turns a financial failure into a communication success."

**2. Critical Thinking: Sybil Attack Defense**
"But here's the security risk. I realized users could 'farm' their reputation by borrowing $1 from a friend and paying it back 100 times to look reliable.
To stop this **Sybil Attack**, I implemented a **Logarithmic Decay** function. The system detects wash-trading patterns and applies a 'Sybil Damper', so spam transactions provide zero Trust Score lift."

**3. Synergy Score**
*(Action: Point to Sidebar or User Profile)*
"Trust isn't global. It's pairwise. See this **Synergy Score**? It measures specifically how much *Spiderman* trusts *Me*. It's a directed graph metric, not just a database column."

*(Optional - Show Code: Open `core/templates/core/synergy_list.html`)*
"If you peek at the code here, you might see a red error tag on the style attribute. Don't worry—that's just the VS Code CSS linter getting confused by the Django variable syntax. Real engineers know which errors to fix and which ones are just noise."

**4. Tiered Visibility**
*(Action: Log out Antman. Log in Deadpool (Avengers@2025!))*
"Now, look at the difference. I'm logged in as **Deadpool**—our risky borrower."
*(Show red/shaky UI or different color theme)*
"The interface itself changes. It's 'Crisis Mode'. The system pushes me to settle debts.
Compare that to Spiderman..."
*(Quickly switch to Spiderman)*
"...who sees 'Growth Mode'. The app adapts to the user's behavior."

*(Action: Click 'Debug Analytics' footer link)*
"And finally, for the Data Team, here's that raw JSON feed I promised earlier."

### Scene 6: Conclusion
"SquareOne is ACID-compliant, auditable, and focuses on the human side of finance.
I'm Venkatesh. Thanks for watching."

---

## Optional: Technical Deep Dive Modules (Use if you need more time)

**A. The Sybil Damper Logic (Code Walkthrough)**
*(Action: Open `core/services.py`)*
"Let me show you the actual math behind that Sybil Defense.
*(Scroll to `ScoringService.calculate_sybil_damper`)*
You can see here: `math.log10(amount) * (0.5 ** forgiveness_count)`.
This single line of code is what prevents the gaming of the simulation."

**B. The AI Socket (Architecture)**
*(Action: Open `core/integrations/recovery_advisor.py`)*
"And about that AI Socket.
*(Show `ReactionStrategy` Interface)*
I defined this abstract base class so I could support Strategy Patterns. Right now, it runs a Rule-Based heuristic, but plugging in a TensorFlow model later is literally a one-line change in `settings.py`."
