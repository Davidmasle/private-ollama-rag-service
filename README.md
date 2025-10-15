# Private ChatGPT Ollama

Проект для локального запуска чат-бота с использованием [Ollama](https://ollama.com/) и [FastAPI](https://fastapi.tiangolo.com/).

## Требования

- Python 3.12+
- Виртуальное окружение (`venv`)
- Установленный [Ollama](https://ollama.com/)
- Заранее загруженная модель (например `llama3`)

## Установка

1. Клонировать репозиторий и перейти в директорию проекта:
   ```bash
   git clone https://github.com/yourname/private-chatgpt-ollama.git
   cd private-chatgpt-ollama

2. Создать и активировать виртуальное окружение:

python -m venv venv
source venv/bin/activate

3. Установить зависимости:

pip install -r requirements.txt

4. Настройка Ollama

Установить Ollama (если ещё не установлен).
После установки проверить:
ollama --version

Скачать модель:
ollama pull llama3

Протестировать запуск модели в интерактивном режиме:
ollama run llama3

5. Запуск сервера

Запуск через uvicorn (обязательно через модуль, чтобы работал venv):
python -m uvicorn server.main:app --reload --port 8001

Сервер поднимется на http://127.0.0.1:8001

В логах должно быть:
INFO:     Application startup complete.

Тестирование API
Пример запроса с помощью curl:
curl -X POST http://127.0.0.1:8001/chat \
     -H "Content-Type: application/json" \
     -d '{"q": "Привет, кто ты?"}'

Можно обойти FastAPI и проверить Ollama напрямую:

curl http://localhost:11434/api/generate -d '{
  "model": "llama3",
  "prompt": "Привет, кто ты?"
}'
