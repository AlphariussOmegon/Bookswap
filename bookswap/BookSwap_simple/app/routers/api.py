from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from app.database import get_db
from app.models import User, Category, Book, CartItem, ExchangeRequest, Review, WishlistItem
from app.schemas.schemas import UserCreate, UserRead, BookCreate, BookRead, CategoryCreate, CategoryRead, ExchangeStatus, ReviewCreate
from app.security import hash_password, verify_password, create_access_token
from app.deps import get_current_user, get_admin

router = APIRouter(prefix="/api")

@router.post("/auth/register", response_model=UserRead, tags=["Аутентификация"])
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(or_(User.email == data.email, User.username == data.username)).first():
        raise HTTPException(400, "Пользователь с таким email или именем уже существует")
    user = User(username=data.username, email=data.email, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return user

@router.post("/auth/token", tags=["Аутентификация"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form.username).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Неверный email или пароль", headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token(user.email), "token_type": "bearer"}

@router.get("/books", response_model=list[BookRead], tags=["Книги"])
def list_books(q: str | None = None, category_id: int | None = None,
               min_value: float | None = Query(default=None, ge=0),
               max_value: float | None = Query(default=None, ge=0),
               condition: str | None = None, page: int = Query(1, ge=1),
               page_size: int = Query(12, ge=1, le=100), db: Session = Depends(get_db)):
    query = db.query(Book).filter(Book.is_available == True)
    if q: query = query.filter(or_(Book.title.ilike(f"%{q}%"), Book.author.ilike(f"%{q}%")))
    if category_id: query = query.filter(Book.category_id == category_id)
    if min_value is not None: query = query.filter(Book.estimated_value >= min_value)
    if max_value is not None: query = query.filter(Book.estimated_value <= max_value)
    if condition: query = query.filter(Book.condition == condition)
    return query.order_by(Book.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()

@router.get("/books/{book_id}", response_model=BookRead, tags=["Книги"])
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    return book

@router.post("/books", response_model=BookRead, tags=["Книги"])
def create_book(data: BookCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not db.query(Category).filter(Category.id == data.category_id).first():
        raise HTTPException(404, "Категория не найдена")
    book = Book(**data.model_dump(), owner_id=user.id)
    db.add(book); db.commit(); db.refresh(book)
    return book

@router.put("/books/{book_id}", response_model=BookRead, tags=["Книги"])
def update_book(book_id: int, data: BookCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    if book.owner_id != user.id and user.role != "admin": raise HTTPException(403, "Недостаточно прав")
    for key, value in data.model_dump().items(): setattr(book, key, value)
    db.commit(); db.refresh(book)
    return book

@router.delete("/books/{book_id}", tags=["Книги"])
def delete_book(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    if book.owner_id != user.id and user.role != "admin": raise HTTPException(403, "Недостаточно прав")
    db.delete(book); db.commit()
    return {"message": "Книга удалена"}

@router.get("/categories", response_model=list[CategoryRead], tags=["Категории"])
def categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.name).all()

@router.post("/categories", response_model=CategoryRead, tags=["Категории"])
def add_category(data: CategoryCreate, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    if db.query(Category).filter(Category.name == data.name).first(): raise HTTPException(400, "Категория уже существует")
    item = Category(**data.model_dump()); db.add(item); db.commit(); db.refresh(item)
    return item

@router.put("/categories/{category_id}", response_model=CategoryRead, tags=["Категории"])
def edit_category(category_id: int, data: CategoryCreate, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    item = db.query(Category).filter(Category.id == category_id).first()
    if not item: raise HTTPException(404, "Категория не найдена")
    item.name = data.name; item.description = data.description; db.commit(); db.refresh(item)
    return item

@router.delete("/categories/{category_id}", tags=["Категории"])
def remove_category(category_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    item = db.query(Category).filter(Category.id == category_id).first()
    if not item: raise HTTPException(404, "Категория не найдена")
    if db.query(Book).filter(Book.category_id == category_id).first(): raise HTTPException(400, "Сначала удалите книги этой категории")
    db.delete(item); db.commit(); return {"message": "Категория удалена"}

@router.get("/cart", tags=["Корзина обмена"])
def get_cart(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(CartItem).options(joinedload(CartItem.book)).filter(CartItem.user_id == user.id).all()
    return [{"id": x.id, "book": BookRead.model_validate(x.book)} for x in items]

@router.post("/cart/{book_id}", tags=["Корзина обмена"])
def add_cart(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.query(Book).filter(Book.id == book_id, Book.is_available == True).first()
    if not book: raise HTTPException(404, "Книга недоступна")
    if book.owner_id == user.id: raise HTTPException(400, "Нельзя отправить заявку на собственную книгу")
    exists = db.query(CartItem).filter_by(user_id=user.id, book_id=book_id).first()
    if exists: raise HTTPException(400, "Книга уже находится в корзине")
    db.add(CartItem(user_id=user.id, book_id=book_id)); db.commit()
    return {"message": "Книга добавлена в корзину обмена"}

@router.delete("/cart/{book_id}", tags=["Корзина обмена"])
def remove_cart(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(CartItem).filter_by(user_id=user.id, book_id=book_id).first()
    if not item: raise HTTPException(404, "Книга не найдена в корзине")
    db.delete(item); db.commit(); return {"message": "Книга удалена из корзины"}

@router.post("/exchanges/checkout", tags=["Обмены"])
def checkout(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(CartItem).options(joinedload(CartItem.book)).filter(CartItem.user_id == user.id).all()
    if not items: raise HTTPException(400, "Корзина обмена пуста")
    created = 0
    for item in items:
        book = item.book
        if book and book.is_available and book.owner_id != user.id:
            db.add(ExchangeRequest(requester_id=user.id, receiver_id=book.owner_id, requested_book_id=book.id))
            created += 1
        db.delete(item)
    db.commit()
    return {"message": "Заявки на обмен отправлены", "created": created}

@router.get("/exchanges", tags=["Обмены"])
def exchange_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(ExchangeRequest).options(joinedload(ExchangeRequest.requested_book),
              joinedload(ExchangeRequest.requester), joinedload(ExchangeRequest.receiver)).filter(
              or_(ExchangeRequest.requester_id == user.id, ExchangeRequest.receiver_id == user.id)
              ).order_by(ExchangeRequest.created_at.desc()).all()
    return [{"id": x.id, "requested_book": x.requested_book.title, "requester": x.requester.username,
             "receiver": x.receiver.username, "status": x.status, "created_at": x.created_at.isoformat(),
             "direction": "outgoing" if x.requester_id == user.id else "incoming"} for x in rows]

@router.patch("/exchanges/{exchange_id}/status", tags=["Обмены"])
def update_exchange(exchange_id: int, data: ExchangeStatus, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(ExchangeRequest).filter(ExchangeRequest.id == exchange_id).first()
    if not item: raise HTTPException(404, "Заявка не найдена")
    if item.receiver_id != user.id: raise HTTPException(403, "Изменять статус может только получатель заявки")
    if item.status != "pending": raise HTTPException(400, "Заявка уже обработана")
    item.status = data.status
    if data.status == "accepted":
        book = db.query(Book).filter(Book.id == item.requested_book_id).first()
        if book: book.is_available = False
    db.commit()
    return {"message": "Статус заявки обновлён", "status": item.status}

# Дополнительные административные маршруты каталога. Доступны только роли admin.
@router.post("/admin/books", response_model=BookRead, tags=["Администрирование"])
def admin_create_book(data: BookCreate, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    if not db.query(Category).filter(Category.id == data.category_id).first():
        raise HTTPException(404, "Категория не найдена")
    book = Book(**data.model_dump(), owner_id=admin.id)
    db.add(book); db.commit(); db.refresh(book)
    return book

@router.put("/admin/books/{book_id}", response_model=BookRead, tags=["Администрирование"])
def admin_update_book(book_id: int, data: BookCreate, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    for key, value in data.model_dump().items(): setattr(book, key, value)
    db.commit(); db.refresh(book)
    return book

@router.delete("/admin/books/{book_id}", tags=["Администрирование"])
def admin_delete_book(book_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Книга не найдена")
    db.query(Review).filter_by(book_id=book_id).delete()
    db.query(WishlistItem).filter_by(book_id=book_id).delete()
    db.query(CartItem).filter_by(book_id=book_id).delete()
    db.query(ExchangeRequest).filter(or_(ExchangeRequest.requested_book_id == book_id, ExchangeRequest.offered_book_id == book_id)).delete()
    db.delete(book); db.commit()
    return {"message": "Книга удалена"}

@router.get("/books/{book_id}/reviews", tags=["Отзывы"])
def book_reviews(book_id: int, db: Session = Depends(get_db)):
    rows = db.query(Review).filter_by(book_id=book_id).order_by(Review.created_at.desc()).all()
    return [{"id": r.id, "username": r.user.username, "rating": r.rating, "comment": r.comment,
             "created_at": r.created_at.isoformat()} for r in rows]

@router.post("/books/{book_id}/reviews", tags=["Отзывы"])
def create_review(book_id: int, data: ReviewCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rating = data.rating
    comment = data.comment
    if not db.query(Book).filter_by(id=book_id).first(): raise HTTPException(404, "Книга не найдена")
    review = db.query(Review).filter_by(book_id=book_id, user_id=user.id).first()
    if review: review.rating = rating; review.comment = comment
    else: db.add(Review(book_id=book_id, user_id=user.id, rating=rating, comment=comment))
    db.commit()
    return {"message": "Отзыв сохранён"}

@router.get("/wishlist", tags=["Избранное"])
def get_wishlist(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(WishlistItem).filter_by(user_id=user.id).all()
    return [{"book_id": x.book_id, "title": x.book.title, "author": x.book.author} for x in rows]

@router.post("/wishlist/{book_id}", tags=["Избранное"])
def add_wishlist(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not db.query(Book).filter_by(id=book_id).first(): raise HTTPException(404, "Книга не найдена")
    if not db.query(WishlistItem).filter_by(user_id=user.id, book_id=book_id).first():
        db.add(WishlistItem(user_id=user.id, book_id=book_id)); db.commit()
    return {"message": "Книга добавлена в избранное"}

@router.delete("/wishlist/{book_id}", tags=["Избранное"])
def remove_wishlist(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(WishlistItem).filter_by(user_id=user.id, book_id=book_id).first()
    if item: db.delete(item); db.commit()
    return {"message": "Книга удалена из избранного"}
