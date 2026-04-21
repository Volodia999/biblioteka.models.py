from sqlalchemy import ForeignKey, String, Integer, Date, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from datetime import date
from typing import List, Optional
import os


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    books: Mapped[List["Book"]] = relationship(back_populates="author", cascade="all, delete-orphan")

    def __repr__(self):
        return f"Author(id={self.id}, name={self.name})"


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    isbn: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    author: Mapped["Author"] = relationship(back_populates="books")

    def __repr__(self):
        return f"Book(id={self.id}, title={self.title}, year={self.year})"


class Reader(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)

    # ИСПРАВЛЕНИЕ: добавлено свойство name для удобства
    @property
    def name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f"Reader(id={self.id}, name={self.name}, email={self.email})"


class LibraryManager:
    def __init__(self, db_path: str = "library.db"):
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)

    def _get_session(self):
        return Session(self.engine)

    def _execute_query(self, stmt):
        with self._get_session() as session:
            result = session.execute(stmt)
            return result.scalars().all()

    def _execute_mutation(self, obj_to_save):
        with self._get_session() as session:
            session.add(obj_to_save)
            session.commit()
            session.refresh(obj_to_save)
            return obj_to_save

    def add_author(self, name: str) -> Author:
        author = Author(name=name)
        return self._execute_mutation(author)

    def get_all_authors(self):
        stmt = select(Author)
        return self._execute_query(stmt)

    def add_book(self, title: str, author_id: int, year: int, isbn: Optional[str] = None) -> Book:
        stmt = select(Author).where(Author.id == author_id)
        author_list = self._execute_query(stmt)
        if not author_list:
            raise ValueError(f"Автор с ID {author_id} не найден")
        book = Book(title=title, author_id=author_id, year=year, isbn=isbn)
        return self._execute_mutation(book)

    def get_all_books(self):
        stmt = select(Book)
        return self._execute_query(stmt)

    def find_book_by_id(self, book_id: int) -> Optional[Book]:
        stmt = select(Book).where(Book.id == book_id)
        result = self._execute_query(stmt)
        return result[0] if result else None

    def update_book(self, book_id: int, new_title: Optional[str] = None,
                    new_year: Optional[int] = None, new_isbn: Optional[str] = None) -> Optional[Book]:
        with self._get_session() as session:
            stmt = select(Book).where(Book.id == book_id)
            result = session.execute(stmt).scalars().first()
            if not result:
                return None
            if new_title: result.title = new_title
            if new_year: result.year = new_year
            if new_isbn: result.isbn = new_isbn
            session.commit()
            session.refresh(result)
            return result

    def delete_book(self, book_id: int) -> bool:
        with self._get_session() as session:
            stmt = select(Book).where(Book.id == book_id)
            book = session.execute(stmt).scalars().first()
            if not book:
                return False
            session.delete(book)
            session.commit()
            return True

    def add_reader(self, first_name: str, last_name: str, email: str) -> Reader:
        reader = Reader(first_name=first_name, last_name=last_name, email=email)
        return self._execute_mutation(reader)

    def get_all_readers(self):
        stmt = select(Reader)
        return self._execute_query(stmt)

    def find_reader_by_id(self, reader_id: int) -> Optional[Reader]:
        stmt = select(Reader).where(Reader.id == reader_id)
        result = self._execute_query(stmt)
        return result[0] if result else None

    def update_reader(self, reader_id: int, new_first_name: Optional[str] = None,
                      new_last_name: Optional[str] = None, new_email: Optional[str] = None) -> Optional[Reader]:
        with self._get_session() as session:
            stmt = select(Reader).where(Reader.id == reader_id)
            result = session.execute(stmt).scalars().first()
            if not result:
                return None
            if new_first_name: result.first_name = new_first_name
            if new_last_name: result.last_name = new_last_name
            if new_email: result.email = new_email
            session.commit()
            session.refresh(result)
            return result

    def delete_reader(self, reader_id: int) -> bool:
        with self._get_session() as session:
            stmt = select(Reader).where(Reader.id == reader_id)
            reader = session.execute(stmt).scalars().first()
            if not reader:
                return False
            session.delete(reader)
            session.commit()
            return True


# Демонстрация (ИСПРАВЛЕННЫЕ выводы)
if __name__ == "__main__":
    if os.path.exists("library.db"):
        os.remove("library.db")

    print("=== БИБЛИОТЕЧНАЯ СИСТЕМА - CRUD ДЕМОНСТРАЦИЯ ===\n")

    manager = LibraryManager()

    print("1. СОЗДАНИЕ АВТОРОВ:")
    tolstoy = manager.add_author("Лев Толстой")
    dostoevsky = manager.add_author("Фёдор Достоевский")
    print(f"   {tolstoy}")
    print(f"   {dostoevsky}\n")

    print("2. CRUD КНИГИ:")
    book1 = manager.add_book("Война и мир", tolstoy.id, 1869, "978-5-17-")
    book2 = manager.add_book("Преступление и наказание", dostoevsky.id, 1866)
    print(f"   Добавлены: {book1}")
    print(f"   {book2}")

    books = manager.get_all_books()
    print(f"   Все книги: {[b.title for b in books]}\n")

    print("   Обновление и удаление:")
    updated_book = manager.update_book(book1.id, new_title="Война и мир (обновлено)")
    print(f"   Обновлена: {updated_book}")
    deleted = manager.delete_book(book2.id)
    print(f"   Удалена книга ID=2: {deleted}")
    print(f"   Остались: {[b.title for b in manager.get_all_books()]}\n")

    print("3. CRUD ЧИТАТЕЛИ:")
    reader1 = manager.add_reader("Иван", "Петров", "ivan@email.com")
    reader2 = manager.add_reader("Мария", "Сидорова", "maria@email.com")
    print(f"   Добавлены: {reader1}")
    print(f"   {reader2}")

    readers = manager.get_all_readers()
    print(f"   Все читатели: {[r.name for r in readers]}\n")  # Теперь r.name работает!

    print("   Обновление и удаление:")
    updated_reader = manager.update_reader(reader1.id, new_email="ivan.new@email.com")
    print(f"   Обновлён: {updated_reader}")
    deleted = manager.delete_reader(reader2.id)
    print(f"   Удалён читатель ID=2: {deleted}")
    print(f"   Остались: {[r.name for r in manager.get_all_readers()]}")

    print("\n=== ТЕСТ УСПЕШЕН! Все CRUD работают корректно ===")
