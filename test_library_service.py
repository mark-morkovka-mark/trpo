import os
import sqlite3
from datetime import date, timedelta

import pytest

from library_app import (
    Database,
    BookRepository,
    ReaderRepository,
    LoanRepository,
    LibraryService,
    Book,
    Reader,
)


TEST_DB_FILE = "test_library.db"


@pytest.fixture
def db():
    # перед каждым тестом создаём чистую БД
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)
    db = Database(TEST_DB_FILE)
    yield db
    # после каждого теста удаляем файл
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)


@pytest.fixture
def service(db) -> LibraryService:
    book_repo = BookRepository(db)
    reader_repo = ReaderRepository(db)
    loan_repo = LoanRepository(db)
    return LibraryService(book_repo, reader_repo, loan_repo)


# ---------- ТЕСТЫ НА КНИГИ ----------

def test_create_book_and_get_all(service: LibraryService):
    # arrange
    assert service.get_all_books() == []
    # act
    book_id = service.create_book(
        title="Война и мир",
        author="Лев Толстой",
        genre="Роман",
        inventory_number="INV-001",
        total_count=3,
    )
    # assert
    books = service.get_all_books()
    assert len(books) == 1
    b = books[0]
    assert b.id == book_id
    assert b.title == "Война и мир"
    assert b.available_count == 3
    assert b.status == "available"


def test_create_book_with_negative_total_raises(service: LibraryService):
    with pytest.raises(ValueError):
        service.create_book(
            title="Test",
            author="Tester",
            genre="",
            inventory_number="INV-NEG",
            total_count=-1,
        )


def test_update_book_cannot_set_available_more_than_total(service: LibraryService):
    book_id = service.create_book(
        title="Книга",
        author="Автор",
        genre="Жанр",
        inventory_number="INV-002",
        total_count=2,
    )
    book = service.get_book_by_id(book_id)
    book.available_count = 3  # больше total_count
    with pytest.raises(ValueError):
        service.update_book(book)


# ---------- ТЕСТЫ НА ЧИТАТЕЛЕЙ ----------

def test_create_reader_and_get_all(service: LibraryService):
    assert service.get_all_readers() == []
    reader_id = service.create_reader(
        full_name="Иванов Иван",
        card_number="CARD-001",
        phone="123456",
        email="ivan@example.com",
    )
    readers = service.get_all_readers()
    assert len(readers) == 1
    r = readers[0]
    assert r.id == reader_id
    assert r.full_name == "Иванов Иван"
    assert r.is_blocked is False


def test_block_and_unblock_reader(service: LibraryService):
    reader_id = service.create_reader(
        full_name="Петров Петр",
        card_number="CARD-002",
        phone="",
        email="",
    )
    r = service.get_reader_by_id(reader_id)
    assert r.is_blocked is False

    service.block_reader(reader_id)
    r = service.get_reader_by_id(reader_id)
    assert r.is_blocked is True

    service.unblock_reader(reader_id)
    r = service.get_reader_by_id(reader_id)
    assert r.is_blocked is False


# ---------- ТЕСТЫ НА ВЫДАЧУ / ВОЗВРАТ ----------

def _prepare_book_and_reader(service: LibraryService, total_count: int = 1):
    book_id = service.create_book(
        title="Тестовая книга",
        author="Автор",
        genre="",
        inventory_number="INV-LOAN",
        total_count=total_count,
    )
    reader_id = service.create_reader(
        full_name="Читатель Тест",
        card_number="CARD-LOAN",
        phone="",
        email="",
    )
    return book_id, reader_id


def test_issue_book_success(service: LibraryService):
    book_id, reader_id = _prepare_book_and_reader(service, total_count=2)
    planned = date.today() + timedelta(days=7)

    service.issue_book(book_id, reader_id, planned)

    # книга должна стать доступной в количестве 1
    book = service.get_book_by_id(book_id)
    assert book.available_count == 1

    active_loans = service.get_active_loans()
    assert len(active_loans) == 1
    loan = active_loans[0]
    assert loan.book_id == book_id
    assert loan.reader_id == reader_id
    assert loan.planned_return_date == planned
    assert loan.actual_return_date is None


def test_issue_book_when_no_available_raises(service: LibraryService):
    # ошибка 1 из отчёта: выдача при available_count = 0
    book_id, reader_id = _prepare_book_and_reader(service, total_count=1)
    planned = date.today() + timedelta(days=7)

    # первая выдача — норм
    service.issue_book(book_id, reader_id, planned)

    # available_count теперь 0
    book = service.get_book_by_id(book_id)
    assert book.available_count == 0

    # вторая попытка выдачи должна дать ошибку
    with pytest.raises(ValueError, match="Нет доступных экземпляров"):
        service.issue_book(book_id, reader_id, planned)


def test_issue_book_to_blocked_reader_raises(service: LibraryService):
    # ошибка 4: выдача заблокированному читателю
    book_id, reader_id = _prepare_book_and_reader(service, total_count=1)
    service.block_reader(reader_id)
    planned = date.today() + timedelta(days=7)

    with pytest.raises(ValueError, match="Читатель заблокирован"):
        service.issue_book(book_id, reader_id, planned)


def test_return_book_increases_available_count_correctly(service: LibraryService):
    # ошибка 2: неверное обновление available_count при возврате
    book_id, reader_id = _prepare_book_and_reader(service, total_count=3)
    planned = date.today() + timedelta(days=7)

    # выдаём две книги из трёх
    service.issue_book(book_id, reader_id, planned)
    service.issue_book(book_id, reader_id, planned)

    book = service.get_book_by_id(book_id)
    assert book.total_count == 3
    assert book.available_count == 1  # 3 - 2

    # берём активные выдачи и возвращаем одну
    loans = service.get_active_loans()
    assert len(loans) == 2
    loan_to_return = loans[0]

    service.return_book(loan_to_return.id)

    book = service.get_book_by_id(book_id)
    # должно стать 2, а не 3
    assert book.available_count == 2


def test_return_already_returned_raises(service: LibraryService):
    book_id, reader_id = _prepare_book_and_reader(service, total_count=1)
    planned = date.today() + timedelta(days=7)
    service.issue_book(book_id, reader_id, planned)

    loan = service.get_active_loans()[0]
    service.return_book(loan.id)

    # вторая попытка возврата той же выдачи
    with pytest.raises(ValueError):
        service.return_book(loan.id)


# ---------- ТЕСТЫ НА ПОИСК И ОТЧЁТЫ ----------

def test_search_books_case_insensitive_and_partial(service: LibraryService):
    """
    Ошибка 3: поиск по автору должен быть регистронезависимым и по подстроке.
    """
    service.create_book(
        title="Война и мир",
        author="Лев Толстой",
        genre="Роман",
        inventory_number="INV-SEARCH-1",
        total_count=1,
    )
    service.create_book(
        title="Анна Каренина",
        author="Лев Толстой",
        genre="Роман",
        inventory_number="INV-SEARCH-2",
        total_count=1,
    )
    # поиск по подстроке в другом регистре
    result = service.search_books(title="", author="толст")
    assert len(result) == 2
    # поиск по полному имени в нижнем регистре
    result2 = service.search_books(title="", author="лев толстой")
    assert len(result2) == 2


def test_overdue_loans_calculation(service: LibraryService):
    """
    Ошибка 5: неверный расчёт просроченных книг.
    """
    book_id, reader_id = _prepare_book_and_reader(service, total_count=3)

    # сегодня условно 2024-01-10 (для теста — зададим руками)
    today = date(2024, 1, 10)

    # 1) плановая дата вчера -> должна быть просроченной
    service.issue_book(book_id, reader_id, planned_return_date=today - timedelta(days=1))
    # 2) плановая дата сегодня -> НЕ должна считаться просроченной
    service.issue_book(book_id, reader_id, planned_return_date=today)
    # 3) плановая дата завтра -> тоже не просрочена
    service.issue_book(book_id, reader_id, planned_return_date=today + timedelta(days=1))

    overdue = service.get_overdue_loans(today=today)
    assert len(overdue) == 1
    assert overdue[0].planned_return_date == today - timedelta(days=1)
