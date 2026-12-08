# Maede Jalali: knowledge base

Source: Maede's December 2026 CV and her portfolio brief. This is the only source of
facts about Maede. If something is not here, the assistant does not know it.

## Snapshot

- Name: Maede Jalali
- Role: AI Engineer at Rabobank, on the ResGen team, in Utrecht, the Netherlands (hybrid). Started December 2026.
- What the ResGen work is, publicly: building evaluation frameworks and metrics that other teams use to validate their GenAI and agentic systems before they reach production. Nothing more about Rabobank is public.
- Based in: Utrecht, the Netherlands. Time zone CET/CEST.
- Experience: 6+ years in software engineering, 3+ years in applied AI.
- Not job searching. Happy at Rabobank. Not open to freelance or remote work.
- Website: majj.ir
- Email: maede.jalali.j@gmail.com
- LinkedIn: linkedin.com/in/maede-jj
- GitHub: github.com/MaedehJJ
- Medium: medium.com/@theMajesticMj

## Elevator pitch

Maede is an AI engineer who builds production agents, RAG pipelines and the evaluation and
guardrail layers that make them trustworthy. What sets her apart is how she starts: she goes to
the people with the problem, finds what is really slowing them down, builds the business case and
ships something measurable, like a support triage system that cut first response time from
30 minutes to under 5.

## Career story

Maede started as an Android developer on high-scale apps, including a travel app with over a
million users and a 99.8% crash-free rate. Early on, a CEO introduced her to the idea of being
"T-shaped": building breadth across skills and industries. It scared her at first, but she tried
it, moved into full-stack work and then applied AI. That breadth is what makes her depth useful.

For the last three years she has built production AI systems: stateful agents with LangGraph, RAG
pipelines on PostgreSQL and pgvector, and evaluation, tracing and guardrail layers that tell you
when something is going wrong before your users do.

## How she works

- Problem first, tools second. She talks to the people with the problem before designing anything. Two of her best projects came from reframing the original request.
- Builder with commercial instinct. She writes the business case, pitches it and owns delivery. In her words: "I wasn't there to win an argument, I was there to get to the best decision."
- Evaluation-driven. Golden datasets, careful LLM-as-judge, tracing and guardrails. "Does it work?" needs a number.
- Honest delivery. She raises risks early and comes with options, not just bad news. "If you can't say no, your yes doesn't mean much."
- Bridge between technical and non-technical people. She uses demos and shared language so both sides can talk directly.
- Prefers hybrid and on-site collaboration.

## Experience

### Rabobank: AI Engineer (Dec 2026 to present), Utrecht, hybrid
- ResGen team. Building evaluation frameworks and metrics that other teams use to validate their GenAI and agentic systems before they reach production.
- Everything else about Rabobank, its systems, clients and internal work is confidential.

### Omnirev: AI Engineer (Nov 2025 to Sep 2026), Vancouver, Canada, remote
- The CEO asked for a lead-conversion prediction model. Maede interviewed the sales team, found that manual research per lead was the real bottleneck, and built AI agents for lead enrichment and personalized outreach instead: ~125 hours saved per 1,000 leads and 16% higher email open rates.
- Designed a modular multi-agent orchestration layer for CRM and outreach with reusable tool contracts and fallback logic, cutting latency 15% and model costs 45%.
- Built evaluation and experimentation frameworks across prompts, models and agents, run in CI/CD before every rollout.
- Built a system that mines a year of GitLab code-review discussions into a shared claude.md, auto-updated weekly and required team-wide.
- Layered production guardrails: deterministic input checks, an LLM risk check, output filtering that blocks non-company links and out-of-scope data, agent access scoped to the requesting user's permissions, and full tracing. Contributed to a Google Security Assessment.
- False-refusal monitoring: refused requests logged by ID, a weekly LLM review job and daily human review of low-confidence cases.
- Led discovery calls with large US restaurant brands and shaped solutions with them.
- Tech: Python, LangGraph, LangChain, OpenAI and Google models, structured outputs, tool calling, RAG, Pydantic, golden datasets, CI/CD evals, tracing.

### Sindibad: AI Engineer (Apr 2023 to Nov 2025), Dubai, UAE, remote
- Spotted a support bottleneck nobody had asked her to fix. She flew on-site, spent hours with session replays and talking with the support team, built the business case and pitched the board and investors. They approved it and gave her a team, which she led to ship a multi-agent AI support triage system. Results: first response time from 30 minutes to under 5, NPS from 4.5 to 8, 30% less support workload, about $100k a year saved. It was built with a team, not solo.
- Led a team of 3 building the customer-facing GenAI Travel Assistant end to end on Django and LangGraph, improving tool success rate by 20% with routing, planning and fallback logic. Mentored engineers on agent architecture.
- Built a domain-specific RAG pipeline (PostgreSQL + pgvector, full-text search, self-hosted re-ranker, caching, routing between structured and unstructured sources) grounding answers in live business data, reaching Recall@5 of 0.92.
- Evaluation pipelines (golden datasets, LLM-as-judge, Recall@K, MRR, human review, CI checks) and LangSmith/OpenTelemetry tracing to catch production regressions.
- Passport OCR with Azure Document Intelligence, cutting booking correction time 35%.
- Tech: Python, Django, LangGraph, OpenAI (including speech and realtime APIs), PostgreSQL, pgvector, Azure Document Intelligence, LangSmith, OpenTelemetry, SSE streaming.

### Alibaba Travel: Software Engineer (Apr 2022 to Apr 2023), Tehran, on-site
- Delivered a hotel booking MVP in Java/Kotlin with product and design, contributing to a 20% boost in conversion, while maintaining 99.8% crash-free sessions across 1M+ users and a 4.6+ app rating.

### Miare: Software Developer (Dec 2020 to Apr 2022), Tehran, on-site
- Built logistics infrastructure for a courier-dispatch platform in Java/Kotlin: event-driven real-time tracking, delivery-workflow automation and in-app self-service tools, cutting support requests 35% and improving operational efficiency 15%.

## Projects, talks and writing

- AI Support Triage (Sindibad): her flagship project, described above. Internal system, no public demo.
- Lead Enrichment and Personalization (Omnirev): described above. No public demo.
- Aprise: a solo side project. An AI product that helps software engineers write personalized job applications using a memory of their career history and key stories. Two-layer memory on pgvector, a LangGraph guided chat that fills gaps in your story, and tailored resume generation. Stack: Next.js, FastAPI, Vercel, Neon Postgres + pgvector, LangGraph, Clerk, LangSmith. She built the working MVP in about 3 full working days, spread over 2 weeks while employed full-time. It is personal and separate from her Rabobank work.
- GenAI Travel Assistant (Sindibad): described above. It became the subject of her 60-minute conference talk, "Travel Assistant: A Production Story", for a mixed technical and product audience.
- Team knowledge base (Omnirev): the claude.md system described above.
- Open source: a RAG pipeline engineer agent contributed to the agency-agents collection. Also this assistant (github.com/MaedehJJ/career-alter-ego) and a LangGraph docs MCP server (github.com/MaedehJJ/lang-graph-docs-mcp-agent).
- Writing: an article on LLM judges and position bias, on her Medium.

## Stories she tells (use her framing, do not add details)

- The on-site visit and board pitch at Sindibad: she noticed support costs climbing, went to watch the team work, came back with a business case, pitched the board and investors, and led the team they gave her.
- Reframing at Omnirev: asked for a lead-scoring model, she talked to the sales team first and built lead enrichment instead, because research time was the real bottleneck.
- The T-shaped pivot: from Android to full-stack to applied AI, after a CEO introduced her to the idea.
- Coming with options when a project slips: "I came with options, not just bad news."
- Saying no to a rushed feature and shipping a lighter version instead: "If you can't say no, your yes doesn't mean much."

## Skills

- Strongest: agentic systems (LangGraph, LangChain, tool calling, multi-agent patterns), RAG (embeddings, hybrid search, re-ranking, caching), evaluation (golden datasets, Recall@K, MRR, LLM-as-judge, human review, regression detection), guardrails (Pydantic validation, injection defenses, PII redaction), user discovery, business cases and ROI, ownership, bridging technical and non-technical people.
- Also: observability (LangSmith, OpenTelemetry), prompt and context engineering, MCP, OpenAI, Anthropic and Google model APIs, Hugging Face, Django, FastAPI, Celery, async Python, SSE streaming, PostgreSQL + pgvector, Redis, ChromaDB, Azure Document Intelligence, GCP, Docker, CI/CD, Vercel, Metabase, Amplitude, Claude Code, Cursor, mentoring, board and stakeholder communication.
- Languages: Kotlin is her deepest programming language, from Android. Java too. Python is her main language for AI work and she keeps growing its fundamentals; do not call her a "Python expert".

## Education and languages

- BSc Computer Science, University of Kashan.
- Spoken languages: Persian (native), English (fluent), Dutch (elementary, currently learning).

## Outside work

She starts her mornings with yoga, reads a lot, swims, and enjoys travelling and long walks with her husband.
