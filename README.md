# LearnHub — платформа дистанційного навчання

Курсовий проєкт з дисципліни «Технології проєктування програмних систем».
Тема: **«Проєктування архітектури програмної системи платформи дистанційного навчання»**.

Команда:

| Учасник | Підсистема | Код |
|---|---|---|
| Єлізавета Зененко | Користувачі, доступ, курси й матеріали; архітектура | `backend/app/core`, `modules/auth`, `modules/courses`, `infrastructure/storage.py`, каркас фронтенду |
| Михайло | Завдання, тести, оцінювання | `backend/app/modules/assessments`, `frontend/src/pages/assessments` |
| Ярослав | Комунікація, сповіщення, аналітика; CI/CD | `backend/app/modules/communication`, `worker.py`, `.github/workflows`, `deploy`, `load` |

## Архітектура

Модульний моноліт: один API-застосунок, поділений на модулі з чіткими межами.

```
браузер ──► Nginx ──► /api  ──► API (FastAPI) ──► PostgreSQL
                │                     │
                │                     └──► Redis (черга) ──► Worker ──► SMTP
                └──► /files ──► MinIO (файли за підписаними посиланнями)
```

- **Бекенд:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16.
- **Файли:** MinIO; браузер завантажує файли напряму за підписаним посиланням, API їх не пропускає через себе.
- **Фонові задачі:** Redis + RQ (сповіщення, листи, нагадування про дедлайни).
- **Фронтенд:** React 18, TypeScript, Vite.
- **Тести:** pytest (модульні та API), Playwright (наскрізні), Locust (навантажувальні).
- **Розгортання:** Docker Compose, GitHub Actions.

Модулі звертаються один до одного лише через `interfaces.py`. Нові модулі підключаються автоматично:
бекенд знаходить `router.py` у кожному пакеті `app/modules`, фронтенд — файли `*.routes.tsx`, `*.tab.tsx`.

## Швидкий старт (Docker)

Потрібен лише Docker Desktop.

```bash
git clone https://github.com/YelizavetaZenenko/learnhub.git
cd learnhub
docker compose -f deploy/docker-compose.yml up --build
```

Через 1–2 хвилини:

| Що | Адреса |
|---|---|
| Сайт | http://localhost |
| Документація API (Swagger) | http://localhost/api/docs |
| Тестова поштова скринька | http://localhost:8025 |
| Консоль MinIO | http://localhost:9001 (learnhub / learnhub-secret) |

Демо-користувачі (пароль `password123`):

| Роль | Пошта |
|---|---|
| Адміністратор | admin@test.ua |
| Викладач | teacher@test.ua |
| Студент | student@test.ua (а також student2@test.ua … student10@test.ua) |

Зупинити: `Ctrl+C`, потім `docker compose -f deploy/docker-compose.yml down`.
Почати з чистої бази: `docker compose -f deploy/docker-compose.yml down -v`.

## Розробка без Docker

```bash
# бекенд (потрібен PostgreSQL)
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
export DATABASE_URL=postgresql+psycopg://learnhub:learnhub@localhost:5432/learnhub
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload

# фронтенд (в іншому терміналі)
cd frontend
npm install
npm run dev            # http://localhost:5173, запити /api проксіюються на :8000
```

## Тести

```bash
cd backend
pytest tests --cov=app                 # модульні та API-тести (SQLite за замовчуванням)
ruff check . && mypy app && lint-imports

cd frontend
npx playwright install chromium
npx playwright test                    # наскрізні тести; система має бути запущена (docker compose)

locust -f load/locustfile.py --host http://localhost   # навантажувальні тести
```

## Структура репозиторію

```
learnhub/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI, автоматичне підключення модулів
│   │   ├── core/                # config, db, security, errors, events, clock
│   │   ├── infrastructure/      # MinIO, SMTP, RQ
│   │   ├── modules/
│   │   │   ├── auth/            # Єлізавета
│   │   │   ├── courses/         # Єлізавета
│   │   │   ├── assessments/     # Михайло
│   │   │   └── communication/   # Ярослав
│   │   ├── seed.py              # демо-дані
│   │   └── worker.py            # фоновий обробник
│   ├── migrations/              # Alembic
│   ├── tests/                   # unit/ і api/
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/  auth/  components/
│   │   ├── pages/{courses,assessments,communication,admin}/
│   │   └── registry.ts          # реєстр сторінок, вкладок і віджетів модулів
│   ├── e2e/                     # Playwright, сценарії С-1 – С-6
│   └── Dockerfile
├── deploy/
│   ├── nginx.conf
│   ├── docker-compose.yml       # розробка і CI
│   ├── docker-compose.prod.yml  # сервер
│   └── deploy.sh
├── load/locustfile.py
└── .github/workflows/ci.yml
```
