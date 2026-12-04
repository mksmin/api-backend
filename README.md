# FastAPI backend app

Приложение для бэкенда личных проектов

[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Code style: Black](https://img.shields.io/badge/Code%20style-Black-000000?style=for-the-badge&logo=python&logoColor=white)](https://github.com/psf/black)
[![Lint: Ruff](https://img.shields.io/badge/Lint-Ruff-2b9348?style=for-the-badge&logo=python&logoColor=white)](https://github.com/astral-sh/ruff-action)
[![Type checking: mypy](https://img.shields.io/badge/Type%20checking-mypy-007ec6?style=for-the-badge&logo=python&logoColor=white)](https://github.com/python/mypy)
[![Dependencies: Poetry](https://img.shields.io/badge/dependencies-Poetry-8A2BE2?style=for-the-badge&logo=python&logoColor=white)](https://github.com/python-poetry/poetry)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-555555?style=for-the-badge&logo=python&logoColor=white)](https://github.com/pre-commit/pre-commit)


---

## Запуск с помощью systemctl

1. Создать файл сервиса:

```bash
sudo cp api-app.template.service /etc/systemd/system/api-app.service
```

2. Отредактировать файл сервиса, подставив свои значения
    * Указать `User`, `Group`, `WorkingDirectory`
    * Найти строку `ExecStart=` и заменить путь к Python на свой

Получить путь к интерпретатору Poetry

```bash
poetry run which python
```

Затем заменить строку `ExecStart=` примерно на:

```bash
ExecStart=/home/LINUX_USER/.cache/pypoetry/virtualenvs/PROJECT_ENV_NAME_FROM_POETRY/bin/python app/run.py
```

3. Применить изменения и запустить сервис

```bash
sudo systemctl daemon-reload
sudo systemctl enable api-app.service
sudo systemctl start api-app.service
```

4. Проверить статус

```bash
sudo systemctl status api-app.service
```

5. Посмотреть логи

```bash
sudo journalctl -u api-app -f
```

## Подтверждение email

После добавления email и пароля адрес сохраняется неподтверждённым. Бэкенд публикует задачу в RabbitMQ, а отдельный Go-сервис Email Worker отправляет письмо через Yandex Cloud Postbox.

Бэкенд и Worker должны использовать один брокер, vhost и очередь `email.send`. FastStream объявляет durable-очередь, публикует persistent-сообщения и ожидает подтверждение брокера.

### Настройки

В `app/.env` задаются:

```dotenv
API_CONFIG__EMAIL_CONFIRMATION__BASE_URL=http://localhost:8000
API_CONFIG__EMAIL_CONFIRMATION__TOKEN_TTL_SECONDS=3600
API_CONFIG__EMAIL_CONFIRMATION__SECRET=REPLACE_WITH_GENERATED_SECRET
```

`BASE_URL` — публичный адрес бэкенда, на котором открывается страница `/confirm-email`. На сервере используется адрес с HTTPS. Секрет должен содержать не менее 32 символов, храниться вне Git и сохраняться между перезапусками. Смена секрета делает ранее выданные ссылки недействительными.

Настройки RabbitMQ берутся из существующего раздела `settings.rabbit`. Подключение создаётся в lifespan приложения.

### Маршруты

| Метод и путь | Назначение |
| --- | --- |
| `POST /create-credentials` | Сохранение email и пароля, публикация письма подтверждения |
| `GET /confirm-email` | Страница подтверждения из письма |
| `POST /confirm-email` | Проверка токена из JSON `{"token": "..."}` и подтверждение адреса |
| `POST /resend-email-confirmation` | Повторная отправка на сохранённый адрес текущего пользователя |
| `GET /login/confirm-email` | Страница ожидания подтверждения после попытки входа |
| `POST /login/resend-email-confirmation` | Повторная отправка письма по временной сессии |

Создание логина и повторная отправка из профиля требуют авторизации и поля `token_key` для CSRF-проверки. В обоих сценариях повторной отправки адрес берётся из базы.

Если пароль верный, а почта ещё не подтверждена, вход возвращает `403` с кодом `email_not_confirmed` и сохраняет временное состояние в сессии на 10 минут. Форма входа переводит пользователя на `/login/confirm-email`. На этой странице можно запросить новое письмо через `POST /login/resend-email-confirmation` с полем `token_key` в теле `application/x-www-form-urlencoded`. Без действующей временной сессии страница возвращает на вход, а запрос повторной отправки получает `401`. После подтверждения адреса пользователь входит обычным способом.

После создания логина возвращается `201` с полями `email_confirmed=false` и `confirmation_email_queued`. Значение `true` означает, что RabbitMQ подтвердил публикацию. При `false` учётные данные уже сохранены, но подтверждение публикации не получено; письмо можно запросить повторно из профиля.

Повторная отправка возвращает `202` при успешной публикации, `409` при отсутствии адреса или уже подтверждённом email и `503` при недоступности RabbitMQ или ошибке публикации.

Токен привязан к пользователю и адресу, подписан ItsDangerous и ограничен сроком действия. Ссылка передаёт его во фрагменте `#token=...`; JavaScript страницы отправляет токен в теле POST после нажатия кнопки.

Успешное подтверждение возвращает `204`. Повреждённая, просроченная или использованная ссылка даёт `400`. После подтверждения повторное обновление записи запрещено условием `email_verified_at IS NULL`. Повторная отправка не отзывает предыдущие ссылки: они действуют до истечения срока или подтверждения адреса.

Шаблоны страниц и профиля находятся в проекте `api-frontend`. Для повторной отправки со страницы входа нужны обновлённые шаблоны и бэкенд с маршрутами `/login/confirm-email` и `/login/resend-email-confirmation`.

## Extra

Генерация секретов

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
