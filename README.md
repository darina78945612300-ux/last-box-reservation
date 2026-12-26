# «Три бизнеса, один релиз» — вариант 1 «Последняя коробка»

Небольшой REST-сервис магазина настольных игр. Он резервирует товар, отменяет резерв и показывает доступные остатки.

## Требования

- Python 3.12
- pip

## Установка

Из корня репозитория выполните:

```bash
python -m venv .venv
```

Активируйте окружение:

- Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Установите зафиксированные зависимости:

```bash
python -m pip install -r requirements-dev.txt
```

## Запуск

Из корня репозитория:

```bash
python -m uvicorn app:app --reload
```

По умолчанию сервис читает `examples/config.json`, в котором задан остаток `A: 5`.
Чтобы указать другой файл начальных данных, задайте `APP_CONFIG` до запуска:

- Windows PowerShell: `$env:APP_CONFIG="examples/another_config.json"`
- macOS/Linux: `export APP_CONFIG=examples/another_config.json`

Документация API после запуска доступна по адресу `http://127.0.0.1:8000/docs`.

## Демонстрационный сценарий

Запросы можно выполнить в Swagger UI (`/docs`) или через `curl`.

1. Создать резерв всех пяти единиц:

```bash
curl -X POST http://127.0.0.1:8000/reservations \\
  -H "Content-Type: application/json" \\
  -d '{"id":"r1","sku":"A","quantity":5}'
```

Ожидаемый ответ: HTTP `201`, тело `{"id":"r1"}`.

2. Проверить состояние:

```bash
curl http://127.0.0.1:8000/state
```

Ожидаемый ответ: `{"available":{"A":0},"active_ids":["r1"]}`.

3. Попытаться зарезервировать ещё одну единицу:

```bash
curl -i -X POST http://127.0.0.1:8000/reservations \\
  -H "Content-Type: application/json" \\
  -d '{"id":"r2","sku":"A","quantity":1}'
```

Ожидаемый ответ: HTTP `409`, тело `{"detail":"insufficient_stock"}`. Состояние при отказе не меняется.

4. Отменить первый резерв:

```bash
curl -i -X DELETE http://127.0.0.1:8000/reservations/r1
```

Ожидаемый ответ: HTTP `204` и пустое тело.

5. Повторить создание резерва `r2` из шага 3. Теперь ожидается HTTP `201` и `{"id":"r2"}`.

6. Итоговое состояние:

```bash
curl http://127.0.0.1:8000/state
```

Ожидаемый ответ: `{"available":{"A":4},"active_ids":["r2"]}`.

## Тесты и линтер

Из корня репозитория:

```bash
python -m pytest -q
ruff check ..
```

Класс `ReservationService` находится в `service.py`; его можно создавать и тестировать напрямую, без HTTP-сервера. HTTP-обработчики в `app.py` вызывают методы этого класса.

## GitHub Actions

Workflow `.github/workflows/ci.yml` запускает тесты и Ruff при каждом `push` и `pull_request`, используя Python 3.12 и зависимости из `requirements-dev.txt`.

После выполнения учебного PR вставьте сюда две ссылки на запуски из одного PR:

- Запуск с ошибкой до исправления: **TODO — добавить ссылку на GitHub Actions run**.
- Успешный запуск после исправления: **TODO — добавить ссылку на GitHub Actions run**.

Эти ссылки нужно заменить реальными URL перед сдачей. В основной ветке также должен быть успешный запуск для сдаваемого коммита.

CI workflow проверяет проект автоматически.

## CI demonstration

- Failed check: https://github.com/darina78945612300-ux/last-box-reservation/actions/runs/51993108894
- Successful check after fix: https://github.com/darina78945612300-ux/last-box-reservation/actions/runs/51993611893
