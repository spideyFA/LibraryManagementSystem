# 📚 LibraryOS — OOP Library Management System

A full-stack Library Management System built with **Python + FastAPI + MongoDB**, designed to demonstrate every major **Object-Oriented Programming (OOP)** concept through a real-world application.

---

## 🎯 OOP Concepts Demonstrated

| Concept | Where It's Used |
|---|---|
| **Classes & Objects** | `Book`, `Member`, `LibraryItem` and all model classes |
| **Encapsulation** | Private attributes (`__id`, `__password_hash`) with getters/setters |
| **Inheritance (Single)** | `Book` and `Magazine` extend `LibraryItem` |
| **Inheritance (Multiple)** | `PremiumMember` extends both `Member` and `DigitalAccessMixin` |
| **Polymorphism** | `calculate_fine()` overridden differently in each item type |
| **Abstraction** | `AbstractLibraryItem` ABC with abstract methods |
| **Magic Methods** | `__str__`, `__repr__`, `__eq__`, `__lt__` in model classes |
| **Class & Static Methods** | `BookService.from_dict()`, `MemberService.validate_email()` |
| **Properties** | `@property` decorators for controlled attribute access |

---

## 🗂️ Project Structure

```
library-oop-project/
│
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── requirements.txt
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # App settings (MongoDB URI, etc.)
│   │   └── database.py          # MongoDB connection
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractLibraryItem (ABC) + Mixin
│   │   ├── book.py              # Book, Magazine (Inheritance + Polymorphism)
│   │   └── member.py            # Member, PremiumMember (Multiple Inheritance)
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── book_service.py      # CRUD logic for books
│   │   ├── member_service.py    # CRUD logic for members
│   │   └── loan_service.py      # Borrowing, returning, fines
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── books.py             # /api/books endpoints
│   │   ├── members.py           # /api/members endpoints
│   │   └── loans.py             # /api/loans endpoints
│   │
│   └── utils/
│       ├── __init__.py
│       └── helpers.py           # Utility functions (static methods demo)
│
└── frontend/
    ├── index.html               # Main SPA page
    ├── static/
    │   ├── css/
    │   │   └── style.css
    │   └── js/
    │       └── app.js
    └── templates/               # (reserved for Jinja2 if needed)
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- MongoDB Atlas account (or local MongoDB)
- A modern browser

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/library-oop-project.git
cd library-oop-project
```

### 2. Set Up the Backend
```bash
cd backend
pip install -r requirements.txt
```

### 3. Configure MongoDB
Create a `.env` file in the `backend/` directory:
```env
MONGODB_URI=mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/
DB_NAME=library_db
```

### 4. Run the Backend
```bash
uvicorn main:app --reload --port 8000
```

### 5. Open the Frontend
Open `frontend/index.html` directly in your browser, or serve it:
```bash
cd ../frontend
python -m http.server 5500
```
Then visit `http://localhost:5500`

---

## 📡 API Endpoints

### Books
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/books` | List all books |
| POST | `/api/books` | Add a new book |
| GET | `/api/books/{id}` | Get book by ID |
| PUT | `/api/books/{id}` | Update a book |
| DELETE | `/api/books/{id}` | Delete a book |

### Members
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/members` | List all members |
| POST | `/api/members` | Register a member |
| GET | `/api/members/{id}` | Get member by ID |
| PUT | `/api/members/{id}` | Update member |
| DELETE | `/api/members/{id}` | Remove member |

### Loans
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/loans` | List all loans |
| POST | `/api/loans/borrow` | Borrow a book |
| PUT | `/api/loans/return/{loan_id}` | Return a book |
| GET | `/api/loans/member/{member_id}` | Member's loan history |

---

## 🧠 OOP Deep Dive

### Abstraction — `AbstractLibraryItem`
```python
from abc import ABC, abstractmethod

class AbstractLibraryItem(ABC):
    @abstractmethod
    def calculate_fine(self, days_overdue: int) -> float: ...

    @abstractmethod
    def get_item_type(self) -> str: ...
```

### Inheritance + Polymorphism — `Book` vs `Magazine`
```python
class Book(LibraryItem):
    def calculate_fine(self, days_overdue):
        return days_overdue * 0.50  # $0.50/day

class Magazine(LibraryItem):
    def calculate_fine(self, days_overdue):
        return days_overdue * 0.20  # $0.20/day (cheaper)
```

### Multiple Inheritance — `PremiumMember`
```python
class PremiumMember(Member, DigitalAccessMixin):
    def get_borrow_limit(self):
        return 10  # Premium gets 10, regular gets 3
```

---

## 🛠️ Tech Stack

- **Backend**: Python 3.10+, FastAPI, Pydantic v2, Motor (async MongoDB)
- **Database**: MongoDB Atlas
- **Frontend**: Vanilla HTML/CSS/JavaScript (no build tools needed)
- **Dev Tools**: Uvicorn, python-dotenv

---

## 📄 License
MIT License — feel free to use for learning and projects.
