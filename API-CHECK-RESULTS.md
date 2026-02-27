# Пункт 1: проверка GraphQL по подсайтам

Дата проверки: 2026-02-27.  
Скрипт: `check_sites_graphql.py` (тот же запрос, что в `fetch_news.py`: последние N эксклюзивов).

## Результаты

| Сайт | Base URL | GraphQL URL | Статус | Примечание |
|------|---------|-------------|--------|------------|
| **ru** | https://metaratings.ru | https://metaratings.ru/graphql | ✅ OK | Данные есть, схема совпадает. |
| **by** | https://metaratings.by | https://metaratings.by/graphql | ❌ FAIL | HTTP 200, но ответ — HTML (антибот/noindex), не JSON. GraphQL по этому URL недоступен или запрос блокируется. |
| **mma** | https://mma.metaratings.ru | https://mma.metaratings.ru/graphql | ✅ OK | Данные есть, схема совпадает. |
| **cybersport** | https://cybersport.metaratings.ru | https://cybersport.metaratings.ru/graphql | ✅ OK | Данные есть, схема совпадает. |
| **kz** | https://meta-ratings.kz | https://meta-ratings.kz/graphql | ✅ OK | Данные есть, схема совпадает. |

## Выводы

1. **Четыре из пяти** подсайтов отдают эксклюзивы по тому же GraphQL-запросу (те же поля `id`, `name`, `url`). Для мульти-сайтового бота можно использовать один и тот же код с конфигом `base_url` + `graphql_url` для ru, mma, cybersport, kz.
2. **metaratings.by** в текущем виде по `/graphql` не отдаёт JSON (приходит HTML-страница, возможно антибот или редирект). Варианты:
   - уточнить у владельцев .by, есть ли отдельный GraphQL/API для эксклюзивов и какой URL/ключи использовать;
   - либо временно не включать .by в автоматическую выгрузку до появления стабильного API.

Повторная проверка: `python3 check_sites_graphql.py`.
