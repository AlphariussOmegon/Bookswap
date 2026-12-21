"""Загрузка настоящих обложек для всех демонстрационных книг BookSwap.

Запуск из корневой папки проекта:
    python download_covers.py
Нужен доступ к интернету. Обложки сохраняются локально в app/static/covers.
"""
from app.main import DEMO_BOOKS, download_real_cover
from app.database import SessionLocal
from app.models import Book

def main():
    db = SessionLocal()
    ok = 0
    missing = []
    try:
        for title, author, *_ in DEMO_BOOKS:
            path = download_real_cover(title, author)
            book = db.query(Book).filter(Book.title == title, Book.author == author).first()
            if path and book:
                book.image_url = path
                ok += 1
                print(f"[OK] {title}")
            else:
                missing.append(title)
                print(f"[НЕТ ОБЛОЖКИ] {title}")
        db.commit()
    finally:
        db.close()
    print(f"Готово: загружено {ok} из {len(DEMO_BOOKS)} обложек.")
    if missing:
        print("Для этих книг источник не предоставил обложку; останется default.svg:")
        for title in missing:
            print(" -", title)

if __name__ == "__main__":
    main()
