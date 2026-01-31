import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

DB_FILE = "library.db"

# ===================== DOMAIN MODELS =====================

@dataclass
class Book:
    id: int | None
    title: str
    author: str
    genre: str
    inventory_number: str
    total_count: int
    available_count: int
    status: str  # 'available', 'lost', 'written_off'


@dataclass
class Reader:
    id: int | None
    full_name: str
    card_number: str
    phone: str
    email: str
    is_blocked: bool


@dataclass
class Loan:
    id: int | None
    book_id: int
    reader_id: int
    loan_date: date
    planned_return_date: date
    actual_return_date: date | None


# ===================== DATA ACCESS LAYER =====================

class Database:
    def __init__(self, db_file: str = DB_FILE):
        self.db_file = db_file
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_file)

    def _init_db(self):
        conn = self._get_conn()
        cur = conn.cursor()
        # TABLES
        cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            genre TEXT,
            inventory_number TEXT NOT NULL UNIQUE,
            total_count INTEGER NOT NULL,
            available_count INTEGER NOT NULL,
            status TEXT NOT NULL
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS readers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            card_number TEXT NOT NULL UNIQUE,
            phone TEXT,
            email TEXT,
            is_blocked INTEGER NOT NULL
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            reader_id INTEGER NOT NULL,
            loan_date TEXT NOT NULL,
            planned_return_date TEXT NOT NULL,
            actual_return_date TEXT,
            FOREIGN KEY(book_id) REFERENCES books(id),
            FOREIGN KEY(reader_id) REFERENCES readers(id)
        )
        """)
        conn.commit()
        conn.close()


class BookRepository:
    def __init__(self, db: Database):
        self.db = db

    def add(self, book: Book) -> int:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO books(title, author, genre, inventory_number,
                              total_count, available_count, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (book.title, book.author, book.genre, book.inventory_number,
              book.total_count, book.available_count, book.status))
        conn.commit()
        book_id = cur.lastrowid
        conn.close()
        return book_id

    def update(self, book: Book):
        if book.id is None:
            raise ValueError("Book.id is None")
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            UPDATE books
            SET title=?, author=?, genre=?, inventory_number=?,
                total_count=?, available_count=?, status=?
            WHERE id=?
        """, (book.title, book.author, book.genre, book.inventory_number,
              book.total_count, book.available_count, book.status, book.id))
        conn.commit()
        conn.close()

    def delete(self, book_id: int):
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM books WHERE id=?", (book_id,))
        conn.commit()
        conn.close()

    def get_all(self) -> list[Book]:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, title, author, genre, inventory_number, "
                    "total_count, available_count, status FROM books")
        rows = cur.fetchall()
        conn.close()
        return [
            Book(*row)
            for row in rows
        ]

    def get_by_id(self, book_id: int) -> Book | None:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, title, author, genre, inventory_number, "
                    "total_count, available_count, status FROM books WHERE id=?",
                    (book_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            return Book(*row)
        return None

    def search(self, title: str = "", author: str = "") -> list[Book]:
        # Получаем всё, фильтруем питоном (для SQLite и кириллицы это надежнее всего в учебном проекте)
        all_books = self.get_all()
        result = []
        for b in all_books:
            match_title = True
            match_author = True
            if title:
                if title.lower() not in b.title.lower():
                    match_title = False
            if author:
                if author.lower() not in b.author.lower():
                    match_author = False

            if match_title and match_author:
                result.append(b)
        return result


class ReaderRepository:
    def __init__(self, db: Database):
        self.db = db

    def add(self, reader: Reader) -> int:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO readers(full_name, card_number, phone, email, is_blocked)
            VALUES (?, ?, ?, ?, ?)
        """, (reader.full_name, reader.card_number, reader.phone,
              reader.email, int(reader.is_blocked)))
        conn.commit()
        reader_id = cur.lastrowid
        conn.close()
        return reader_id

    def update(self, reader: Reader):
        if reader.id is None:
            raise ValueError("Reader.id is None")
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            UPDATE readers
            SET full_name=?, card_number=?, phone=?, email=?, is_blocked=?
            WHERE id=?
        """, (reader.full_name, reader.card_number, reader.phone,
              reader.email, int(reader.is_blocked), reader.id))
        conn.commit()
        conn.close()

    def delete(self, reader_id: int):
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM readers WHERE id=?", (reader_id,))
        conn.commit()
        conn.close()

    def get_all(self) -> list[Reader]:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, full_name, card_number, phone, email, is_blocked FROM readers")
        rows = cur.fetchall()
        conn.close()
        return [
            Reader(id=row[0],
                   full_name=row[1],
                   card_number=row[2],
                   phone=row[3],
                   email=row[4],
                   is_blocked=bool(row[5]))
            for row in rows
        ]

    def get_by_id(self, reader_id: int) -> Reader | None:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, full_name, card_number, phone, email, is_blocked FROM readers WHERE id=?",
                    (reader_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            return Reader(id=row[0],
                          full_name=row[1],
                          card_number=row[2],
                          phone=row[3],
                          email=row[4],
                          is_blocked=bool(row[5]))
        return None


class LoanRepository:
    def __init__(self, db: Database):
        self.db = db

    def add(self, loan: Loan) -> int:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO loans(book_id, reader_id, loan_date,
                              planned_return_date, actual_return_date)
            VALUES (?, ?, ?, ?, ?)
        """, (loan.book_id, loan.reader_id,
              loan.loan_date.isoformat(),
              loan.planned_return_date.isoformat(),
              loan.actual_return_date.isoformat() if loan.actual_return_date else None))
        conn.commit()
        loan_id = cur.lastrowid
        conn.close()
        return loan_id

    def update(self, loan: Loan):
        if loan.id is None:
            raise ValueError("Loan.id is None")
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            UPDATE loans
            SET book_id=?, reader_id=?, loan_date=?, planned_return_date=?,
                actual_return_date=?
            WHERE id=?
        """, (loan.book_id, loan.reader_id,
              loan.loan_date.isoformat(),
              loan.planned_return_date.isoformat(),
              loan.actual_return_date.isoformat() if loan.actual_return_date else None,
              loan.id))
        conn.commit()
        conn.close()

    def get_active_loans(self) -> list[Loan]:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, book_id, reader_id, loan_date,
                   planned_return_date, actual_return_date
            FROM loans
            WHERE actual_return_date IS NULL
        """)
        rows = cur.fetchall()
        conn.close()
        return [
            Loan(
                id=row[0],
                book_id=row[1],
                reader_id=row[2],
                loan_date=date.fromisoformat(row[3]),
                planned_return_date=date.fromisoformat(row[4]),
                actual_return_date=None
            )
            for row in rows
        ]

    def get_all(self) -> list[Loan]:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, book_id, reader_id, loan_date,
                   planned_return_date, actual_return_date
            FROM loans
        """)
        rows = cur.fetchall()
        conn.close()
        res: list[Loan] = []
        for row in rows:
            actual = date.fromisoformat(row[5]) if row[5] else None
            res.append(
                Loan(
                    id=row[0],
                    book_id=row[1],
                    reader_id=row[2],
                    loan_date=date.fromisoformat(row[3]),
                    planned_return_date=date.fromisoformat(row[4]),
                    actual_return_date=actual
                )
            )
        return res

    def get_overdue_loans(self, today: date | None = None) -> list[Loan]:
        if today is None:
            today = date.today()
        conn = self.db._get_conn()
        cur = conn.cursor()
        # просроченные: planned_return_date < today и не возвращены
        cur.execute("""
            SELECT id, book_id, reader_id, loan_date,
                   planned_return_date, actual_return_date
            FROM loans
            WHERE actual_return_date IS NULL
              AND date(planned_return_date) < date(?)
        """, (today.isoformat(),))
        rows = cur.fetchall()
        conn.close()
        res: list[Loan] = []
        for row in rows:
            res.append(
                Loan(
                    id=row[0],
                    book_id=row[1],
                    reader_id=row[2],
                    loan_date=date.fromisoformat(row[3]),
                    planned_return_date=date.fromisoformat(row[4]),
                    actual_return_date=None
                )
            )
        return res

    def get_by_id(self, loan_id: int) -> Loan | None:
        conn = self.db._get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, book_id, reader_id, loan_date,
                   planned_return_date, actual_return_date
            FROM loans
            WHERE id=?
        """, (loan_id,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        actual = date.fromisoformat(row[5]) if row[5] else None
        return Loan(
            id=row[0],
            book_id=row[1],
            reader_id=row[2],
            loan_date=date.fromisoformat(row[3]),
            planned_return_date=date.fromisoformat(row[4]),
            actual_return_date=actual
        )


# ===================== SERVICES (BUSINESS LOGIC) =====================

class LibraryService:
    def __init__(self,
                 book_repo: BookRepository,
                 reader_repo: ReaderRepository,
                 loan_repo: LoanRepository):
        self.book_repo = book_repo
        self.reader_repo = reader_repo
        self.loan_repo = loan_repo

    # --- BOOKS ---

    def create_book(self, title: str, author: str,
                    genre: str, inventory_number: str,
                    total_count: int) -> int:
        if total_count < 0:
            raise ValueError("total_count must be >= 0")
        book = Book(
            id=None,
            title=title.strip(),
            author=author.strip(),
            genre=genre.strip(),
            inventory_number=inventory_number.strip(),
            total_count=total_count,
            available_count=total_count,
            status="available"
        )
        return self.book_repo.add(book)

    def update_book(self, book: Book):
        if book.available_count > book.total_count:
            raise ValueError("available_count cannot be > total_count")
        self.book_repo.update(book)

    def delete_book(self, book_id: int):
        # можно добавить проверку, что нет активных выдач
        self.book_repo.delete(book_id)

    def search_books(self, title: str, author: str) -> list[Book]:
        return self.book_repo.search(title, author)

    def get_all_books(self) -> list[Book]:
        return self.book_repo.get_all()

    def get_book_by_id(self, book_id: int) -> Book | None:
        return self.book_repo.get_by_id(book_id)

    # --- READERS ---

    def create_reader(self, full_name: str, card_number: str,
                      phone: str, email: str) -> int:
        reader = Reader(
            id=None,
            full_name=full_name.strip(),
            card_number=card_number.strip(),
            phone=phone.strip(),
            email=email.strip(),
            is_blocked=False
        )
        return self.reader_repo.add(reader)

    def update_reader(self, reader: Reader):
        self.reader_repo.update(reader)

    def block_reader(self, reader_id: int):
        r = self.reader_repo.get_by_id(reader_id)
        if not r:
            raise ValueError("Reader not found")
        r.is_blocked = True
        self.reader_repo.update(r)

    def unblock_reader(self, reader_id: int):
        r = self.reader_repo.get_by_id(reader_id)
        if not r:
            raise ValueError("Reader not found")
        r.is_blocked = False
        self.reader_repo.update(r)

    def get_all_readers(self) -> list[Reader]:
        return self.reader_repo.get_all()

    def get_reader_by_id(self, reader_id: int) -> Reader | None:
        return self.reader_repo.get_by_id(reader_id)

    # --- LOANS (ISSUE / RETURN) ---

    def issue_book(self, book_id: int, reader_id: int,
                   planned_return_date: date):
        book = self.book_repo.get_by_id(book_id)
        if not book:
            raise ValueError("Book not found")
        reader = self.reader_repo.get_by_id(reader_id)
        if not reader:
            raise ValueError("Reader not found")

        if reader.is_blocked:
            raise ValueError("Читатель заблокирован")

        if book.available_count <= 0:
            raise ValueError("Нет доступных экземпляров книги")

        # оформляем выдачу
        book.available_count -= 1
        self.book_repo.update(book)

        loan = Loan(
            id=None,
            book_id=book.id,
            reader_id=reader.id,
            loan_date=date.today(),
            planned_return_date=planned_return_date,
            actual_return_date=None
        )
        self.loan_repo.add(loan)

    def return_book(self, loan_id: int):
        loan = self.loan_repo.get_by_id(loan_id)
        if not loan:
            raise ValueError("Loan not found")
        if loan.actual_return_date is not None:
            raise ValueError("Книга уже возвращена")

        book = self.book_repo.get_by_id(loan.book_id)
        if not book:
            raise ValueError("Book not found")

        # корректное увеличение: +1, НЕ присваивать total_count
        book.available_count += 1
        if book.available_count > book.total_count:
            # защита от логических ошибок
            book.available_count = book.total_count
        self.book_repo.update(book)

        loan.actual_return_date = date.today()
        self.loan_repo.update(loan)

    def get_active_loans(self) -> list[Loan]:
        return self.loan_repo.get_active_loans()

    def get_all_loans(self) -> list[Loan]:
        return self.loan_repo.get_all()

    def get_overdue_loans(self, today: date | None = None) -> list[Loan]:
        return self.loan_repo.get_overdue_loans(today=today)


# ===================== GUI (tkinter) =====================

class LibraryApp(tk.Tk):
    def __init__(self, service: LibraryService):
        super().__init__()
        self.title("Library Manager")
        self.geometry("900x600")
        self.service = service

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.books_frame = BooksFrame(self.notebook, self.service)
        self.readers_frame = ReadersFrame(self.notebook, self.service)
        self.loans_frame = LoansFrame(self.notebook, self.service)
        self.reports_frame = ReportsFrame(self.notebook, self.service)

        self.notebook.add(self.books_frame, text="Книги")
        self.notebook.add(self.readers_frame, text="Читатели")
        self.notebook.add(self.loans_frame, text="Выдача / Возврат")
        self.notebook.add(self.reports_frame, text="Отчёты")


class BooksFrame(ttk.Frame):
    def __init__(self, parent, service: LibraryService):
        super().__init__(parent)
        self.service = service

        # Верхняя панель поиска
        search_frame = ttk.Frame(self)
        search_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(search_frame, text="Название:").pack(side=tk.LEFT)
        self.search_title_var = tk.StringVar()
        ttk.Entry(search_frame, textvariable=self.search_title_var, width=20).pack(side=tk.LEFT, padx=5)

        ttk.Label(search_frame, text="Автор:").pack(side=tk.LEFT)
        self.search_author_var = tk.StringVar()
        ttk.Entry(search_frame, textvariable=self.search_author_var, width=20).pack(side=tk.LEFT, padx=5)

        ttk.Button(search_frame, text="Поиск", command=self.search_books).pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Сброс", command=self.load_books).pack(side=tk.LEFT, padx=5)

        # Таблица
        columns = ("id", "title", "author", "genre", "inventory_number", "total_count", "available_count", "status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("id", width=40)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Нижняя панель кнопок
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(btn_frame, text="Добавить книгу", command=self.add_book).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Редактировать книгу", command=self.edit_book).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Удалить книгу", command=self.delete_book).pack(side=tk.LEFT, padx=5)

        self.load_books()

    def load_books(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        books = self.service.get_all_books()
        for b in books:
            self.tree.insert("", tk.END, values=(b.id, b.title, b.author, b.genre,
                                                 b.inventory_number, b.total_count,
                                                 b.available_count, b.status))

    def search_books(self):
        title = self.search_title_var.get().strip()
        author = self.search_author_var.get().strip()
        for row in self.tree.get_children():
            self.tree.delete(row)
        books = self.service.search_books(title, author)
        for b in books:
            self.tree.insert("", tk.END, values=(b.id, b.title, b.author, b.genre,
                                                 b.inventory_number, b.total_count,
                                                 b.available_count, b.status))

    def _get_selected_book_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите книгу")
            return None
        item = self.tree.item(selected[0])
        book_id = item["values"][0]
        return int(book_id)

    def add_book(self):
        BookDialog(self, self.service)

    def edit_book(self):
        book_id = self._get_selected_book_id()
        if not book_id:
            return
        book = self.service.get_book_by_id(book_id)
        if book:
            BookDialog(self, self.service, book=book)

    def delete_book(self):
        book_id = self._get_selected_book_id()
        if not book_id:
            return
        if messagebox.askyesno("Подтверждение", "Удалить выбранную книгу?"):
            self.service.delete_book(book_id)
            self.load_books()


class BookDialog(tk.Toplevel):
    def __init__(self, parent: BooksFrame, service: LibraryService, book: Book | None = None):
        super().__init__(parent)
        self.parent = parent
        self.service = service
        self.book = book
        self.title("Книга")

        self.resizable(False, False)

        ttk.Label(self, text="Название:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Автор:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Жанр:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Инв. номер:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Общее кол-во:").grid(row=4, column=0, sticky="w", padx=5, pady=5)

        self.title_var = tk.StringVar()
        self.author_var = tk.StringVar()
        self.genre_var = tk.StringVar()
        self.inv_var = tk.StringVar()
        self.total_var = tk.StringVar()

        ttk.Entry(self, textvariable=self.title_var, width=40).grid(row=0, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.author_var, width=40).grid(row=1, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.genre_var, width=40).grid(row=2, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.inv_var, width=40).grid(row=3, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.total_var, width=40).grid(row=4, column=1, padx=5, pady=5)

        if book:
            self.title_var.set(book.title)
            self.author_var.set(book.author)
            self.genre_var.set(book.genre)
            self.inv_var.set(book.inventory_number)
            self.total_var.set(str(book.total_count))

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="Сохранить", command=self.save).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side=tk.LEFT, padx=5)

        self.grab_set()
        self.wait_window(self)

    def save(self):
        try:
            title = self.title_var.get().strip()
            author = self.author_var.get().strip()
            genre = self.genre_var.get().strip()
            inv = self.inv_var.get().strip()
            total = int(self.total_var.get().strip())

            if not title or not author or not inv:
                messagebox.showerror("Ошибка", "Название, автор и инв. номер обязательны")
                return

            if self.book is None:
                self.service.create_book(title, author, genre, inv, total)
            else:
                self.book.title = title
                self.book.author = author
                self.book.genre = genre
                self.book.inventory_number = inv
                # корректируем доступное количество при изменении total
                if total < self.book.total_count and self.book.available_count > total:
                    # не даём сделать меньше, чем уже выдано
                    messagebox.showerror("Ошибка", "Нельзя уменьшить общее кол-во ниже выданного")
                    return
                self.book.total_count = total
                if self.book.available_count > self.book.total_count:
                    self.book.available_count = self.book.total_count
                self.service.update_book(self.book)

            self.parent.load_books()
            self.destroy()
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))


class ReadersFrame(ttk.Frame):
    def __init__(self, parent, service: LibraryService):
        super().__init__(parent)
        self.service = service

        columns = ("id", "full_name", "card_number", "phone", "email", "is_blocked")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("id", width=40)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(btn_frame, text="Добавить", command=self.add_reader).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Редактировать", command=self.edit_reader).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Удалить", command=self.delete_reader).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Блокировать", command=self.block_reader).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Разблокировать", command=self.unblock_reader).pack(side=tk.LEFT, padx=5)

        self.load_readers()

    def load_readers(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        readers = self.service.get_all_readers()
        for r in readers:
            self.tree.insert("", tk.END, values=(r.id, r.full_name, r.card_number,
                                                 r.phone, r.email,
                                                 "Да" if r.is_blocked else "Нет"))

    def _get_selected_reader_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите читателя")
            return None
        item = self.tree.item(selected[0])
        reader_id = item["values"][0]
        return int(reader_id)

    def add_reader(self):
        ReaderDialog(self, self.service)

    def edit_reader(self):
        reader_id = self._get_selected_reader_id()
        if not reader_id:
            return
        reader = self.service.get_reader_by_id(reader_id)
        if reader:
            ReaderDialog(self, self.service, reader=reader)

    def delete_reader(self):
        reader_id = self._get_selected_reader_id()
        if not reader_id:
            return
        if messagebox.askyesno("Подтверждение", "Удалить выбранного читателя?"):
            self.service.reader_repo.delete(reader_id)
            self.load_readers()

    def block_reader(self):
        reader_id = self._get_selected_reader_id()
        if not reader_id:
            return
        self.service.block_reader(reader_id)
        self.load_readers()

    def unblock_reader(self):
        reader_id = self._get_selected_reader_id()
        if not reader_id:
            return
        self.service.unblock_reader(reader_id)
        self.load_readers()


class ReaderDialog(tk.Toplevel):
    def __init__(self, parent: ReadersFrame, service: LibraryService, reader: Reader | None = None):
        super().__init__(parent)
        self.parent = parent
        self.service = service
        self.reader = reader

        self.title("Читатель")
        self.resizable(False, False)

        ttk.Label(self, text="ФИО:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="№ билета:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Телефон:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        ttk.Label(self, text="Email:").grid(row=3, column=0, sticky="w", padx=5, pady=5)

        self.name_var = tk.StringVar()
        self.card_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()

        ttk.Entry(self, textvariable=self.name_var, width=40).grid(row=0, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.card_var, width=40).grid(row=1, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.phone_var, width=40).grid(row=2, column=1, padx=5, pady=5)
        ttk.Entry(self, textvariable=self.email_var, width=40).grid(row=3, column=1, padx=5, pady=5)

        if reader:
            self.name_var.set(reader.full_name)
            self.card_var.set(reader.card_number)
            self.phone_var.set(reader.phone)
            self.email_var.set(reader.email)

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="Сохранить", command=self.save).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side=tk.LEFT, padx=5)

        self.grab_set()
        self.wait_window(self)

    def save(self):
        try:
            name = self.name_var.get().strip()
            card = self.card_var.get().strip()
            phone = self.phone_var.get().strip()
            email = self.email_var.get().strip()
            if not name or not card:
                messagebox.showerror("Ошибка", "ФИО и № билета обязательны")
                return
            if self.reader is None:
                self.service.create_reader(name, card, phone, email)
            else:
                self.reader.full_name = name
                self.reader.card_number = card
                self.reader.phone = phone
                self.reader.email = email
                self.service.update_reader(self.reader)

            self.parent.load_readers()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class LoansFrame(ttk.Frame):
    def __init__(self, parent, service: LibraryService):
        super().__init__(parent)
        self.service = service

        # верхняя панель с кнопками
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(btn_frame, text="Оформить выдачу", command=self.issue_book).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Оформить возврат", command=self.return_book).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Обновить", command=self.load_loans).pack(side=tk.LEFT, padx=5)

        # таблица активных выдач
        columns = ("id", "book_id", "reader_id", "loan_date", "planned_return_date")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("id", width=40)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.load_loans()

    def load_loans(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        loans = self.service.get_active_loans()
        for l in loans:
            self.tree.insert("", tk.END, values=(
                l.id,
                l.book_id,
                l.reader_id,
                l.loan_date.isoformat(),
                l.planned_return_date.isoformat()
            ))

    def _get_selected_loan_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите запись о выдаче")
            return None
        item = self.tree.item(selected[0])
        loan_id = item["values"][0]
        return int(loan_id)

    def issue_book(self):
        IssueDialog(self, self.service)

    def return_book(self):
        loan_id = self._get_selected_loan_id()
        if not loan_id:
            return
        try:
            self.service.return_book(loan_id)
            messagebox.showinfo("Успех", "Книга возвращена")
            self.load_loans()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class IssueDialog(tk.Toplevel):
    def __init__(self, parent: LoansFrame, service: LibraryService):
        super().__init__(parent)
        self.parent = parent
        self.service = service

        self.title("Оформление выдачи")
        self.resizable(False, False)

        # выбор читателя
        ttk.Label(self, text="Читатель (id - ФИО):").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.reader_var = tk.StringVar()
        self.reader_combo = ttk.Combobox(self, textvariable=self.reader_var, width=40, state="readonly")
        readers = self.service.get_all_readers()
        self.reader_items = readers
        reader_display = [f"{r.id} - {r.full_name}" for r in readers]
        self.reader_combo["values"] = reader_display
        self.reader_combo.grid(row=0, column=1, padx=5, pady=5)

        # выбор книги
        ttk.Label(self, text="Книга (id - Название):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.book_var = tk.StringVar()
        self.book_combo = ttk.Combobox(self, textvariable=self.book_var, width=40, state="readonly")
        books = self.service.get_all_books()
        books = [b for b in books if b.available_count > 0 and b.status == "available"]
        self.book_items = books
        book_display = [f"{b.id} - {b.title}" for b in books]
        self.book_combo["values"] = book_display
        self.book_combo.grid(row=1, column=1, padx=5, pady=5)

        # плановая дата возврата
        ttk.Label(self, text="Плановая дата возврата (YYYY-MM-DD):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.date_var = tk.StringVar()
        # по умолчанию +14 дней (упрощенно: добавим 14*24*3600)
        default_date = date.today().toordinal() + 14
        default_date = date.fromordinal(default_date)
        self.date_var.set(default_date.isoformat())
        ttk.Entry(self, textvariable=self.date_var, width=20).grid(row=2, column=1, padx=5, pady=5)

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Button(btn_frame, text="Выдать", command=self.issue).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side=tk.LEFT, padx=5)

        self.grab_set()
        self.wait_window(self)

    def issue(self):
        try:
            reader_index = self.reader_combo.current()
            book_index = self.book_combo.current()
            if reader_index == -1 or book_index == -1:
                messagebox.showerror("Ошибка", "Выберите читателя и книгу")
                return
            reader = self.reader_items[reader_index]
            book = self.book_items[book_index]
            planned_str = self.date_var.get().strip()
            planned_date = date.fromisoformat(planned_str)

            self.service.issue_book(book.id, reader.id, planned_date)
            messagebox.showinfo("Успех", "Выдача оформлена")
            self.parent.load_loans()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class ReportsFrame(ttk.Frame):
    def __init__(self, parent, service: LibraryService):
        super().__init__(parent)
        self.service = service

        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(btn_frame, text="Книги на руках", command=self.show_active_loans).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Просроченные книги", command=self.show_overdue).pack(side=tk.LEFT, padx=5)

        columns = ("loan_id", "book_title", "reader_name", "loan_date", "planned_return_date")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("loan_id", width=60)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def _clear_tree(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

    def show_active_loans(self):
        self._clear_tree()
        loans = self.service.get_active_loans()
        for l in loans:
            book = self.service.get_book_by_id(l.book_id)
            reader = self.service.get_reader_by_id(l.reader_id)
            self.tree.insert("", tk.END, values=(
                l.id,
                book.title if book else f"#{l.book_id}",
                reader.full_name if reader else f"#{l.reader_id}",
                l.loan_date.isoformat(),
                l.planned_return_date.isoformat()
            ))

    def show_overdue(self):
        self._clear_tree()
        overdue = self.service.get_overdue_loans()
        for l in overdue:
            book = self.service.get_book_by_id(l.book_id)
            reader = self.service.get_reader_by_id(l.reader_id)
            self.tree.insert("", tk.END, values=(
                l.id,
                book.title if book else f"#{l.book_id}",
                reader.full_name if reader else f"#{l.reader_id}",
                l.loan_date.isoformat(),
                l.planned_return_date.isoformat()
            ))


# ===================== ENTRY POINT =====================

def main():
    db = Database(DB_FILE)
    book_repo = BookRepository(db)
    reader_repo = ReaderRepository(db)
    loan_repo = LoanRepository(db)
    service = LibraryService(book_repo, reader_repo, loan_repo)

    app = LibraryApp(service)
    app.mainloop()


if __name__ == "__main__":
    main()
