# Integration Architecture: "The Plug-n-Play Protocol"

## 1. Executive Summary

SquareOne is designed not merely as a standalone backend, but as a robust platform featuring **Architectural Sockets**. This design philosophy ensures seamless interoperability with cross-functional teams, specifically Data Science (DS) and Operations/Analytics.

By abstracting complex business logic behind stable interfaces and providing flattened data structures, SquareOne allows:
- **DS Teams** to plug in advanced inference models without altering core backend code.
- **Data Analysts** to consume "Analysis-Ready" datasets without wrestling with complex ORM relationships.

---

## 2. The AI/ML Socket: Recovery Advisor

The **Recovery Advisor** is the designated injection point for Machine Learning logic. Instead of hardcoding recovery strategies (e.g., when to call vs. when to send an email), the system delegates this decision to a dedicated strategy interface.

### The `RecoveryStrategy` Interface
Defined in `core.integrations.recovery_advisor`, this interface mandates a single contract:
```python
def get_recommendation(self, user_features: Dict[str, Any], amount: float) -> str:
    pass
```

### The `RuleBasedStub` (Current State)
Currently, the system uses a `RuleBasedStub` to mimic an intelligent inference endpoint. This allows frontend and business logic development to proceed in parallel with model training.

**Stub Logic:**
- **Field Visit (High Priority)**: If `Reliability < 300` AND `Amount > 5000`.
- **WhatsApp Reminder**: If `Reliability > 800`.
- **Automated Voice Call**: Default fallback.

### Future State: The Inference Pipeline
In production, this stub will be replaced by a proxy to an actual ML inference service (e.g., SageMaker or a dedicated Flask Microservice).

```mermaid
graph LR
    A[User Transaction Data] -->|Trigger| B[Recovery Service]
    B -->|Features ex: Reliability, Amount| C{RecoveryStrategy Interface}
    
    subgraph "The AI Socket"
    C -.->|Current| D[RuleBasedStub]
    C -.->|Future| E[XGBoost / Transformers Model]
    end
    
    D --> F[Recommendation]
    E --> F
    F -->|Result| G[Action: WhatsApp / Call / Visit]
```

---

## 3. The Data Analyst Socket: Data Mart

For ad-hoc analysis and BI reporting, interacting directly with the active transactional ecosystem (relational tables like `Promise`, `LedgerEntry`, `Relationship`) is inefficient and error-prone.

The **Data Mart** layer (implemented in `core.integrations.data_export`) solves this by "straightening" the graph into flat, tabular structures suitable for immediate consumption by tools like Pandas, Tableau, or PowerBI.

### Service: `get_user_risk_profile_flat`
This service aggregates a user's multi-dimensional financial behavior into a single JSON dictionary.

**Why Flatten?**
- **Performance**: Pre-calculates aggregates (Counts, Sums) so BI tools don't have to.
- **Portability**: JSON/CSV friendly structure ensures easy export.
- **Decoupling**: Analysts don't need to know the underlying schema changes, only this stable contract.

### Data Schema (Analyst View)

| Field Name | Type | Description | Source Logic |
| :--- | :--- | :--- | :--- |
| `user_id` | Integer | Unique identifier | `User.pk` |
| `current_reliability` | Float | Current Trust Score | `Profile.reliability_rating` |
| `avg_settlement_time_days` | Float | Speed of repayment | Avg of (`settled_at` - `due_date`) |
| `synergy_network_density` | Integer | Volume of high-trust connections | Count of `Relationship` where `score > 50` |
| `broken_promises_ratio` | Float (0.0 - 1.0) | Probability of default | `Overdue / Total Promises` |
| `generated_at` | ISO 8601 | Snapshot Timestamp | `timezone.now()` |
