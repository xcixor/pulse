## Period Pulse – System Design (Draft v0.1)

### 1. High-Level Components

1. Ingestion Workers (Twitter, Facebook)
2. Processing & NLP Pipeline
3. Database (PostgreSQL) + optional object storage for raw archives
4. API Backend (FastAPI)
5. Realtime Channel (WebSocket for alarms)
6. Frontend Dashboard (Next.js)
7. Scheduled Jobs (reports, model retrain)
8. Observability Stack (logs, metrics, tracing)

### 2. Initial Data Flow

Ingestion script → cleaning & inference → DB → API → Frontend.

Later add a queue (Redis/RabbitMQ) for decoupling and retry safety.

### 3. Preliminary Schema (early draft)

posts(id, platform, platform_post_id UNIQUE, created_at, author, raw_text, clean_text, language, county, location_confidence, sentiment, topic_id, topic_label, inserted_at)
topics(id, label, keywords, created_at)
alarms(id, post_id, rule_id, triggered_at, severity)
rules(id, name, expression, severity, enabled)
reports(id, week_start, week_end, storage_path, generated_at)

### 4. API v1 (planned)

GET /api/v1/health
GET /api/v1/sentiment_data
GET /api/v1/sentiment_by_location/{county}
GET /api/v1/trends
GET /api/v1/alarms
GET /api/v1/reports

Future: WebSocket /ws/alerts for push alarms.

### 5. NLP Roadmap

Phase 1: Simple logistic regression / fastText baseline.
Phase 2: Fine-tuned transformer (XLM-R / AfroXLM).
Topic modeling: keyword frequency → LDA/BERT topic → incremental clustering.

### 6. Alarms Engine Concept

Rule = boolean expression over (sentiment, keywords, county, topic_id).
On new post: evaluate rules → persist alarm → push over WebSocket.

### 7. Reporting

Weekly job aggregates sentiment trend, top +/- keywords, county summary, emerging topics. Export PDF + JSON snapshot.

### 8. Scaling Considerations

Add caching for aggregates (Redis). Partition large tables by month if needed. Background workers for heavy NLP.

### 9. Security / Privacy

Store only public data. Hash user identifiers if not needed. Add API keys / auth for admin operations.

### 10. Next Steps

1. Add SQLAlchemy models & Alembic migrations.
2. Implement pagination & filtering on sentiment endpoints.
3. Draft ingestion prototype with mock data.
4. Baseline sentiment model notebook.
5. Add WebSocket skeleton.

---

Living document; iterate as requirements evolve.
