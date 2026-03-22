# Student Management System (Streamlit + Python)

An attractive student management dashboard built with Streamlit.  
Stores data in SQLite and supports uploading a student photo from your gallery.

## Features
- Add students: **ID, Name, Class, Course, Age, Photo**
- View/search/filter students
- Edit and delete students
- Dashboard metrics (counts, averages, course breakdown)

## Setup (Windows PowerShell)

### 1) Install dependencies
From this folder:

```powershell
py -m pip install -r requirements.txt
```

### 2) Run the app

```powershell
py -m streamlit run app.py
```

Streamlit will open in your browser automatically.

## Notes
- Data is stored in `data/students.db`
- Uploaded images are saved under `data/images/`

