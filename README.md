# Deepstate Tech

Official website and management platform.

**Tagline:** ENGINEERING DIGITAL POSSIBILITIES.

## Stack

- Python 3.10+
- Flask 3
- Jinja2 templates
- Supabase (PostgreSQL + Storage)
- Gunicorn on Render
- Git / GitHub

## Local development

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Visit http://127.0.0.1:5000/healthz — expects `{"status":"ok","phase":0}`.

## Project structure

```
deepstate-tech/
├── app.py
├── config.py
├── supabase_client.py
├── requirements.txt
├── render.yaml
├── .env.example
├── .gitignore
├── routes/
├── services/
├── templates/
├── static/
├── database/
└── tests/
```

## Development phases

| Phase | Scope | Status |
|---|---|---|
| 0 | Project setup, folder structure | 🚧 In progress |
| 1 | Backend foundation (Supabase, schema) | ⏳ |
| 2 | Design system | ⏳ |
| 3 | Public website | ⏳ |
| 4 | Authentication | ⏳ |
| 5 | Admin dashboard | ⏳ |
| 6 | Content management | ⏳ |
| 7 | Media library + inquiries | ⏳ |
| 8 | Testing + refinement | ⏳ |
| 9 | Production deployment | ⏳ |

## Deployment

Hosted on [Render](https://render.com). Auto-deploys from `main` via `render.yaml`.

Production start command:

```bash
gunicorn app:app
```

## License

Proprietary — © Deepstate Tech