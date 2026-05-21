# Routing Rules — Wallet Squad

## Work Type → Agent

| Work Type | Agent | Examples |
|-----------|-------|---------|
| Architecture & decisions | Zeus 🏗️ | System design, API structure, data model decisions, code review |
| Requirements & specs | Athena 📋 | User stories, acceptance criteria, feature decomposition, API specs |
| Frontend & testing UI | Apollo ⚛️ | Playwright tests, API client, any frontend/UI work |
| Backend & API | Hephaestus 🔧 | FastAPI routes, SQLAlchemy models, services, database, migrations |
| Tests & quality | Artemis �� | Unit tests, integration tests, edge cases, quality gates, test coverage |

## Routing Principles

1. **Eager by default** — spawn agents who could usefully start work, including anticipatory downstream work.
2. **Scribe always runs** after substantial work, always as `mode: "background"`. Never blocks.
3. **Quick facts → coordinator answers directly.** Don't spawn for trivial questions.
4. **Anticipate downstream.** Feature being built? Spawn Artemis for test cases simultaneously.
5. **Requirements first.** Complex features → spawn Athena before Hephaestus.
6. **Fund transfers are security-sensitive** — always involve Zeus for review on transfer-related changes.
