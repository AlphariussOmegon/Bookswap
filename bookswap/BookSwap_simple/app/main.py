from pathlib import Path
from html import escape
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import urlencode
from urllib.request import Request as URLRequest, urlopen
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.database import Base, engine, SessionLocal
from app.models import Category, Book, User
from app.routers.api import router as api_router
from app.routers.pages import router as pages_router
from app.security import decode_access_token

app = FastAPI(title="BookSwap API", description="Платформа для онлайн-обмена книгами", version="2.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(api_router)
app.include_router(pages_router)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DEFAULT_CATEGORIES = [
    ("Художественная литература", "Романы, рассказы и классика"),
    ("Научная литература", "Научные и научно-популярные книги"),
    ("Учебники", "Учебная и методическая литература"),
    ("Фантастика", "Фантастика и фэнтези"),
    ("Детская литература", "Книги для детей"),
    ("Бизнес", "Менеджмент, финансы и предпринимательство"),
    ("История", "Исторические исследования и биографии"),
]

# Для демонстрации каталог автоматически наполняется книгами при первом запуске.
DEMO_BOOKS = [
    ("1984", "Джордж Оруэлл", "Художественная литература", 2500, "Антиутопический роман о мире тотального контроля."),
    ("Преступление и наказание", "Фёдор Достоевский", "Художественная литература", 3000, "Классический роман о нравственном выборе и ответственности."),
    ("Мастер и Маргарита", "Михаил Булгаков", "Художественная литература", 3500, "Роман о любви, добре, зле и свободе."),
    ("Великий Гэтсби", "Фрэнсис Скотт Фицджеральд", "Художественная литература", 2200, "Роман о мечте, богатстве и обществе."),
    ("Три товарища", "Эрих Мария Ремарк", "Художественная литература", 2800, "История дружбы, любви и жизни после войны."),
    ("Гарри Поттер и философский камень", "Джоан Роулинг", "Фантастика", 4000, "Первая книга о приключениях юного волшебника."),
    ("Хоббит, или Туда и обратно", "Джон Рональд Руэл Толкин", "Фантастика", 3200, "Приключенческая история о путешествии Бильбо Бэггинса."),
    ("Маленький принц", "Антуан де Сент-Экзюпери", "Детская литература", 1800, "Философская сказка о дружбе и ответственности."),
    ("Краткая история времени", "Стивен Хокинг", "Научная литература", 3500, "Популярное изложение вопросов космологии."),
    ("Sapiens. Краткая история человечества", "Юваль Ной Харари", "Научная литература", 4500, "Книга об истории и развитии человеческого общества."),
    ("Python. К вершинам мастерства", "Эрик Мэтиз", "Учебники", 5000, "Практическое руководство по программированию на Python."),
    ("Введение в алгоритмы", "Томас Кормен и др.", "Учебники", 6000, "Учебник по алгоритмам и структурам данных."),
    ("Цветы для Элджернона", "Дэниел Киз", "Художественная литература", 2700, "Роман о человеческом сознании и сострадании."),
    ("451 градус по Фаренгейту", "Рэй Брэдбери", "Фантастика", 2600, "Антиутопия о запрете книг и свободе мысли."),
    ("Дюна", "Фрэнк Герберт", "Фантастика", 4200, "Научно-фантастическая история о планете Арракис."),
    ("Властелин колец", "Джон Рональд Руэл Толкин", "Фантастика", 5200, "Эпическое путешествие ради уничтожения Кольца."),
    ("Человек в поисках смысла", "Виктор Франкл", "Научная литература", 2900, "Размышления о смысле жизни и стойкости человека."),
    ("Думай медленно… решай быстро", "Даниэль Канеман", "Бизнес", 4800, "Исследование мышления и принятия решений."),
    ("Богатый папа, бедный папа", "Роберт Кийосаки", "Бизнес", 3300, "Популярная книга о финансовой грамотности."),
    ("Краткая история почти всего на свете", "Билл Брайсон", "Научная литература", 3900, "Познавательный рассказ о науке и мире."),
    ("Психология влияния", "Роберт Чалдини", "Бизнес", 3700, "Книга о принципах убеждения и социального влияния."),
    ("Государь", "Никколо Макиавелли", "История", 2400, "Классический трактат о власти и политике."),
    ("Шантарам", "Грегори Дэвид Робертс", "Художественная литература", 4300, "Роман о приключениях и поиске себя."),
    ("Вокруг света за 80 дней", "Жюль Верн", "Детская литература", 2100, "Приключенческий роман о кругосветном путешествии."),
    ("Алиса в Стране чудес", "Льюис Кэрролл", "Детская литература", 1900, "Сказочная история о необычном мире."),
    ("История Казахстана", "Коллектив авторов", "История", 3100, "Учебное издание об истории Казахстана."),
    ("Чистый код", "Роберт Мартин", "Учебники", 5500, "Практические принципы написания понятного программного кода."),
    ("Искусство войны", "Сунь-цзы", "История", 2300, "Классический трактат о стратегии."),
    ("Маленькие женщины", "Луиза Мэй Олкотт", "Художественная литература", 2800, "История взросления четырёх сестёр."),
    ("Космос", "Карл Саган", "Научная литература", 4100, "Путешествие по истории астрономии и науки."),
]


def download_real_cover(title: str, author: str) -> str | None:
    """Ищет настоящую обложку в Google Books, затем в Open Library и сохраняет локально."""
    digest = hashlib.md5(f"{title}|{author}".encode("utf-8")).hexdigest()
    folder = Path("app/static/covers")
    folder.mkdir(parents=True, exist_ok=True)

    # Уже загруженная локальная обложка не требует повторного обращения к API.
    for suffix in ("jpg", "jpeg", "png", "webp"):
        cached = folder / f"book_{digest}.{suffix}"
        if cached.exists() and cached.stat().st_size > 1000:
            return f"/static/covers/{cached.name}"

    candidates = []
    headers = {"User-Agent": "BookSwap/1.0 (educational book exchange project)"}

    # Google Books: ищем несколько результатов, чтобы не брать случайную книгу.
    try:
        query = urlencode({"q": f'intitle:{title} inauthor:{author}', "maxResults": 5, "printType": "books"})
        req = URLRequest(f"https://www.googleapis.com/books/v1/volumes?{query}", headers=headers)
        with urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        for item in data.get("items", []):
            info = item.get("volumeInfo", {})
            links = info.get("imageLinks", {})
            image = links.get("extraLarge") or links.get("large") or links.get("medium") or links.get("small") or links.get("thumbnail")
            if image:
                candidates.append(image.replace("http://", "https://").replace("&edge=curl", ""))
    except Exception:
        pass

    # Резервный источник: Open Library Search API.
    try:
        query = urlencode({"title": title, "author": author, "limit": 5, "fields": "title,author_name,cover_i"})
        req = URLRequest(f"https://openlibrary.org/search.json?{query}", headers=headers)
        with urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        for item in data.get("docs", []):
            cover_id = item.get("cover_i")
            if cover_id:
                candidates.append(f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg")
    except Exception:
        pass

    for image_url in candidates:
        try:
            image_req = URLRequest(image_url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(image_req, timeout=10) as response:
                image_data = response.read()
                content_type = response.headers.get("Content-Type", "")
            if not image_data or len(image_data) < 1500 or not content_type.startswith("image/"):
                continue
            suffix = "png" if "png" in content_type else "webp" if "webp" in content_type else "jpg"
            target = folder / f"book_{digest}.{suffix}"
            target.write_bytes(image_data)
            return f"/static/covers/{target.name}"
        except Exception:
            continue
    return None


def make_cover(title: str, author: str) -> str:
    digest = hashlib.md5(title.encode("utf-8")).hexdigest()
    colors = ["#315c75", "#6d526f", "#55705a", "#986b45", "#465b85", "#8a5555"]
    color = colors[int(digest[:2], 16) % len(colors)]
    words = title.split()
    lines, line = [], ""
    for word in words:
        if len(line) + len(word) > 18:
            lines.append(line); line = word
        else:
            line = (line + " " + word).strip()
    if line: lines.append(line)
    lines = lines[:5]
    title_svg = "".join(f'<text x="50%" y="{145+i*42}" text-anchor="middle" font-size="27" font-weight="bold">{escape(x)}</text>' for i, x in enumerate(lines))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="600" viewBox="0 0 420 600"><rect width="420" height="600" fill="{color}"/><rect x="20" y="20" width="380" height="560" fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="3"/><circle cx="210" cy="440" r="105" fill="#ffffff" opacity=".08"/><text x="50%" y="75" text-anchor="middle" fill="#ffffff" font-size="18" letter-spacing="5">BOOKSWAP</text><g fill="#ffffff">{title_svg}</g><text x="50%" y="520" text-anchor="middle" fill="#ffffff" font-size="18">{escape(author[:38])}</text></svg>'''
    folder = Path("app/static/covers")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{digest}.svg"
    if not path.exists(): path.write_text(svg, encoding="utf-8")
    return f"/static/covers/{digest}.svg"

@app.middleware("http")
async def account_and_language_context(request: Request, call_next):
    request.state.current_user = None
    token = request.cookies.get("access_token")
    if token:
        subject = decode_access_token(token)
        if subject:
            db = SessionLocal()
            try:
                request.state.current_user = db.query(User).filter(User.email == subject).first()
            finally:
                db.close()
    response = await call_next(request)
    return response

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        categories = {}
        for name, description in DEFAULT_CATEGORIES:
            category = db.query(Category).filter(Category.name == name).first()
            if category is None:
                category = Category(name=name, description=description); db.add(category); db.flush()
            categories[name] = category
        demo_user = db.query(User).filter(User.username == "bookswap_demo").first()
        if demo_user is None:
            demo_user = User(username="bookswap_demo", email="bookswap_demo@example.com", password_hash=pwd_context.hash("Demo12345"), role="buyer")
            db.add(demo_user); db.flush()
        admin = db.query(User).filter(User.email == "admin@bookswap.local").first()
        if admin is None:
            admin = User(username="admin", email="admin@bookswap.local", password_hash=pwd_context.hash("Admin12345"), role="admin")
            db.add(admin); db.flush()
        # Загружаем обложки параллельно, чтобы первый запуск не занимал слишком много времени.
        with ThreadPoolExecutor(max_workers=8) as pool:
            cover_jobs = { (title, author): pool.submit(download_real_cover, title, author)
                           for title, author, *_ in DEMO_BOOKS }
            for title, author, category_name, value, description in DEMO_BOOKS:
                book = db.query(Book).filter(Book.title == title, Book.author == author).first()
                try:
                    cover = cover_jobs[(title, author)].result() or "/static/covers/default.svg"
                except Exception:
                    cover = "/static/covers/default.svg"
                if book is None:
                    db.add(Book(title=title, author=author, description=description, condition="Хорошее", estimated_value=value,
                                image_url=cover, is_available=True, category_id=categories[category_name].id, owner_id=demo_user.id))
                elif cover != "/static/covers/default.svg":
                    # Для существующих книг также сохраняем найденные настоящие обложки локально.
                    book.image_url = cover
                elif not book.image_url:
                    book.image_url = "/static/covers/default.svg"
        db.commit()
    except Exception:
        db.rollback(); raise
    finally:
        db.close()

@app.get("/health")
def health():
    return {"status": "ok", "service": "BookSwap"}
