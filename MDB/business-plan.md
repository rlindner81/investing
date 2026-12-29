# MongoDB, Inc. (NASDAQ: MDB) — Business Plan

## Company Overview

MongoDB, Inc. is a leading developer data platform company whose core product is MongoDB, a general-purpose, document-oriented database designed for modern, cloud-native, and AI-powered applications. Unlike legacy relational (SQL) databases that store data in rigid tables and rows, MongoDB stores data in flexible JSON-like documents (BSON) that map naturally to how developers write code. Over the past decade, MongoDB has evolved from a single NoSQL database into a unified "intelligent data platform" spanning operational data, full-text search, vector search, stream processing, AI embedding/reranking models (via Voyage AI), and real-time analytics (via its November 2026 acquisition of Firebolt).

- **Founded:** 2007 (as 10gen by Dwight Merriman, Eliot Horowitz, and Kevin Ryan); renamed MongoDB, Inc. in 2013
- **IPO:** October 19, 2017 (NASDAQ: MDB), priced at \$24/share
- **Headquarters:** New York, New York
- **FY End:** January 31 (non-calendar; FY2027 runs February 1, 2026 – January 31, 2027)
- **FY2026 Revenue:** \$2,463.8M (+22.8% YoY); FY2027 Guidance: \$3,055M–\$3,060M (+\~24% YoY)

---

## Revenue Model

MongoDB generates \~97% of its revenue from software subscriptions, with the remaining \~3% coming from professional services (consulting, training, and application modernization engagements, operated roughly at break-even or slight gross loss to drive platform adoption).

**Subscription Revenue (\~97% of total revenue):**
- **MongoDB Atlas (Cloud DBaaS — >70% of total revenue):** Fully managed, multi-cloud database-as-a-service running on AWS, Google Cloud, and Microsoft Azure. Priced on a consumption basis (compute, storage, data transfer, backup, search, vector search, and stream processing), with enterprise customers often committing to annual or multi-year spend tiers. Atlas grew 29% YoY in FY2026 and maintained 29% YoY growth in Q3 FY2027.
- **Enterprise Advanced (EA) & Other (\~25–28% of total revenue):** Self-managed commercial database software deployed on-premises, in private clouds, or in hybrid environments, sold primarily via annual or multi-year term licenses (with upfront license revenue recognition under ASC 606 causing some quarterly lumpiness). Grew 10% YoY in Q3 FY2027 as enterprises embraced MongoDB's "Run Anywhere" strategy.

**Services Revenue (\~3% of total revenue):**
- Consulting, architecture reviews, training, and legacy-to-MongoDB migration services (increasingly augmented by the Application Modernization Platform, or AMP).

---

## Product Portfolio

### MongoDB Core Database & MongoDB 9.0
- Document-oriented operational database supporting ACID transactions, horizontal scaling (sharding), high availability, and Queryable Encryption.
- **MongoDB 9.0 (GA in Q3 FY2027):** Built for production AI workloads, delivering up to 2x higher throughput on large instances, up to 35% faster find-one queries, up to 30% faster updates vs. 8.0, expanded Queryable Encryption, and Intelligent Workload Management.

### MongoDB Atlas (Flagship Cloud Platform)
- Fully managed database service available across 115+ regions on AWS, Azure, and GCP, enabling multi-cloud deployments without hyperscaler lock-in.
- **Atlas Infinite (Public Preview, Q3 FY2027):** Major architectural overhaul separating compute from storage so each scales independently with pure consumption pricing — specifically designed for spiky, unpredictable agentic AI workloads.
- **Atlas Search & Vector Search:** Native Lucene-based full-text search and vector similarity search integrated directly into the operational database, eliminating the need to bolt on standalone vector databases (e.g., Pinecone) or separate search engines (e.g., Elasticsearch).
- **Atlas Stream Processing:** Real-time event and streaming data processing directly within Atlas.
- **Atlas Agent Engine (Public Preview, Q3 FY2027):** Unified execution, memory, and governance layer for production AI agents, built on open standards (MCP, A2A) with built-in Voyage AI memory/retrieval and identity-linked audit logging.
- **Atlas for Government:** Achieved FedRAMP High authorization in Q3 FY2027, unlocking sensitive federal, law enforcement, healthcare, and financial workloads.

### Voyage AI & Firebolt (Strategic Acquisitions)
- **Voyage AI (acquired FY2026):** Industry-leading embedding and reranking models (including the Voyage 4 series) integrated natively into MongoDB Atlas and Community Vector Search to improve retrieval accuracy and reduce LLM hallucinations without moving data.
- **Firebolt (acquired November 2026 for \~\$164M net cash):** High-performance, low-latency, high-concurrency real-time analytics engine. Runs alongside the operational MongoDB database and stays automatically in sync, letting customers run real-time analytics on live operational data without building ETL pipelines.

### Community Edition & Developer Ecosystem
- Free, source-available (SSPL-licensed) Community Server downloaded hundreds of millions of times, serving as MongoDB's primary top-of-funnel developer acquisition engine.

---

## Technology & Competitive Position

### Developer Mindshare & Document Model
- MongoDB is the de facto standard document database, used by millions of developers and over 70,000 customers globally, including approximately 75% of the Fortune 100.
- The flexible document model naturally accommodates unstructured, semi-structured, and rapidly evolving schemas — a structural advantage for modern microservices and AI/agentic applications (memory, tool state, context, embeddings, and operational data in one store).

### Multi-Cloud Independence ("Run Anywhere")
- Unlike hyperscaler-native databases (AWS DynamoDB/DocumentDB, Azure Cosmos DB, Google Cloud Firestore/Spanner), MongoDB runs identically across AWS, Azure, GCP, and on-premises environments. Large enterprises value this portability for regulatory compliance, vendor-negotiation leverage, and hybrid-cloud architectures.

### Unified Platform Consolidation
- Combining operational data, full-text search, vector search, embeddings/reranking (Voyage AI), stream processing, and real-time analytics (Firebolt) lets customers replace fragmented point-solution stacks with a single data layer.

### Competitive Landscape
- **Relational incumbents & Postgres ecosystem:** PostgreSQL (including cloud-managed RDS, Aurora, AlloyDB, Neon, Supabase) is MongoDB's most formidable day-to-day competitor for new workloads, bolstered by extensions like `pgvector`. Legacy incumbents include Oracle, Microsoft SQL Server, and IBM Db2 (primary targets for MongoDB's modernization/migration push).
- **Hyperscaler NoSQL services:** AWS DynamoDB, AWS DocumentDB (MongoDB-API compatible), Azure Cosmos DB.
- **AI / Analytics / Search specialists:** Snowflake, Databricks, Elastic, Pinecone, Redis, and ClickHouse compete on adjacent search, vector, caching, and real-time analytics workloads.

---

## Markets & Go-to-Market

- **Self-Serve / Developer-Led Funnel:** Developers start on Community Edition or Atlas free tier and expand organically into paid Atlas usage.
- **Enterprise Direct Sales:** Field sales organization (revamped in FY2027 under new CRO Ryan Mac Ban and Chief Customer Officer Erica Volini) targeting Fortune 500 and Global 2000 enterprises with multi-year Atlas commitments and EA deployments.
- **Hyperscaler & Partner Ecosystem:** Deep co-selling partnerships with AWS (named AWS Global Technology Partner of the Year in FY2026), Microsoft Azure, and Google Cloud; growing GSI and AI-tooling partnerships (e.g., Cognition's Devin integrated with MongoDB AMP for legacy app modernization).
- **Public Sector:** FedRAMP High authorization opens a largely untapped U.S. federal and regulated-industry TAM.

---

## Growth Strategy

1. **Drive Atlas consumption growth:** Expand existing enterprise workloads and capture new cloud-native workloads through multi-cloud adoption, Atlas Infinite's decoupled compute/storage architecture, and workload consolidation (Search, Vector Search, Stream Processing).
2. **Win the AI / Agentic Data Layer:** Position MongoDB + Voyage AI + Atlas Agent Engine + Firebolt as the unified operational, memory, retrieval, and real-time analytics layer for production AI agents.
3. **Accelerate Legacy Modernization:** Use AI-assisted tooling (AMP + Cognition's Devin) to lower the cost and risk of migrating mission-critical legacy relational applications off Oracle, SQL Server, and mainframes onto MongoDB.
4. **Enterprise & Public Sector Expansion:** Scale partner-led enterprise GTM and leverage FedRAMP High authorization to penetrate federal and highly regulated verticals.
5. **Profitable Growth & Capital Return:** Sustain Rule-of-40+ financial performance (20%+ revenue growth with expanding non-GAAP operating margins and strong free cash flow) while offsetting SBC dilution through an expanded \$2.0B share repurchase authorization.

---

## Key Risks

### Competition from PostgreSQL and Hyperscalers
- PostgreSQL (backed by hyperscalers and AI-native startups like Supabase/Neon) has surged in developer mindshare and covers JSONB + `pgvector` use cases at lower cost for many workloads.
- Hyperscalers both partner with and compete against MongoDB (e.g., AWS DocumentDB, Azure Cosmos DB), creating ongoing channel and margin tension.

### Consumption Model Volatility
- Atlas is consumption-based, meaning customer cloud-optimization cycles or macro IT budget tightening directly and immediately slow usage growth (as seen in FY2025 when MDB cut FY2025 guidance in Q1 before recovering).

### Leadership Transition & GTM Execution
- MongoDB experienced significant C-suite turnover in 2025–2026: longtime CEO Dev Ittycheria stepped down in November 2025, successor CJ Desai abruptly resigned in September 2026 to join Meta, and Ittycheria returned as Interim CEO while the Board searches for a permanent replacement. Simultaneously, the company replaced its President of Field Operations and CRO in early FY2027. Any disruption in executive alignment or enterprise sales execution is a material risk.

### Stock-Based Compensation & GAAP Profitability
- SBC remains substantial (\~\$550M in FY2026, \~\$405M in 9M FY2027, or \~18% of revenue). While MongoDB achieved four consecutive quarters of GAAP net income profitability through Q3 FY2027 and has ramped share buybacks, true FCF after SBC remains negative or near break-even.

### AI Monetization Timing
- While AI workloads, Voyage AI, Atlas Agent Engine, and Firebolt strengthen MongoDB's strategic positioning, enterprise production AI adoption is still early and could take longer than expected to materially move the needle on a \$3B+ revenue base.

---

## Financial Snapshot (FY2026 & 9M FY2027)

| Metric | FY2026 | FY2025 | YoY Change | 9M FY2027 |
|---|---|---|---|---|
| Total Revenue | \$2,463.8M | \$2,006.4M | +22.8% | \$2,241.1M (+26.7% YoY) |
| Subscription Revenue | \$2,386.0M | \$1,943.9M | +22.7% | \$2,171.0M (+26.7% YoY) |
| Gross Profit (GAAP) | \$1,767.7M (71.7%) | \$1,471.1M (73.3%) | +20.2% | \$1,632.8M (72.9%) |
| Operating Income / (Loss) (GAAP) | \$(137.0)M | \$(216.1)M | Improving | \$37.7M (profitable) |
| Net Income / (Loss) (GAAP) | \$(71.2)M | \$(129.1)M | Improving | \$106.3M (profitable) |
| Operating Cash Flow | \$505.1M | \$150.2M | +236.3% | \$517.2M |
| Free Cash Flow (Company def.) | \$492.6M | \$114.5M | +330.4% | \$504.4M |
| Stock-Based Compensation | \$550.5M | \$493.9M | +11.4% | \$404.7M |
| Cash & Short-Term Investments | \$2,387.2M | \$2,336.6M | +2.2% | \$2,384.3M |
| Total Debt | \$0 | \$0 | Debt-free | \$0 |
| RPO (at period end) | — | — | — | \$1,539.4M (+55% YoY) |
| Share Repurchase Authorization | \$1.0B | — | Expanded to \$2.0B in Q3 FY27 | \~\$1.27B remaining |
