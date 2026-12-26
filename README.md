# Egyptian Labour Law Assistant

A search and question-answering platform for Egypt's Labour Law 14 of 2025, in Arabic and English. Answers will cite the exact article they rely on.

**Status:** in progress. The law text is extracted, checked and loaded into Postgres. Search, the assistant and the web interface are not built yet.

- [Design](docs/superpowers/specs/2026-12-26-labour-law-assistant-design.md)
- [Source of the law text](data/raw/SOURCES.md)
- [How the text was checked](data/processed/REVIEW.md)

## Run it

You need Docker and [uv](https://docs.astral.sh/uv/).

```bash
docker compose up -d --wait
cd api
uv sync
uv run python -m labour_law.load
uv run pytest
```

To rebuild the article file from the PDF, run `uv run python -m labour_law.extract`.

This project gives legal information, not legal advice.
