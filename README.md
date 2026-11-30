# Django Trainee Assignment

## Project Overview

This repository contains the complete technical assignment implementation for the Django Trainee position. The project is split into two primary applications:

1. **`signals_demo`**: A rigorous, empirical demonstration addressing three fundamental questions concerning the execution model of Django signals:
   - Synchronous vs. asynchronous execution.
   - Thread identity of the caller and receiver.
   - Database transaction behavior (autocommit vs. `transaction.atomic()`).
2. **`rectangle_demo`**: An iterable `Rectangle` class implementing Python's iterator protocol to yield dimension dictionaries sequentially.

The project provides live REST endpoints returning observed behavioral data along with a full test suite.

---

## Technologies Used

- **Python**: 3.14.7
- **Django**: 6.1.3
- **Database**: SQLite3
- **Version Control**: Git

---

## Python and Django Versions

- **Python Version**: 3.14.7
- **Django Version**: 6.1.3

---

## Project Folder Structure

```
Django_test/
│
├── venv/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── db.sqlite3
│
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── signals_demo/
│   ├── __init__.py
│   ├── apps.py
│   ├── models.py
│   ├── signals.py
│   ├── urls.py
│   ├── views.py
│   ├── tests.py
│   └── migrations/
│       ├── __init__.py
│       └── 0001_initial.py
│
└── rectangle_demo/
    ├── __init__.py
    ├── apps.py
    ├── models.py
    ├── rectangle.py
    ├── urls.py
    ├── views.py
    ├── tests.py
    └── migrations/
        └── __init__.py
```

---

## Virtual Environment Setup

### 1. Create Virtual Environment

From within the `Django_test` root folder:

```bash
python -m venv venv
```

### 2. Activate Virtual Environment

- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  .\venv\Scripts\activate.bat
  ```
- **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```

---

## Dependency Installation

Upgrade pip and install the required dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Database Migrations

Apply migrations to initialize the SQLite database:

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Development Server Startup

Run the development server locally:

```bash
python manage.py runserver
```

The server starts at `http://127.0.0.1:8000/`.

---

## Available Application URLs

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/signals/` | GET | Overview of all three signal questions and links to demonstrations |
| `/signals/synchronous/` | GET | Demonstrates that Django signals execute synchronously by default |
| `/signals/thread/` | GET | Demonstrates that Django signals run in the caller's thread |
| `/signals/transaction/` | GET | Demonstrates transaction behavior in autocommit and atomic blocks |
| `/rectangle/` | GET | Demonstrates iterating over the custom `Rectangle` class |

---

## Running Automated Tests

Run the full test suite using Django's test runner:

```bash
python manage.py test -v 2
```

To run tests for individual applications:

```bash
python manage.py test signals_demo
python manage.py test rectangle_demo
```

---

## Technical Explanations

### Django Signals: Question 1 — Synchronous vs. Asynchronous Execution

**Question:** By default, are Django signals executed synchronously or asynchronously?

**Conclusion:** Django signals execute **synchronously** by default.

**Technical Explanation & Proof:**
- Django's signal dispatcher is implemented synchronously within `django.dispatch.dispatcher.Signal.send()`.
- When `instance.save()` is invoked, Django fires the `post_save` signal. The caller's execution thread iterates synchronously through all connected receiver functions and invokes each one in order.
- In `signals_demo/signals.py`, a receiver connected to `post_save` on `SyncModel` performs work (`time.sleep(0.1)`).
- Execution timing recorded by the caller proves:
  1. `caller_before_save` is logged.
  2. `receiver_started` is logged.
  3. `receiver_completed` is logged.
  4. `caller_after_save` is logged.
- The caller thread does not regain control until the receiver function completes its execution. The total save duration equals the caller's database write time plus the receiver's execution duration.

---

### Django Signals: Question 2 — Thread Execution Context

**Question:** Do Django signals run in the same thread as the caller?

**Conclusion:** Django signals run in the **same thread** as the caller by default.

**Technical Explanation & Proof:**
- Django does not spawn child threads or delegate signal execution to a background worker pool when dispatching signals.
- In `signals_demo/signals.py`, the signal receiver queries the current thread ID using `threading.get_ident()`.
- The caller records its own thread ID immediately before calling `ThreadModel.objects.create()`.
- Both the caller thread ID and receiver thread ID match identically (`caller_thread_id == receiver_thread_id`).
- This confirms that signal handling occurs in-line within the caller's active thread.

---

### Django Signals: Question 3 — Database Transaction Context

**Question:** By default, do Django signals run in the same database transaction as the caller?

**Conclusion:** Django signals participate in the **same database transaction / connection state** as the caller.

**Technical Explanation & Proof:**
The implementation distinguishes between Django's default autocommit mode and explicit atomic transaction blocks:

1. **Scenario A — Model save inside `transaction.atomic()`:**
   - The caller starts an explicit atomic transaction using `with transaction.atomic():`.
   - The caller creates a `TransactionModel` record.
   - The `post_save` receiver executes and creates an `AuditRecord` in the database.
   - An exception is raised inside the atomic block, triggering a transaction rollback.
   - Outside the atomic block, database queries confirm that **both** the caller's `TransactionModel` record and the receiver's `AuditRecord` were rolled back completely (`count == 0`).
   - This proves the receiver's database operations participate in the caller's open atomic transaction.

2. **Scenario B — Model save without `transaction.atomic()` (Default Autocommit):**
   - The caller saves a model instance without an explicit transaction block.
   - Django operates under standard autocommit mode (`connection.in_atomic_block == False`, `connection.get_autocommit() == True`).
   - The model save commits immediately upon query completion.
   - The receiver executes and creates an `AuditRecord`, which also commits immediately.
   - Both records persist independently in the database.

---

### Custom Classes: Rectangle Class

**Topic:** Custom Iterable Classes in Python

**Implementation Details:**
- Defined in `rectangle_demo/rectangle.py`.
- Initialized with explicit integer dimensions: `Rectangle(length: int, width: int)`.
- Implements Python's iterator protocol using `__iter__()` and `__next__()`.
- Uses an internal index tracker `_index` reset to `0` on each `__iter__()` call, supporting multiple consecutive iterations.
- On the first step (`_index == 0`), returns `{'length': self.length}`.
- On the second step (`_index == 1`), returns `{'width': self.width}`.
- On subsequent steps (`_index >= 2`), raises `StopIteration`.
- Does not inherit from Django models or external dependencies.

---

### Expected Rectangle Iteration Output

```python
rectangle = Rectangle(10, 5)

for item in rectangle:
    print(item)
```

**Output:**
```
{'length': 10}
{'width': 5}
```
