# TaskVault (Tkinter To-Do App)

TaskVault is a desktop To-Do application built with Python and Tkinter.
It supports login/register, task management, categories, filtering, search, and due date picking.

## Features

- Login and Register (stored in local JSON)
- Add, edit, complete, undo, and delete tasks
- Category management
  - Add new category
  - Delete category (tasks are reassigned safely)
- Filters
  - Category filter
  - Status filter (All, Pending, Completed)
  - Live search
- Due date picker using tkcalendar
- Data persistence with storage.json

## Project Structure

- main.py: Main application code
- storage.json: Local data storage for users, credentials, categories, and tasks

## Requirements

- Windows (or any OS with Python + Tkinter support)
- Python 3.12+ recommended
- Package: tkcalendar

## Installation

Use the same Python interpreter for install and run.

Example with Python 3.12:

python -m pip install tkcalendar

Or with explicit interpreter path:

C:/Python312/python.exe -m pip install tkcalendar

## Run

From project folder:

python main.py

Or explicitly:

C:/Python312/python.exe main.py

## VS Code Interpreter Setup

If Run button uses wrong Python version:

1. Press Ctrl+Shift+P
2. Select Python: Select Interpreter
3. Choose C:/Python312/python.exe (or your preferred one)
4. Reload VS Code window

## Common Error

ModuleNotFoundError: No module named tkcalendar

Reason:

- Package was installed to a different Python version than the one used to run the app.

Fix:

- Install tkcalendar using the exact interpreter used to run main.py.

Example:

C:/Users/DELL/AppData/Local/Programs/Python/Python313/python.exe -m pip install tkcalendar
C:/Users/DELL/AppData/Local/Programs/Python/Python313/python.exe main.py

## Data Format (storage.json)

The app keeps data in this shape:

{
"users": {
"username": [
{
"title": "Task title",
"description": "Task description",
"category": "MTIT",
"due_date": "2026-04-23",
"status": "pending"
}
]
},
"credentials": {
"username": "password"
},
"categories": ["MTIT", "research"]
}

## Notes

- This project stores passwords in plain text in storage.json for demo/learning purposes.
- Do not use this design in production without proper hashing and security.
