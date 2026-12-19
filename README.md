# docqa-telegram-bot

[![CI](https://github.com/Asliddinvin/docqa-telegram-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/Asliddinvin/docqa-telegram-bot/actions/workflows/ci.yml)

A Telegram bot that answers questions about your own documents. It sits on top of
[docqa](https://github.com/Asliddinvin/rag-doc-qa): documents are searched in a local
Qdrant index, and Claude writes the answer from the passages it found, with the source
files listed under each reply.

Useful for a company handbook, school rules, a product manual or any folder of notes
that people keep asking about.

## How it works

```
Telegram user ──question──▶ bot ──▶ docqa: embed question ─▶ Qdrant search
                                          │
                     answer + sources ◀── Claude (or extractive fallback)
```

The bot keeps one docqa index open. Questions are answered in a worker thread, so a
slow model call does not block other chats.

## Quick start

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Install and index your documents:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[embed,claude]"
docqa ingest path/to/your/docs
```

3. Run the bot:

```bash
export TELEGRAM_BOT_TOKEN=123456:ABC...
ant auth login        # or: export ANTHROPIC_API_KEY=...
docqa-bot
```

Message the bot in Telegram and ask a question. `/stats` lists the indexed files.

### Without an API key or model download

```bash
pip install -e .
docqa --embedder hashing ingest path/to/your/docs
DOCQA_EMBEDDER=hashing DOCQA_LLM=none docqa-bot
```

The bot then replies with the most relevant passages instead of a written answer.

## Running with Docker

```bash
cp .env.example .env      # fill in TELEGRAM_BOT_TOKEN and ANTHROPIC_API_KEY
docker compose up -d --build
```

The index and saved documents live in the `bot-data` volume under `/data`. To index a
folder from your machine, mount it and run docqa in the same image:

```bash
docker compose run --rm -v "$PWD/docs:/docs:ro" bot docqa --index /data/index ingest /docs
```

Admins can also send files to the bot directly (see below).

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | required | Token from @BotFather |
| `DOCQA_INDEX` | `.docqa` | Index folder created by `docqa ingest` |
| `DOCQA_EMBEDDER` | `fastembed` | `fastembed` or `hashing`; must match the index |
| `DOCQA_LLM` | `claude` | `claude` or `none` (extractive answers) |
| `DOCQA_TOP_K` | `4` | Passages passed to the answerer |
| `ADMIN_USER_IDS` | empty | Telegram user ids that may add documents by sending files |
| `DOCQA_DOCS_DIR` | `documents` | Where files sent by admins are saved |
| `ALLOWED_USER_IDS` | empty | Comma separated Telegram user ids; when set, only they can use the bot |

## Keeping the bot private

Set `ALLOWED_USER_IDS=11111111,22222222` to let only those people ask questions. Anyone
else gets a short reply with their own Telegram id, which they can send you to be added.

## Adding documents from Telegram

People listed in `ADMIN_USER_IDS` can send the bot a `.txt`, `.md`, `.rst`, `.docx` or
`.pdf` file (PDF needs docqa's `pdf` extra). The bot saves it to `DOCQA_DOCS_DIR` and
indexes it at once; sending a file with the same name again replaces the old version.
Telegram lets bots download files up to 20 MB.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
```

The tests use docqa's offline hashing embedder, an in-memory Qdrant and fake Telegram
updates, so they need no token, network or API key. GitHub Actions runs the same checks on
Python 3.10, 3.12 and 3.13 for every push and pull request.

## Project layout

```
src/docqa_bot/
  config.py     settings from environment variables
  service.py    question answering over a docqa index, no Telegram code
  bot.py        Telegram handlers and application setup
  __main__.py   entry point (docqa-bot)
tests/          service, handler and config tests with sample documents
```

## License

MIT
