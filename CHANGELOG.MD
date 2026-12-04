## [Unreleased]
### Added
- Интеграция с Go Email Worker: контракт задачи письма и публикация persistent-сообщений в RabbitMQ.
- Настройки подтверждения email, подписанные токены с ограниченным сроком действия и формирование ссылок.
- Страница `GET /confirm-email` и endpoint `POST /confirm-email` с атомарным подтверждением адреса.
- Авторизованный endpoint повторной отправки `POST /resend-email-confirmation` с CSRF-проверкой и получателем из БД.
- При попытке входа с верным паролем и неподтверждённым email показывается страница `GET /login/confirm-email`. Временная сессия действует 10 минут и позволяет запросить новое письмо через `POST /login/resend-email-confirmation` с CSRF-проверкой.
- Публикация письма после сохранения учётных данных; ответ API сообщает, получено ли подтверждение публикации.
- Ручка для частичного обновления настроек аффирмаций пользователя ([PR #20](https://github.com/mksmin/api-backend/pull/20))
- Ручка для обновления аффирмаций пользователя ([Issue #17](https://github.com/mksmin/api-backend/issues/17), [PR #21](https://github.com/mksmin/api-backend/pull/21))
- S3 сервис для загрузки файлов ([PR #22](https://github.com/mksmin/api-backend/pull/22))
- Проверка изображений и ссылок ([PR #23](https://github.com/mksmin/api-backend/pull/23))

### Changed
- Новые адреса сохраняются с `email_verified_at=None`; вход по email доступен после подтверждения адреса.
- Для общего FastStream-брокера включены publisher confirms и ошибки при возврате сообщений без маршрута.
- Updated logging format: CustomFormatter with colored output and improved HTTP request parsing. ([PR #18](https://github.com/mksmin/api-backend/pull/18))
