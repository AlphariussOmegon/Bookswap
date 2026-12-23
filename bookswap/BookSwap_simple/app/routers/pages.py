from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.database import get_db
from app.models import Book, Category, User, CartItem, ExchangeRequest, Review, WishlistItem, Notification, ExchangeMeeting, ExchangeMessage
from app.security import hash_password, verify_password, create_access_token
from app.deps import get_current_user, get_admin

router = APIRouter()
translations = {
    "ru": {
        "home":"Главная", "my_books":"Мои книги", "cart":"Корзина", "requests":"Заявки", "wishlist":"Избранное",
        "login":"Войти", "register":"Регистрация", "logout":"Выйти", "admin":"Администрирование",
        "guest":"Вы не авторизованы", "signed_in":"Вы вошли как", "buyer":"Покупатель", "administrator":"Администратор",
        "welcome":"Добро пожаловать в BookSwap!", "intro":"Здесь можно размещать свои книги и находить книги для обмена.",
        "catalog":"Каталог книг", "search_placeholder":"Введите название или автора", "all_categories":"Все категории", "search":"Поиск",
        "open_book":"Открыть книгу", "previous":"Предыдущая страница", "next":"Следующая страница", "no_books":"Книг пока нет.",
        "value":"Примерная стоимость", "condition":"Состояние", "author":"Автор", "category":"Категория", "description":"Описание",
        "add_wishlist":"В избранное", "remove_wishlist":"Убрать из избранного", "add_cart":"Добавить в корзину обмена",
        "reviews":"Отзывы и оценки", "leave_review":"Оставить отзыв", "rating":"Оценка", "comment":"Комментарий", "send":"Отправить",
        "no_reviews":"Отзывов пока нет.", "wishlist_title":"Избранные книги", "empty_wishlist":"В избранном пока нет книг.",
        "account":"Аккаунт", "email":"Email", "password":"Пароль", "username":"Имя пользователя", "create_account":"Создать аккаунт",
        "admin_panel":"Панель администратора", "books_manage":"Управление книгами", "categories_manage":"Управление категориями",
        "add_book":"Добавить книгу", "edit":"Редактировать", "delete":"Удалить", "save":"Сохранить", "add_category":"Добавить категорию",
        "book_title":"Название книги", "price":"Стоимость (₸)", "image":"Ссылка на изображение", "available":"Доступна для обмена",
        "no_account":"Нет аккаунта?", "has_account":"Уже есть аккаунт?", "signup":"Зарегистрироваться", "signin":"Войти",
        "language":"Язык", "status":"Статус", "owner":"Владелец", "back_catalog":"Вернуться в каталог",
        "my_books_intro":"На этой странице можно добавить книгу, которую вы хотите обменять.", "added_by_me":"Добавленные мной книги", "no_my_books":"Вы пока не добавили ни одной книги.",
        "available_status":"Доступна для обмена", "unavailable_status":"Недоступна", "exchange_hint":"После оформления заявки владелец книги сможет принять или отклонить предложение.",
        "empty_cart":"Корзина пока пуста.", "checkout":"Отправить заявки на обмен", "history_title":"История обменов",
        "sent_to":"Вы отправили заявку пользователю", "request_from":"Заявка от пользователя", "accept":"Принять", "reject":"Отклонить",
        "category_name":"Название категории", "category_description":"Описание категории", "confirm_delete_book":"Удалить книгу?", "confirm_delete_category":"Удалить категорию?",
        "login_to_review":"Войдите, чтобы оставить отзыв.", "login_to_action":"Войдите, чтобы отправить заявку или добавить книгу в избранное.", "no_description":"Описание не добавлено."
    },
    "en": {
        "home":"Home", "my_books":"My books", "cart":"Exchange cart", "requests":"Requests", "wishlist":"Wishlist",
        "login":"Sign in", "register":"Sign up", "logout":"Log out", "admin":"Administration",
        "guest":"You are not signed in", "signed_in":"Signed in as", "buyer":"Buyer", "administrator":"Administrator",
        "welcome":"Welcome to BookSwap!", "intro":"List your books and discover books available for exchange.",
        "catalog":"Book catalog", "search_placeholder":"Enter a title or author", "all_categories":"All categories", "search":"Search",
        "open_book":"View book", "previous":"Previous page", "next":"Next page", "no_books":"No books found.",
        "value":"Estimated value", "condition":"Condition", "author":"Author", "category":"Category", "description":"Description",
        "add_wishlist":"Add to wishlist", "remove_wishlist":"Remove from wishlist", "add_cart":"Add to exchange cart",
        "reviews":"Reviews and ratings", "leave_review":"Write a review", "rating":"Rating", "comment":"Comment", "send":"Submit",
        "no_reviews":"No reviews yet.", "wishlist_title":"My wishlist", "empty_wishlist":"Your wishlist is empty.",
        "account":"Account", "email":"Email", "password":"Password", "username":"Username", "create_account":"Create account",
        "admin_panel":"Administrator panel", "books_manage":"Manage books", "categories_manage":"Manage categories",
        "add_book":"Add book", "edit":"Edit", "delete":"Delete", "save":"Save", "add_category":"Add category",
        "book_title":"Book title", "price":"Price (₸)", "image":"Image URL", "available":"Available for exchange",
        "no_account":"No account?", "has_account":"Already have an account?", "signup":"Sign up", "signin":"Sign in",
        "language":"Language", "status":"Status", "owner":"Owner", "back_catalog":"Back to catalog",
        "my_books_intro":"Add a book that you would like to exchange.", "added_by_me":"Books added by me", "no_my_books":"You have not added any books yet.",
        "available_status":"Available for exchange", "unavailable_status":"Unavailable", "exchange_hint":"After submitting a request, the book owner can accept or decline it.",
        "empty_cart":"Your cart is empty.", "checkout":"Send exchange requests", "history_title":"Exchange history",
        "sent_to":"You sent a request to", "request_from":"Request from", "accept":"Accept", "reject":"Decline",
        "category_name":"Category name", "category_description":"Category description", "confirm_delete_book":"Delete this book?", "confirm_delete_category":"Delete this category?",
        "login_to_review":"Sign in to leave a review.", "login_to_action":"Sign in to send a request or add this book to your wishlist.", "no_description":"No description has been added."
    }
}
def tr(request: Request, key: str):
    lang = request.cookies.get("lang", "ru")
    return translations.get(lang, translations["ru"]).get(key, key)

def add_template_context(request: Request):
    lang = request.cookies.get("lang", "ru")
    return {"current_user": getattr(request.state, "current_user", None), "lang": lang,
            "t": lambda key: translations.get(lang, translations["ru"]).get(key, key)}

templates = Jinja2Templates(directory="app/templates", context_processors=[add_template_context])

@router.get("/language/{lang}")
def change_language(lang: str, request: Request):
    if lang not in ("ru", "en"): raise HTTPException(404, "Language not supported")
    response = RedirectResponse(request.headers.get("referer", "/"), status_code=303)
    response.set_cookie("lang", lang, max_age=60*60*24*365, samesite="lax")
    return response

@router.get("/", response_class=HTMLResponse)
def home(request: Request, q: str | None = None, category_id: str | None = None, page: int = 1, db: Session = Depends(get_db)):
    query = db.query(Book).filter(Book.is_available == True)
    if q: query = query.filter(Book.title.ilike(f"%{q}%") | Book.author.ilike(f"%{q}%"))
    selected_category = int(category_id) if category_id and category_id.isdigit() else None
    if selected_category: query = query.filter(Book.category_id == selected_category)
    total = query.count(); page = max(1, page); pages = max(1, (total + 11) // 12)
    page = min(page, pages)
    books = query.order_by(Book.created_at.desc()).offset((page-1)*12).limit(12).all()
    cats = db.query(Category).order_by(Category.name).all()
    user = getattr(request.state, "current_user", None)
    wishlist_ids = {x.book_id for x in db.query(WishlistItem).filter_by(user_id=user.id).all()} if user else set()
    return templates.TemplateResponse(request=request, name="index.html", context={
        "books": books, "categories": cats, "q": q or "", "category_id": selected_category,
        "page": page, "has_next": page < pages, "has_previous": page > 1, "wishlist_ids": wishlist_ids})

@router.get("/book/{book_id}", response_class=HTMLResponse)
def book_detail(request: Request, book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    avg = db.query(func.avg(Review.rating)).filter(Review.book_id == book_id).scalar()
    count = db.query(Review).filter(Review.book_id == book_id).count()
    user = getattr(request.state, "current_user", None)
    wished = bool(user and db.query(WishlistItem).filter_by(user_id=user.id, book_id=book_id).first())
    return templates.TemplateResponse(request=request, name="book.html", context={"book": book, "average_rating": round(avg or 0, 1), "review_count": count, "wished": wished})

@router.post("/book/{book_id}/review")
def add_review(book_id: int, rating: int = Form(...), comment: str = Form(""), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if rating < 1 or rating > 5: raise HTTPException(400, "Оценка должна быть от 1 до 5")
    if not db.query(Book).filter_by(id=book_id).first(): raise HTTPException(404, "Книга не найдена")
    review = db.query(Review).filter_by(user_id=user.id, book_id=book_id).first()
    if review: review.rating = rating; review.comment = comment
    else: db.add(Review(user_id=user.id, book_id=book_id, rating=rating, comment=comment))
    db.commit(); return RedirectResponse(f"/book/{book_id}#reviews", status_code=303)

@router.post("/wishlist/toggle/{book_id}")
def toggle_wishlist(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(WishlistItem).filter_by(user_id=user.id, book_id=book_id).first()
    if item: db.delete(item)
    elif db.query(Book).filter_by(id=book_id).first(): db.add(WishlistItem(user_id=user.id, book_id=book_id))
    db.commit(); return RedirectResponse(f"/book/{book_id}", status_code=303)

@router.get("/wishlist", response_class=HTMLResponse)
def wishlist_page(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(WishlistItem).filter_by(user_id=user.id).all()
    return templates.TemplateResponse(request=request, name="wishlist.html", context={"items": items})

@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html", context={"error": request.query_params.get("error")})

@router.post("/register")
def register_user(username: str = Form(...), email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    if len(username) < 3 or len(password) < 8: return RedirectResponse("/register?error=Минимум+3+символа+в+имени+и+8+в+пароле", status_code=303)
    if db.query(User).filter((User.email == email) | (User.username == username)).first(): return RedirectResponse("/register?error=Пользователь+уже+существует", status_code=303)
    user = User(username=username, email=email, password_hash=hash_password(password), role="buyer")
    db.add(user); db.commit(); response = RedirectResponse("/", status_code=303)
    response.set_cookie("access_token", create_access_token(user.email), httponly=True, samesite="lax"); return response

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"error": request.query_params.get("error")})

@router.post("/login")
def login_user(email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash): return RedirectResponse("/login?error=Неверный+email+или+пароль", status_code=303)
    response = RedirectResponse("/", status_code=303); response.set_cookie("access_token", create_access_token(user.email), httponly=True, samesite="lax"); return response

@router.get("/logout")
def logout():
    response = RedirectResponse("/", status_code=303); response.delete_cookie("access_token"); return response

@router.get("/my-books", response_class=HTMLResponse)
def my_books(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    books = db.query(Book).filter(Book.owner_id == user.id).all(); categories = db.query(Category).all()
    return templates.TemplateResponse(request=request, name="my_books.html", context={"books": books, "categories": categories, "user": user})

@router.post("/my-books")
def create_my_book(title: str = Form(...), author: str = Form(...), description: str = Form(""), condition: str = Form("Хорошее"),
                   estimated_value: float = Form(0), image_url: str = Form(""), category_id: int = Form(...),
                   db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.add(Book(title=title, author=author, description=description, condition=condition, estimated_value=estimated_value,
                image_url=image_url or "/static/covers/default.svg", category_id=category_id, owner_id=user.id)); db.commit()
    return RedirectResponse("/my-books", status_code=303)

@router.get("/cart", response_class=HTMLResponse)
def cart_page(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    return templates.TemplateResponse(request=request, name="cart.html", context={"items": items, "user": user})

@router.post("/cart/add/{book_id}")
def cart_add_page(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.id == book_id, Book.is_available == True).first()
    if book and book.owner_id != user.id and not db.query(CartItem).filter_by(user_id=user.id, book_id=book_id).first(): db.add(CartItem(user_id=user.id, book_id=book_id)); db.commit()
    return RedirectResponse("/cart", status_code=303)

@router.post("/cart/remove/{book_id}")
def cart_remove_page(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(CartItem).filter_by(user_id=user.id, book_id=book_id).first()
    if item: db.delete(item); db.commit()
    return RedirectResponse("/cart", status_code=303)

@router.post("/cart/checkout")
def checkout_page(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    for item in items:
        book = db.query(Book).filter(Book.id == item.book_id, Book.is_available == True).first()
        if book and book.owner_id != user.id: db.add(ExchangeRequest(requester_id=user.id, receiver_id=book.owner_id, requested_book_id=book.id))
        db.delete(item)
    db.commit(); return RedirectResponse("/history", status_code=303)

@router.get("/history", response_class=HTMLResponse)
@router.get("/requests", response_class=HTMLResponse)
def history_page(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    exchanges = db.query(ExchangeRequest).filter((ExchangeRequest.requester_id == user.id) | (ExchangeRequest.receiver_id == user.id)).order_by(ExchangeRequest.created_at.desc()).all()
    notifications = db.query(Notification).filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(20).all()
    exchange_ids = [x.id for x in exchanges]
    meetings = {
        m.exchange_id: m
        for m in db.query(ExchangeMeeting)
        .filter(ExchangeMeeting.exchange_id.in_(exchange_ids or [-1]))
        .all()
    }
    message_rows = (
        db.query(ExchangeMessage)
        .filter(ExchangeMessage.exchange_id.in_(exchange_ids or [-1]))
        .order_by(ExchangeMessage.created_at.asc(), ExchangeMessage.id.asc())
        .all()
    )
    messages = {}
    for message in message_rows:
        messages.setdefault(message.exchange_id, []).append(message)
    return templates.TemplateResponse(request=request, name="history.html", context={"exchanges": exchanges, "user": user, "notifications": notifications, "meetings": meetings, "messages": messages})

@router.post("/exchange/{exchange_id}/meeting")
def propose_meeting(exchange_id: int, place: str = Form(...), meeting_at: str = Form(...), note: str = Form(""),
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(ExchangeRequest).filter_by(id=exchange_id).first()
    if not item:
        raise HTTPException(404, "Заявка не найдена. Обновите страницу заявок.")
    if user.id not in (item.requester_id, item.receiver_id):
        raise HTTPException(403, "Вы не являетесь участником этого обмена")
    normalized_status = (item.status or "").strip().lower()
    if normalized_status not in ("accepted", "approved", "одобрена", "одобрено"):
        raise HTTPException(409, "Сначала получатель должен одобрить заявку. Обновите страницу.")
    place = place.strip()
    if not place:
        raise HTTPException(400, "Укажите место встречи")
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(meeting_at)
    except (ValueError, TypeError):
        raise HTTPException(400, "Укажите корректные дату и время")
    meeting = db.query(ExchangeMeeting).filter_by(exchange_id=exchange_id).first()
    if meeting is None:
        meeting = ExchangeMeeting(exchange_id=exchange_id, place=place, meeting_at=dt, note=note.strip(), proposed_by_id=user.id)
        db.add(meeting)
    else:
        meeting.place = place
        meeting.meeting_at = dt
        meeting.note = note.strip()
        meeting.proposed_by_id = user.id
    other_id = item.receiver_id if item.requester_id == user.id else item.requester_id
    db.add(Notification(user_id=other_id, exchange_id=item.id, text=f"Предложены место и время встречи: {place}, {dt.strftime('%d.%m.%Y %H:%M')}"))
    db.commit()
    return RedirectResponse(f"/requests?notice=meeting_saved#exchange-{item.id}", status_code=303)


@router.post("/exchange/{exchange_id}/message")
def send_exchange_message(exchange_id: int, text: str = Form(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(ExchangeRequest).filter_by(id=exchange_id).first()
    if not item:
        raise HTTPException(404, "Заявка не найдена")
    if user.id not in (item.requester_id, item.receiver_id):
        raise HTTPException(403, "Вы не являетесь участником этого обмена")
    if (item.status or "").strip().lower() not in ("accepted", "approved", "одобрена", "одобрено"):
        raise HTTPException(409, "Переписка доступна после одобрения заявки")

    body = text.strip()
    if not body or len(body) > 2000:
        raise HTTPException(400, "Сообщение должно содержать от 1 до 2000 символов")

    db.add(ExchangeMessage(exchange_id=item.id, sender_id=user.id, text=body))
    other_id = item.receiver_id if item.requester_id == user.id else item.requester_id
    db.add(Notification(
        user_id=other_id,
        exchange_id=item.id,
        text=f"Новое сообщение от {user.username} по обмену №{item.id}"
    ))
    db.commit()
    return RedirectResponse(f"/requests#exchange-{item.id}", status_code=303)


@router.post("/exchange/{exchange_id}/{status}")
def exchange_status(exchange_id: int, status: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(ExchangeRequest).filter_by(id=exchange_id).first()
    if not item:
        return RedirectResponse("/requests?notice=request_not_found", status_code=303)
    if item.receiver_id != user.id:
        raise HTTPException(403, "Только получатель заявки может принять решение")
    if item.status != "pending":
        return RedirectResponse("/requests?notice=already_processed", status_code=303)
    if status not in ("accepted", "rejected"):
        raise HTTPException(400, "Недопустимый статус")
    item.status = status
    book = db.query(Book).filter(Book.id == item.requested_book_id).first()
    if status == "accepted" and book:
        book.is_available = False
    action = "одобрена" if status == "accepted" else "отклонена"
    title = book.title if book else "книга"
    db.add_all([
        Notification(user_id=item.requester_id, exchange_id=item.id, text=f"Ваша заявка на книгу «{title}» {action}."),
        Notification(user_id=item.receiver_id, exchange_id=item.id, text=f"Вы {action} заявку на книгу «{title}».")
    ])
    db.commit()
    return RedirectResponse("/requests", status_code=303)



@router.post("/notifications/read")
def read_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(Notification).filter_by(user_id=user.id).update({"is_read": True}); db.commit()
    return RedirectResponse("/requests", status_code=303)

# Административная часть: каждая операция защищена зависимостью get_admin.
@router.get("/admin", response_class=HTMLResponse)
def admin_home(request: Request, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    books = db.query(Book).order_by(Book.id.desc()).all(); categories = db.query(Category).order_by(Category.name).all()
    return templates.TemplateResponse(request=request, name="admin.html", context={"books": books, "categories": categories})

@router.post("/admin/books")
def admin_create_book(title: str = Form(...), author: str = Form(...), category_id: int = Form(...), description: str = Form(""),
                      condition: str = Form("Хорошее"), estimated_value: float = Form(0), image_url: str = Form(""),
                      db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    if not db.query(Category).filter_by(id=category_id).first(): raise HTTPException(404, "Категория не найдена")
    db.add(Book(title=title, author=author, category_id=category_id, description=description, condition=condition,
                estimated_value=estimated_value, image_url=image_url or "/static/covers/default.svg", owner_id=admin.id)); db.commit()
    return RedirectResponse("/admin", status_code=303)

@router.post("/admin/books/{book_id}/edit")
def admin_edit_book(book_id: int, title: str = Form(...), author: str = Form(...), category_id: int = Form(...), description: str = Form(""),
                    condition: str = Form("Хорошее"), estimated_value: float = Form(0), image_url: str = Form(""),
                    db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    book = db.query(Book).filter_by(id=book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    book.title=title; book.author=author; book.category_id=category_id; book.description=description; book.condition=condition
    book.estimated_value=estimated_value; book.image_url=image_url or "/static/covers/default.svg"; db.commit()
    return RedirectResponse("/admin", status_code=303)

@router.post("/admin/books/{book_id}/delete")
def admin_delete_book(book_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    book = db.query(Book).filter_by(id=book_id).first()
    if book:
        db.query(Review).filter_by(book_id=book_id).delete(); db.query(WishlistItem).filter_by(book_id=book_id).delete()
        db.query(CartItem).filter_by(book_id=book_id).delete(); db.query(ExchangeRequest).filter(or_(ExchangeRequest.requested_book_id == book_id, ExchangeRequest.offered_book_id == book_id)).delete()
        db.delete(book); db.commit()
    return RedirectResponse("/admin", status_code=303)

@router.post("/admin/categories")
def admin_create_category(name: str = Form(...), description: str = Form(""), db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    if db.query(Category).filter_by(name=name).first(): raise HTTPException(400, "Категория уже существует")
    db.add(Category(name=name, description=description)); db.commit(); return RedirectResponse("/admin", status_code=303)

@router.post("/admin/categories/{category_id}/edit")
def admin_edit_category(category_id: int, name: str = Form(...), description: str = Form(""), db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    category = db.query(Category).filter_by(id=category_id).first()
    if not category: raise HTTPException(404, "Категория не найдена")
    category.name=name; category.description=description; db.commit(); return RedirectResponse("/admin", status_code=303)

@router.post("/admin/categories/{category_id}/delete")
def admin_delete_category(category_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    category = db.query(Category).filter_by(id=category_id).first()
    if category:
        if db.query(Book).filter_by(category_id=category_id).first(): raise HTTPException(400, "Сначала удалите книги этой категории")
        db.delete(category); db.commit()
    return RedirectResponse("/admin", status_code=303)
