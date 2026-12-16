# Mini IPFS- упрощённое IPFS-хранилище

Учебная реализация узла IPFS поверх HTTP и PostgreSQL: файл режется на чанки,
каждый чанк адресуется своим CID (SHA-256), манифест хранит порядок чанков.
Две ноды реплицируют данные друг другу и умеют докачивать недостающие блоки
у напарника.

## Архитектура

```
docker compose
├── postgres-node-1   (БД ноды 1, порт 5432 наружу)
├── postgres-node-2   (БД ноды 2)
├── ipfs-node-1       (FastAPI, порт 8000)  IPFS_PEER -> node-2
└── ipfs-node-2       (FastAPI, порт 8001)  IPFS_PEER -> node-1
```

- Обе ноды равноправны и знают напарника через одну переменную `IPFS_PEER`:
  при загрузке файла нода сразу копирует блоки и манифест напарнику
  (push-репликация); если отправить не удалось — задача кладётся в
  `replication_queue.json`, и фоновый воркер повторяет отправку каждые 30 секунд.
  Если же запрошенного блока/манифеста нет локально — нода запрашивает его
  у `IPFS_PEER`, проверяет SHA-256 и сохраняет у себя (кэширует).
- Данные хранятся в PostgreSQL (таблицы `blocks`, `manifests`) в томах Docker,
  поэтому переживают перезапуск контейнеров.

## Как запустить

```bash
docker compose up -d --build
```

После старта:

| Сервис | URL | Swagger |
|---|---|---|
| ipfs-node-1 | http://localhost:8000 | http://localhost:8000/docs |
| ipfs-node-2 | http://localhost:8001 | http://localhost:8001/docs |

Проверка живости:

```bash
curl http://localhost:8000/
# {"message":"Mini IPFS is running!"}
```

Загрузка и скачивание файла вручную:

```bash
# загрузить (вернёт {"cid": "..."})
curl -X PUT http://localhost:8000/files -F "file=@photo.jpg"

# скачать по CID
curl -OJ http://localhost:8001/files/<CID>
```

## Как запустить тесты

### Юнит-тесты (pytest)

```bash
python -m pytest tests/test_core.py tests/test_service.py tests/test_nodes.py tests/test_queue.py -v
```

Покрывают требования задания:
- разбивка на чанки — `tests/test_core.py::test_split_chunks`
- подсчёт CID — `tests/test_core.py::test_compute_cid`
- сборка файла из манифеста — `tests/test_core.py::test_assemble*`
- дополнительно: репликация между двумя нодами, очередь повторов,
  проверка целостности (битый блок/манифест отвергается по хешу).

Тесты хранилища требуют живой PostgreSQL на `localhost:5432`
(поднимается вместе с compose):

```bash
python -m pytest tests/test_storage.py -v
```

### Интеграционный сценарий (репликация + отказоустойчивость)

При работающем `docker compose up`:

```bash
python tests/docker_tests.py
```

Скрипт:
1. загружает файл на ноду 1, получает CID;
2. останавливает ноду 1 (`docker stop ipfs-node-1`);
3. скачивает файл по CID с ноды 2;
4. сравнивает SHA-256 оригинала и скачанного файла;
5. в `finally` запускает ноду 1 обратно.

Ожидаемый вывод: `Интеграционный тест пройден!`

## Uploader (сервис-клиент)

`uploader.py` снимает кадр с веб-камеры (OpenCV), сохраняет в `photo.jpg`
и отправляет на ноду 1:

```bash
pip install -r requirements.txt   # нужен opencv-python, httpx
python uploader.py
```

Скрипт печатает CID загруженной фотографии.

`tests/camera_test.py` — то же самое в интерактивном режиме
(ПРОБЕЛ — снимок, ESC — выход) с проверкой: фото скачивается обратно
и SHA-256 совпадает с оригиналом.

## Переменные окружения ноды

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | строка подключения к PostgreSQL |
| `IPFS_PEER`    | адрес напарника: копировать ему новые данные и докачивать у него недостающее |

## API ноды

| Метод | Путь | Назначение |
|---|---|---|
| PUT | `/files` | загрузить файл (multipart), вернуть CID манифеста |
| GET | `/files/{cid}` | скачать файл (сборка из чанков) |
| GET | `/manifests/{cid}` | вернуть манифест (JSON со списком чанков) |
| GET | `/blocks/{cid}` | отдать один блок (для другой ноды) |
| POST | `/blocks/{cid}`, `/manifests/{cid}` | приём реплики с проверкой CID |
| POST | `/retry-replication` | вручную повторить недоставленную репликацию |
| GET/POST | `/nodes`, `/nodes/register` | реестр узлов |
