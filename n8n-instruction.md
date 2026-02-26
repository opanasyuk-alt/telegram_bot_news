# Инструкция: эксклюзивы Metaratings в n8n

Как настроить в n8n отправку эксклюзивов в Telegram: команды бота, рассылку новых эксклюзивов и ежедневную подборку.

---

## Что понадобится

- Токен Telegram-бота (например, @Metaratings_editor_bot). В n8n: Credentials → Create → Telegram API.
- Chat ID чата/канала для ежедневной рассылки (для «каждого нового» и команд — не нужен, бот отвечает в тот чат, откуда пришло сообщение).

---

## 1. Credentials: Telegram

1. В n8n: **Credentials** (или в узле Telegram — Add Credential).
2. **Create New** → тип **Telegram API**.
3. Поле **Access Token**: вставить токен бота (из BotFather).
4. Сохранить.

---

## 2. Воркфлоу: ответы на команды бота (/exclusives5, /exclusives10, /day)

Один воркфлоу с триггером «пришло сообщение в Telegram» и разветвлением по тексту команды.

**Шаги:**

1. **Trigger: Telegram Trigger**
   - Подключить созданный Telegram credential.
   - Updates: «Message».
   - При сохранении и активации воркфлоу в BotFather нужно отключить других ботов с этим токеном или использовать webhook только для n8n.

2. **Узел Switch (или IF)** по полю `{{ $json.message.text }}`:
   - ветка 1: `text` равен `/exclusives5`
   - ветка 2: `text` равен `/exclusives10`
   - ветка 3: `text` равен `/day`
   - (при желании добавить ветки для `/start`, `/subscribe`, `/unsubscribe` — см. ниже)

3. **Для каждой ветки — HTTP Request** к Metaratings:

   - **Method**: POST  
   - **URL**: `https://metaratings.ru/graphql`  
   - **Headers**:  
     - `Content-Type`: `application/json`  
     - `User-Agent`: `Mozilla/5.0`  
   - **Body (JSON)**:

   **Для /exclusives5 и /exclusives10** (менять только `first`):

   ```json
   {
     "query": "query NewsList($first: Int!, $exclusive: Boolean, $orderBy: [QueryNewsOrderByOrderByClause!]) { news(first: $first, exclusive: $exclusive, orderBy: $orderBy) { data { id name url } } }",
     "variables": {
       "first": 5,
       "exclusive": true,
       "orderBy": [{ "column": "PUBLICATION_DATE", "order": "DESC" }]
     }
   }
   ```

   Для «10» поставить `"first": 10`.

   **Для /day** эксклюзивы за день через пагинацию сложнее; проще один раз запросить последние 50 и отфильтровать по дате (см. п. 4 ниже).

4. **После HTTP Request — Code (или Set)** чтобы из ответа собрать текст:
   - из `$json.data.news.data` взять массив;
   - для каждого элемента: `name` + перенос строки + `https://metaratings.ru` + `url` (если url не начинается с http);
   - склеить в одну строку, например: «Эксклюзивы Metaratings\n\n» + пункты «• {name}\n{link}\n».

5. **Узел Telegram: Send Message**
   - Chat ID: `{{ $('Telegram Trigger').item.json.message.chat.id }}`
   - Text: собранный текст из шага 4.
   - Parse Mode: HTML (если используете теги) или без разметки.

Повторить цепочку (HTTP → Code → Send Message) для каждой команды или вынести сборку текста в один общий узел после Switch.

---

## 3. Воркфлоу: «каждый новый эксклюзив» (раз в 5 минут)

1. **Trigger: Schedule Trigger (Cron)**
   - Интервал: каждые 5 минут, например `*/5 * * * *`.

2. **HTTP Request** — как выше, запрос последних 10–15 эксклюзивов (`first: 15`), `exclusive: true`.

3. **Код или узел для сравнения с последним отправленным:**
   - Где-то хранить последний отправленный `id` (например, в **n8n key-value store** или внешней переменной/файле).
   - Взять из ответа первый элемент (самый свежий), его `id`.
   - Если этот `id` не равен сохранённому — значит есть новые. Пройти по элементам от нового к старому, пока не дойдёте до сохранённого `id`; все до него — «новые».

4. Для каждого нового эксклюзива:
   - **Telegram: Send Message** в нужный chat_id (или список chat_id из хранилища «подписчиков»).
   - Текст: заголовок + ссылка (как в п. 2.4).

5. После отправки обновить сохранённый «последний id» на самый новый из отправленных.

Если в n8n нет удобного хранилища — можно использовать глобальные переменные workflow или отдельный простой HTTP-сервис для хранения одного значения.

---

## 4. Воркфлоу: ежедневная подборка в 21:30

1. **Trigger: Schedule Trigger**
   - Cron: `30 21 * * *` (21:30 каждый день; при необходимости поправить под часовой пояс сервера n8n).

2. **Сегодняшняя дата** (в формате YYYY-MM-DD). В Code:  
   `new Date().toISOString().slice(0,10)` или с учётом Москвы, если n8n в UTC: сдвиг +3 часа и взять дату.

3. **HTTP Request** к GraphQL — последние 50 эксклюзивов с полем `publication_date` (как в п. 2, но в query добавить `publication_date` в `data`).

4. **Code:** отфильтровать элементы, у которых `publication_date` начинается с сегодняшней даты; собрать текст: «Добрый вечер, коллеги! Подборка наших эксклюзивов по итогам дня:\n\n» + список «• {name}\n{link}\n».

5. **Telegram: Send Message**
   - Chat ID: ваш фиксированный chat_id (чат или канал).
   - Text: собранный текст. Если длина > 4096 — разбить на несколько сообщений.

---

## 5. Команды /start, /subscribe, /unsubscribe (по желанию)

- **/start** — в ветке Switch по `message.text === '/start'` отправить фиксированный текст с описанием команд (как в текущем боте).
- **/subscribe** — добавить `chat_id` в хранилище «подписчиков» (то же, откуда читаете в п. 3 при рассылке новых).
- **/unsubscribe** — удалить этот `chat_id` из хранилища.

Хранилище подписчиков в n8n можно реализовать через ключ-значение (если есть) или через внешний сервис/базу.

---

## 6. Webhook вместо Long Polling (если n8n так настроен)

Если n8n принимает webhook от Telegram:

1. В BotFather: `/setwebhook` и указать URL вида `https://ваш-n8n.com/webhook/xxx` (URL выдаёт n8n при создании Webhook-узла).
2. В воркфлоу первый узел — **Webhook** (Trigger), входящие данные = обновление от Telegram.
3. Дальше так же: разбор `body.message.text`, Switch по командам, HTTP к Metaratings, сборка текста, Telegram Send Message.

---

## Краткий чеклист

- [ ] Создать Telegram credential с токеном бота.
- [ ] Воркфлоу «Команды»: Telegram Trigger → Switch по тексту → HTTP Request (GraphQL) → сборка текста → Send Message в `chat.id`.
- [ ] Воркфлоу «Новые эксклюзивы»: Schedule 5 мин → HTTP → сравнение с последним id → Send Message подписчикам → обновить последний id.
- [ ] Воркфлоу «Подборка за день»: Schedule 21:30 → дата → HTTP → фильтр по дате → сборка текста → Send Message в фиксированный chat_id.
- [ ] При использовании webhook — выставить его в BotFather на URL n8n.

Готовый JSON воркфлоу в этом репозитории не приложен: структура n8n зависит от версии и типа нод. Этой инструкции достаточно, чтобы воспроизвести логику в интерфейсе n8n.
