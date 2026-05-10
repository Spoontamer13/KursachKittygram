# Kittygram Family Tree API

## Описание

Курсовой проект по дисциплине «Интеграция и управление приложениями на удаленном сервере».

Тема: **«Проектирование и реализация серверной части проекта Kittygram для поддержки пользовательского сценария “Семейное древо котов”»**.

Система позволяет хранить карточки котов, связывать их отношениями родитель-потомок, получать семейное древо, предков, потомков, братьев и сестер. Дополнительно реализован frontend-интерфейс на `/` для демонстрации работы API.

## Стек

Python 3.12+, Django 5.x, Django REST Framework, PostgreSQL, Docker Compose, Djoser + SimpleJWT, drf-spectacular, django-filter, django-environ, Django tests.

## Возможности

- JWT-регистрация и вход.
- CRUD карточек котов.
- CRUD родственных связей между котами.
- Защита от связи «кот является родителем самого себя».
- Защита от циклов в семейном древе.
- Получение family tree, ancestors, descendants, siblings.
- Фильтрация, поиск, сортировка и пагинация.
- Swagger/Redoc.
- Django admin.
- Seed command с демо-данными.
- Postman collection.
- Frontend на `http://localhost:8000/`.

## Роли

| Роль | Права |
|---|---|
| Guest | Смотреть публичных котов и публичные связи |
| User | Создавать своих котов, редактировать своих котов, создавать связи |
| Admin/staff | Управлять всеми котами и всеми связями |

## Модель данных

| Модель | Поля | Ограничения |
|---|---|---|
| User | username, email, first_name, last_name, role | role: user, organizer, admin |
| Cat | name, slug, owner, breed, color, gender, birth_date, bio, photo, is_public | slug уникален |
| CatRelation | parent, child, relation_type, created_by, created_at | unique(parent, child), parent != child, запрет циклов |

## API endpoints

| URL | Method | Назначение | Права |
|---|---|---|---|
| `/api/auth/users/` | POST | Регистрация | Guest |
| `/api/auth/jwt/create/` | POST | Получение JWT | Guest |
| `/api/auth/jwt/refresh/` | POST | Обновление JWT | Guest |
| `/api/users/me/` | GET | Профиль текущего пользователя | Auth |
| `/api/cats/` | GET | Список котов | Any |
| `/api/cats/` | POST | Создание кота | Auth |
| `/api/cats/{slug}/` | GET/PATCH/DELETE | Детали, изменение, удаление кота | Read any, write owner/admin |
| `/api/cats/{slug}/family-tree/` | GET | Семейное древо кота | Any |
| `/api/cats/{slug}/ancestors/` | GET | Предки кота | Any |
| `/api/cats/{slug}/descendants/` | GET | Потомки кота | Any |
| `/api/cats/{slug}/siblings/` | GET | Братья и сестры | Any |
| `/api/cat-relations/` | GET | Список связей | Any |
| `/api/cat-relations/` | POST | Создание связи | Auth |
| `/api/cat-relations/{id}/` | GET/PATCH/DELETE | Детали, изменение, удаление связи | Read any, write owner/admin |

Фильтры `cats`: `owner`, `breed`, `gender`, `is_public`, `search`, `ordering`.

Фильтры `cat-relations`: `parent`, `child`, `relation_type`.

## Примеры JSON

Создание кота:

```json
{
  "name": "Луна",
  "slug": "luna",
  "breed": "Мейн-кун",
  "color": "серебристый табби",
  "gender": "female",
  "birth_date": "2021-06-20",
  "bio": "Дочь Марты и Барса",
  "is_public": true
}
```

Создание связи:

```json
{
  "parent": 1,
  "child": 3,
  "relation_type": "mother"
}
```

Ответ `/api/cats/luna/family-tree/`:

```json
{
  "cat": {"name": "Луна", "slug": "luna"},
  "parents": [],
  "children": [],
  "siblings": [],
  "ancestors": [],
  "descendants": []
}
```

## Запуск через Docker

```bash
cp .env.example .env
docker compose up --build
```

Применить миграции и создать демо-данные:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_kittygram
```

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_kittygram
python manage.py runserver
```

## Демо-пользователи

| Username | Password | Роль |
|---|---|---|
| admin | admin12345 | admin/staff |
| breeder | breeder12345 | organizer |
| catlover | catlover12345 | user |

## Тестирование

```bash
python manage.py test --settings=config.settings.test
```

Покрыто:

- создание кота владельцем;
- запрет создания кота гостем;
- создание parent-child связи;
- запрет parent == child;
- запрет циклов в древе;
- получение family tree;
- owner-only редактирование кота;
- доступ admin к любому коту.

## Swagger/Redoc

- Schema: `http://localhost:8000/api/schema/`
- Swagger: `http://localhost:8000/api/docs/swagger/`
- Redoc: `http://localhost:8000/api/docs/redoc/`

## Mermaid Use Case

```mermaid
flowchart LR
  Guest --> ViewCats["Просмотреть котов"]
  Guest --> ViewTree["Просмотреть семейное древо"]
  User --> CreateCat["Создать кота"]
  User --> EditOwn["Редактировать своего кота"]
  User --> CreateRelation["Создать родственную связь"]
  User --> ViewTree
  Admin --> ModerateCats["Модерировать котов"]
  Admin --> ModerateRelations["Модерировать связи"]
```

## Mermaid Deployment

```mermaid
flowchart TB
  Client["Browser / Postman"] -- "HTTP :8000" --> Web["Django DRF + Frontend container"]
  subgraph Docker["Docker network"]
    Web -- "PostgreSQL :5432" --> DB["PostgreSQL container"]
    DB --> Volume["postgres_data volume"]
  end
```
