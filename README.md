# lawyer_searching

Агрегатор адвокатов по делам о разделе общего имущества: поиск, фильтры, сравнение и экспорт.

## Структура

- `backend/` — FastAPI, загрузка JSON/CSV, эндпоинты `/lawyers` и `/filters`
- `frontend/` — Vue 3.5, таблица, боковые фильтры, WebWorker, экспорт в Excel

## Запуск backend

```bash
cd backend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py -m uvicorn app.main:app --reload --port 8000
```

Основные данные лежат в `backend/data/lawyers.json` (246 записей). По умолчанию список фильтруется по городам Москва, Санкт-Петербург и Великий Новгород. Поиск, фильтры и сортировка сохраняются в URL. Если JSON пуст, используется `backend/data/lawyers.csv`. Дополнить каталог можно скриптом `backend/data/generate_lawyers.py`. Для площадок предусмотрен класс `PlatformApiSource`.

## Запуск frontend

```bash
cd frontend
npm install
npm run dev
```

Интерфейс: http://localhost:5173

## Запуск через Docker

```bash
docker compose up --build
```

Интерфейс: http://localhost:8080

## API

- `GET /lawyers` — список с параметрами `search`, `sort`, `order` и фильтрами
- `GET /filters` — метаданные фильтров и колонок таблицы
- `POST /ai/opinion` — мнение нейросети по кандидатам для ползунка «Нейросеть». Сначала вызывается OVHcloud AI Endpoints, при недоступности — запасные бесплатные OpenAI-совместимые API
