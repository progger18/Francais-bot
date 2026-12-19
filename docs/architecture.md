# Architecture notes

## Runtime components

- `api`: FastAPI HTTP API and Jinja2 web pages.
- `bot`: aiogram polling process; enabled with Compose profile `telegram`.
- `worker`: Taskiq consumer; enabled with Compose profile `jobs`.
- `db`: PostgreSQL 16, the source of truth for all durable product data.
- `redis`: Taskiq Redis Streams broker and future cache. Do not use it as the only store for learning progress.

The bot and web application share application services (`services/`) and SQLAlchemy models. The SRS calculation in `core/srs/` is pure Python and has no framework or database dependency.

## Transactions and sessions

An `AsyncSession` belongs to one request, Telegram update handler or background task. It must not be shared by concurrent asyncio tasks. The engine is process-local; the API, bot and worker each own their own connections/pools.

## Vocabulary model

`lexemes` and `lexeme_translations` are shared dictionary data. `user_vocabulary` records that a user saved a lexeme. `review_cards` contains mutable scheduling state, while `review_logs` is an append-only history of submitted ratings.

Unicode is normalized to NFC and case-folded, but French accents are intentionally preserved (`ou` and `où` remain distinct).

## Authentication

The browser session cookie contains a random opaque token. PostgreSQL stores only its SHA-256 hash. Telegram OIDC uses Authorization Code Flow + PKCE, `state`, `nonce`, signature verification through Telegram's JWKS, issuer and audience checks. The local development login is disabled in `APP_ENV=production` and by the production Compose override.

## Migrations

Schema changes are made with Alembic. Do not run `Base.metadata.create_all()` at application startup. Apply migrations explicitly during deployment with `alembic upgrade head`.

## Memory constraints

The Compose memory limits are ceilings, not measured resident-memory requirements. The worker profile is disabled by default and uses one child worker and one concurrent async task. Do not load spaCy in each API process; keep NLP model loading isolated in a worker process and measure RSS before enabling it on the VPS.
