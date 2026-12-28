# Solentica/1c-heli — BSL-примеры подключения 1С:Предприятие 8.3+ к API Heli

Открытый набор модулей и учебных обработок на языке 1С (BSL) для обращения к ИИ-моделям через единый API-ключ `sk-heli-...` в OpenAI-совместимом формате (`https://getheli.ru/v1`).

* **Без VPN из России:** все запросы идут напрямую на `https://getheli.ru/v1` по HTTPS.
* **Оплата в рублях:** карта или СБП от **100 ₽**; для ИП и юрлиц — авто-счёт по ИНН от **1 000 ₽** без НДС, с PDF-актами и ЭДО (Контур.Диадок / СБИС).
* **Один ключ — более 1 500 моделей** (текст, изображения, видео, аудио и 3D).
* **Старт за 0 ₽:** на 28.12.2026 в каталоге доступно **13 бесплатных моделей `:free`** после подтверждения email (лимиты `:free`: 10 запросов/мин и 100 запросов/сутки).
* **Безопасность данных:** 0 байт промптов и ответов в логах, SLA 99,5%, жёсткие лимиты расходов.

---

## Состав репозитория

| Путь | Назначение |
| --- | --- |
| `src/common/HeliAPI.bsl` | Общий серверный модуль: вызов `POST https://getheli.ru/v1/chat/completions` через `HTTPСоединение` и `ЗащищенноеСоединениеOpenSSL`, сериализация JSON через `ЗаписьJSON`/`ЧтениеJSON`, таймаут 60 с. Модель по умолчанию: `google/gemma-4-26b-a4b-it:free` (0 / 0 ₽). |
| `src/reply-draft/МодульФормы.bsl` | Внешняя обработка «Черновик ответа клиенту / разбор текста». Ничего не записывает в базу и никому не отправляет; API-ключ вводится в поле пароля на форме. |
| `src/text-to-json/МодульФормы.bsl` | Учебная обработка «Извлечение реквизитов и позиций из текста письма или счёта в JSON». Выводит JSON на форму для проверки человеком, в документы 1С ничего автоматически не пишет. |
| `docs/build-epf.md` | Пошаговая инструкция по сборке `.epf` в Конфигураторе 1С 8.3+ (готовых бинарных `.epf` в репозитории нет). |
| `scripts/validate_bsl.py` | Локальный валидатор BSL без выхода в сеть: проверяет кодировку UTF-8, обращение только к `https://getheli.ru`, отсутствие вшитых ключей и сторонних доменов, наличие `ЗащищенноеСоединениеOpenSSL`. |

Базовая папка 1С в общем репозитории примеров: [Solentica/heli-examples/1c](https://github.com/Solentica/heli-examples/tree/main/1c).

---

## Быстрый старт

1. Получите ключ `sk-heli-...` за 30 секунд и подтвердите email для доступа к [13 бесплатным моделям `:free`](https://getheli.ru/free?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).
2. Проверьте файлы репозитория локальным валидатором:
```bash
python3 scripts/validate_bsl.py

```


3. Соберите внешнюю обработку `.epf` в Конфигураторе 1С 8.3+ по инструкции в `docs/build-epf.md`.
4. Откройте `.epf` в тестовой информационной базе, вставьте ключ `sk-heli-...` в поле пароля и выполните пробный запрос на модели `google/gemma-4-26b-a4b-it:free`.

### Цены на рабочие объёмы

Когда лимитов `:free` недостаточно, переключите идентификатор модели на платную. Например, `deepseek/deepseek-v4-flash` стоит **11,5 / 22,5 ₽** за 1 млн токенов (вход / выход; проверено 28.12.2026). Актуальные тарифы и список всех моделей — на [витрине моделей Heli](https://getheli.ru/models?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

---

## Обработка ошибок и безопасность ключа

Ключ `sk-heli-...` передаётся только в заголовке `Authorization: Bearer ...` и никогда не попадает в журнал регистрации 1С, базу данных и тексты ошибок.

| Код / ситуация | Причина | Действие |
| --- | --- | --- |
| `401` | Неверный или отозванный API-ключ `sk-heli-...` | Проверьте ключ в поле пароля и его статус в личном кабинете. |
| `402` | Нулевой баланс при обращении к платной модели | Пополните баланс (от 100 ₽ картой/СБП или от 1 000 ₽ по счёту) либо переключитесь на модель `:free`. |
| `429` | Превышен лимит запросов (для `:free` — 10/мин, 100/сутки) | Сделайте паузу, добавьте повтор с задержкой или перейдите на платную модель. |
| Таймаут 60 с | Длинная генерация или сетевая задержка | Уменьшите объём входного текста / `max_tokens` или выберите более быструю модель. |

---

## Важные ограничения

> **Статус тестирования:** код проверен статическим валидатором `scripts/validate_bsl.py`, но **на живой платформе 1С:Предприятие 8.3+ не проверялся**. Перед внедрением в рабочую базу обязательно проверьте сборку `.epf` и все сценарии в тестовой ИБ.

> **152-ФЗ:** не передавайте персональные данные клиентов и сотрудников в промптах без правового основания. Обезличивайте ФИО, телефоны, ИНН физлиц и паспортные данные до отправки запроса.

---

## Проверка промптов без кода — Студия Heli

Перед тем как зашивать промпт в BSL, его удобно отладить в браузере в **Студии Heli** — без VPN и с расчётом стоимости запроса в рублях до запуска: [Студия Heli: чат, картинки, видео и аудио](https://getheli.ru/blog/studiya-heli-chat-kartinki-video-audio?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

Подробный разбор архитектуры и практики интеграции: [Интеграция 1С с ИИ API](https://getheli.ru/blog/1c-ai-api-integraciya?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

---

## Как внедрить

* **Соберу сам (API):** шаблоны и сценарии для 1С — [getheli.ru/templates/1c](https://getheli.ru/templates/1c?utm_source=github&utm_medium=readme&utm_campaign=1c-heli), условия для ИП и юрлиц (счёт, акты, ЭДО) — [getheli.ru/business](https://getheli.ru/business?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).
* **Без кода (десктопный помощник):** [Heli bot](https://getheli.ru/bot?utm_source=github&utm_medium=readme&utm_campaign=1c-heli) — работает без VPN, подключается, например, к 1С, amoCRM, Битрикс24, МойСклад, почте и любым другим программам (390 / 1 490 / 3 990 ₽/мес).
* **Под ключ:** официальный партнёр по внедрению — [Solentica](https://solentica.agency/?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

## Лицензия

MIT

Powered by Heli

---

# Solentica/1c-heli — BSL Examples for Connecting 1C:Enterprise 8.3+ to Heli API

Open-source set of 1C (BSL) modules and educational external data processors for calling AI models via a single `sk-heli-...` API key in OpenAI-compatible format (`https://getheli.ru/v1`).

* **Works from Russia without VPN:** direct HTTPS calls to `https://getheli.ru/v1`.
* **RUB billing:** card or SBP from **100 ₽**; auto-invoice by INN for sole proprietors and legal entities from **1 000 ₽** (VAT-free, PDF closing acts, Kontur.Diadoc / SBIS EDO).
* **One key — 1,500+ models** (text, images, video, audio, and 3D).
* **0 ₽ start:** as of 28.12.2026, **13 free `:free` models** are available after email confirmation (`:free` limits: 10 req/min and 100 req/day).
* **Privacy:** 0 bytes of prompts and responses in logs, 99.5% SLA, hard spend limits.

---

## Repository Structure

| Path | Description |
| --- | --- |
| `src/common/HeliAPI.bsl` | Shared server module calling `POST https://getheli.ru/v1/chat/completions` via `HTTPСоединение` + `ЗащищенноеСоединениеOpenSSL`, JSON via `ЗаписьJSON`/`ЧтениеJSON`, 60 s timeout. Default model: `google/gemma-4-26b-a4b-it:free` (0 / 0 ₽). |
| `src/reply-draft/МодульФормы.bsl` | External data processor "Client reply draft / text breakdown". Writes nothing to the database and sends nothing externally; the API key is entered in a password field. |
| `src/text-to-json/МодульФормы.bsl` | Educational data processor "Extract details and line items from email or invoice text to JSON". Displays JSON on the form for human review; never writes automatically to 1C documents. |
| `docs/build-epf.md` | Step-by-step guide to building `.epf` in 1C Configurator 8.3+ (no binary `.epf` files are committed). |
| `scripts/validate_bsl.py` | Offline local BSL validator: checks UTF-8 encoding, ensures requests target only `https://getheli.ru`, verifies no hardcoded keys or third-party domains, and checks for `ЗащищенноеСоединениеOpenSSL`. |

Base 1C folder in the main examples repository: [Solentica/heli-examples/1c](https://github.com/Solentica/heli-examples/tree/main/1c).

---

## Quick Start

1. Get your `sk-heli-...` key in 30 seconds and confirm your email to access [13 free `:free` models](https://getheli.ru/free?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).
2. Run the local offline validator:
```bash
python3 scripts/validate_bsl.py

```


3. Build the `.epf` external data processor in 1C Configurator 8.3+ following `docs/build-epf.md`.
4. Open the `.epf` in a test infobase, paste `sk-heli-...` into the password field, and run a test prompt on `google/gemma-4-26b-a4b-it:free`.

### Production Pricing Example

For production workloads beyond `:free` limits, switch to a paid model — for example, `deepseek/deepseek-v4-flash` at **11.5 / 22.5 ₽** per 1M input/output tokens (verified 28.12.2026). See current pricing in the [Heli models catalog](https://getheli.ru/models?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

---

## Error Handling & Key Security

The `sk-heli-...` key is sent only in the `Authorization: Bearer ...` header and is never written to the 1C event log, database, or error messages.

| Code / Case | Cause | Action |
| --- | --- | --- |
| `401` | Invalid or revoked `sk-heli-...` key | Check the key in the password field and its status in your dashboard. |
| `402` | Zero balance when calling a paid model | Top up (from 100 ₽ via card/SBP or from 1 000 ₽ via invoice) or switch to a `:free` model. |
| `429` | Rate limit reached (`:free`: 10/min, 100/day) | Back off and retry, or switch to a paid model. |
| 60 s timeout | Long generation or network latency | Trim input length / `max_tokens` or pick a faster model. |

---

## Honest Limitations

> **Testing status:** the code passed static checks via `scripts/validate_bsl.py`, but **has not been tested on a live 1C:Enterprise 8.3+ platform**. Always verify the `.epf` build in a test infobase before deploying to production.

> **152-FZ compliance:** do not pass personal data of clients or employees in prompts without a legal basis. Anonymize names, phone numbers, individual tax IDs, and passport details before sending requests.

---

## Test Prompts Without Code — Heli Studio

Debug prompts in the browser before moving them into BSL using **Heli Studio** — no VPN required, with upfront cost estimation in RUB: [Heli Studio: chat, images, video, and audio](https://getheli.ru/blog/studiya-heli-chat-kartinki-video-audio?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

Full integration guide (RU): [1C AI API integration](https://getheli.ru/blog/1c-ai-api-integraciya?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

---

## Deployment Options

* **DIY (API):** 1C templates — [getheli.ru/templates/1c](https://getheli.ru/templates/1c?utm_source=github&utm_medium=readme&utm_campaign=1c-heli); business billing (invoices, acts, EDO) — [getheli.ru/business](https://getheli.ru/business?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).
* **No-code (desktop assistant):** [Heli bot](https://getheli.ru/bot?utm_source=github&utm_medium=readme&utm_campaign=1c-heli) — works without VPN and connects, for example, to 1C, amoCRM, Bitrix24, MoySklad, email, and any other software (390 / 1 490 / 3 990 ₽/mo).
* **Turnkey implementation:** official implementation partner — [Solentica](https://solentica.agency/?utm_source=github&utm_medium=readme&utm_campaign=1c-heli).

## License

MIT

Powered by Heli
