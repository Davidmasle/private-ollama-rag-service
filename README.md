# Private Ollama RAG service

Проект для локального запуска чат-бота с использованием [Ollama](https://ollama.com/) и [FastAPI](https://fastapi.tiangolo.com/) + Chroma для векторного поиска. 

## Функции

- Индексация текстовых, PDF и Markdown документов
- RAG с использованием LLM
- Prometheus метрики и OpenTelemetry трассировка
- JWT-аутентификация

## Требования

- Python 3.12+
- Виртуальное окружение (`venv`)
- Установленный [Ollama](https://ollama.com/)
- Заранее загруженная модель (например `llama3`)

## Установка

```bash
   git clone https://github.com/Davidmasle/private-ollama-rag-service.git
   cd private-ollama-rag-service
```
```bash
python -m venv venv
source venv/bin/activate
```
1. Установить зависимости:
```bash
pip install -r requirements.txt
```
Установить Ollama (если ещё не установлен).
```bash
ollama pull llama3
```
Установить локальную модель эмбеддингов
```bash
mkdir -p models
cd models
git clone https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2

```

2. Запуск сервера
```bash
export ADMIN_TOKEN=admin123
uvicorn server.main:app --reload --port 8001
```

Запуск через uvicorn (обязательно через модуль, чтобы работал venv):
```bash
python -m uvicorn server.main:app --reload --port 8001
```

Сервер поднимется на http://127.0.0.1:8001

В логах должно быть:
```bash
INFO:     Application startup complete.
```

## Возможности
Для доступа к защищённым маршрутам используется JWT.
Сначала нужно получить токен.

Получение токена
```bash
curl -X POST "http://localhost:8001/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

Ответ:
```bash
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```
Индексация документов
Пример индексации папки ./docs
```bash
curl -X POST "http://localhost:8001/admin/index?folder_path=./docs" \
  -H "Authorization: Bearer <JWT_токен>" \
  -H "Content-Type: application/json"
```

Если всё успешно:
```bash
{
  "status": "ok",
  "indexed_documents": 2,
  "errors": []
}
```

После индексации можно задать вопрос:
```bash
curl -X POST "http://localhost:8001/chat" \
  -H "Authorization: Bearer <JWT_токен>" \
  -H "Content-Type: application/json" \
  -d '{"query": "О чём говорится в документах?"}'
```

Пример ответа:
```bash
{
  "answer": "Документы содержат информацию о внутренней архитектуре системы...",
  "context": ["file1.txt", "file2.pdf"]
}
```

Проект интегрирован с Prometheus.
После запуска docker-compose можно открыть метрики:
- http://localhost:9090
