# Проектирование базы данных

Сущности:
- **users** (1:M books; 1:M exchange_requests как отправитель и получатель; 1:M reviews; 1:M wishlist_items)
- **categories** (1:M books)
- **books** (M:1 users, M:1 categories; 1:M reviews; 1:M wishlist_items)
- **cart_items** (M:1 users, M:1 books; уникальная пара user_id + book_id)
- **exchange_requests** (M:1 users requester, M:1 users receiver, M:1 books requested_book; необязательная offered_book)
- **reviews** (M:1 users, M:1 books; уникальная пара user_id + book_id; рейтинг от 1 до 5)
- **wishlist_items** (M:1 users, M:1 books; уникальная пара user_id + book_id)

Связи:
```mermaid
erDiagram
    USERS ||--o{ BOOKS : owns
    CATEGORIES ||--o{ BOOKS : groups
    USERS ||--o{ CART_ITEMS : has
    BOOKS ||--o{ CART_ITEMS : selected
    USERS ||--o{ EXCHANGE_REQUESTS : sends
    USERS ||--o{ EXCHANGE_REQUESTS : receives
    BOOKS ||--o{ EXCHANGE_REQUESTS : requested
    BOOKS o|--o{ EXCHANGE_REQUESTS : offered
    USERS ||--o{ REVIEWS : writes
    BOOKS ||--o{ REVIEWS : receives
    USERS ||--o{ WISHLIST_ITEMS : saves
    BOOKS ||--o{ WISHLIST_ITEMS : saved
```

Статусы заявки: `pending`, `accepted`, `rejected`.
Роли: `buyer` (покупатель) и `admin` (администратор). Административные маршруты проверяют роль на сервере.
