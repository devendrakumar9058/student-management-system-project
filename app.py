from __future__ import annotations

import os
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import streamlit as st
from PIL import Image


APP_TITLE = "Student Management System"
DATA_DIR = Path("data")
DB_PATH = DATA_DIR / "students.db"
IMAGES_DIR = DATA_DIR / "images"


@dataclass(frozen=True)
class Student:
    student_id: str
    name: str
    student_class: str
    course: str
    age: int
    image_path: str | None
    created_at: int
    updated_at: int


def _ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)


def _connect() -> sqlite3.Connection:
    _ensure_dirs()
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def _init_db() -> None:
    with _connect() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                student_class TEXT NOT NULL,
                course TEXT NOT NULL,
                age INTEGER NOT NULL,
                image_path TEXT,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            )
            """
        )
        con.execute("CREATE INDEX IF NOT EXISTS idx_students_course ON students(course)")
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_students_class ON students(student_class)"
        )


def _now_ts() -> int:
    return int(time.time())


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def _validate_student_id(student_id: str) -> str:
    student_id = _clean_text(student_id)
    if not student_id:
        raise ValueError("Student ID is required.")
    if len(student_id) > 40:
        raise ValueError("Student ID is too long (max 40 characters).")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", student_id):
        raise ValueError(
            "Student ID can contain letters/numbers and . _ - (no spaces)."
        )
    return student_id


def _validate_age(age: Any) -> int:
    try:
        age_int = int(age)
    except Exception as e:
        raise ValueError("Age must be a number.") from e
    if age_int < 3 or age_int > 120:
        raise ValueError("Age must be between 3 and 120.")
    return age_int


def _save_uploaded_image(student_id: str, uploaded_file) -> str:
    # We re-encode as PNG for consistency and safety.
    img = Image.open(uploaded_file)
    img = img.convert("RGB")
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", student_id)
    out_path = IMAGES_DIR / f"{safe_id}_{_now_ts()}.png"
    img.save(out_path, format="PNG", optimize=True)
    return str(out_path.as_posix())


def db_get_student(student_id: str) -> Student | None:
    with _connect() as con:
        row = con.execute(
            "SELECT * FROM students WHERE student_id = ?",
            (student_id,),
        ).fetchone()
    if not row:
        return None
    return Student(
        student_id=row["student_id"],
        name=row["name"],
        student_class=row["student_class"],
        course=row["course"],
        age=row["age"],
        image_path=row["image_path"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def db_upsert_student(
    *,
    student_id: str,
    name: str,
    student_class: str,
    course: str,
    age: int,
    image_path: str | None,
    mode: Literal["insert", "update"],
) -> None:
    ts = _now_ts()
    with _connect() as con:
        if mode == "insert":
            con.execute(
                """
                INSERT INTO students(student_id, name, student_class, course, age, image_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (student_id, name, student_class, course, age, image_path, ts, ts),
            )
        else:
            con.execute(
                """
                UPDATE students
                SET name = ?, student_class = ?, course = ?, age = ?, image_path = ?, updated_at = ?
                WHERE student_id = ?
                """,
                (name, student_class, course, age, image_path, ts, student_id),
            )


def db_delete_student(student_id: str) -> None:
    with _connect() as con:
        row = con.execute(
            "SELECT image_path FROM students WHERE student_id = ?",
            (student_id,),
        ).fetchone()
        con.execute("DELETE FROM students WHERE student_id = ?", (student_id,))

    if row and row["image_path"]:
        try:
            p = Path(str(row["image_path"]))
            if p.exists():
                p.unlink()
        except Exception:
            # If file deletion fails, we still keep DB consistent.
            pass


def db_list_students() -> pd.DataFrame:
    with _connect() as con:
        df = pd.read_sql_query(
            "SELECT student_id, name, student_class, course, age, image_path, created_at, updated_at FROM students ORDER BY updated_at DESC",
            con,
        )
    return df


def _inject_css() -> None:
    st.markdown(
        """
        <style>
          .app-title {
            font-size: 2.1rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            margin: 0.25rem 0 0.25rem 0;
          }
          .app-subtitle {
            color: rgba(15, 23, 42, 0.72);
            margin-top: 0;
            margin-bottom: 1.25rem;
          }
          .card {
            background: #FFFFFF;
            border: 1px solid rgba(2, 6, 23, 0.10);
            border-radius: 18px;
            padding: 14px 16px;
            box-shadow: 0 10px 30px rgba(2, 6, 23, 0.06);
          }
          .kpi {
            display: grid;
            grid-template-columns: 1fr;
            gap: 4px;
          }
          .kpi .label {
            font-size: 0.85rem;
            color: rgba(15, 23, 42, 0.70);
          }
          .kpi .value {
            font-size: 1.65rem;
            font-weight: 800;
            letter-spacing: -0.02em;
          }
          .pill {
            display: inline-block;
            padding: 6px 10px;
            border-radius: 999px;
            background: rgba(79, 70, 229, 0.10);
            color: #3730A3;
            font-size: 0.85rem;
            font-weight: 600;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _page_header() -> None:
    st.markdown(f"<div class='app-title'>{APP_TITLE}</div>", unsafe_allow_html=True)
    st.markdown(
        "<p class='app-subtitle'>Add, manage, and visualize student records with photos.</p>",
        unsafe_allow_html=True,
    )


def _kpi_card(label: str, value: str, hint: str | None = None) -> None:
    extra = f"<span class='pill'>{hint}</span>" if hint else ""
    st.markdown(
        f"""
        <div class="card">
          <div class="kpi">
            <div class="label">{label} {extra}</div>
            <div class="value">{value}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(df: pd.DataFrame) -> None:
    _page_header()

    c1, c2, c3, c4 = st.columns(4)
    total = int(df.shape[0])
    avg_age = float(df["age"].mean()) if total else 0.0
    courses = int(df["course"].nunique()) if total else 0
    classes = int(df["student_class"].nunique()) if total else 0

    with c1:
        _kpi_card("Total Students", f"{total}", "Live")
    with c2:
        _kpi_card("Average Age", f"{avg_age:.1f}")
    with c3:
        _kpi_card("Courses", f"{courses}")
    with c4:
        _kpi_card("Classes", f"{classes}")

    st.write("")

    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.subheader("Students (latest updates)")
        if total == 0:
            st.info("No students yet. Use **Add Student** to create your first record.")
        else:
            show_cols = ["student_id", "name", "student_class", "course", "age"]
            st.dataframe(
                df[show_cols],
                use_container_width=True,
                hide_index=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.subheader("Course breakdown")
        if total == 0:
            st.caption("Add students to see charts.")
        else:
            course_counts = (
                df.groupby("course")["student_id"].count().sort_values(ascending=False)
            )
            st.bar_chart(course_counts, height=320)
        st.markdown("</div>", unsafe_allow_html=True)


def render_add_student() -> None:
    _page_header()
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.subheader("Add Student")
    st.caption("Upload a photo from your gallery (JPG/PNG/WEBP).")

    with st.form("add_student_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            student_id = st.text_input("Student ID", placeholder="e.g. STU-1001")
            name = st.text_input("Student Name", placeholder="e.g. Ayesha Khan")
            student_class = st.text_input("Class", placeholder="e.g. 10-A")
        with c2:
            course = st.text_input("Course", placeholder="e.g. Computer Science")
            age = st.number_input("Age", min_value=3, max_value=120, value=18, step=1)
            photo = st.file_uploader(
                "Student Picture",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=False,
            )

        submitted = st.form_submit_button("Save Student", type="primary")

    if submitted:
        try:
            sid = _validate_student_id(student_id)
            if db_get_student(sid):
                raise ValueError("That Student ID already exists. Use Edit to update it.")

            nm = _clean_text(name)
            if not nm:
                raise ValueError("Student name is required.")

            cl = _clean_text(student_class)
            if not cl:
                raise ValueError("Class is required.")

            crs = _clean_text(course)
            if not crs:
                raise ValueError("Course is required.")

            age_int = _validate_age(age)
            image_path = _save_uploaded_image(sid, photo) if photo else None

            db_upsert_student(
                student_id=sid,
                name=nm,
                student_class=cl,
                course=crs,
                age=age_int,
                image_path=image_path,
                mode="insert",
            )
            st.success("Student saved.")
            st.balloons()
        except Exception as e:
            st.error(str(e))

    st.markdown("</div>", unsafe_allow_html=True)


def render_manage_students(df: pd.DataFrame) -> None:
    _page_header()

    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.subheader("Search & Manage")

    if df.empty:
        st.info("No students found. Add some students first.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    c1, c2, c3 = st.columns([1.4, 1, 1])
    with c1:
        q = st.text_input("Search", placeholder="Search by ID or name...")
    with c2:
        class_filter = st.selectbox(
            "Class",
            options=["All"] + sorted(df["student_class"].dropna().unique().tolist()),
        )
    with c3:
        course_filter = st.selectbox(
            "Course", options=["All"] + sorted(df["course"].dropna().unique().tolist())
        )

    view = df.copy()
    if q.strip():
        qq = q.strip().lower()
        view = view[
            view["student_id"].str.lower().str.contains(qq)
            | view["name"].str.lower().str.contains(qq)
        ]
    if class_filter != "All":
        view = view[view["student_class"] == class_filter]
    if course_filter != "All":
        view = view[view["course"] == course_filter]

    st.write("")
    st.caption(f"Showing {len(view)} of {len(df)} students.")

    st.dataframe(
        view[["student_id", "name", "student_class", "course", "age"]],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("Edit / Delete")
    selected_id = st.selectbox(
        "Select Student ID",
        options=view["student_id"].tolist(),
    )
    student = db_get_student(selected_id) if selected_id else None
    if not student:
        st.warning("Select a student to edit.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    e1, e2 = st.columns([1, 1])
    with e1:
        if student.image_path and Path(student.image_path).exists():
            st.image(student.image_path, caption=f"{student.name}", width=220)
        else:
            st.caption("No photo uploaded.")

    with e2:
        with st.form("edit_form"):
            name = st.text_input("Student Name", value=student.name)
            student_class = st.text_input("Class", value=student.student_class)
            course = st.text_input("Course", value=student.course)
            age = st.number_input(
                "Age",
                min_value=3,
                max_value=120,
                value=int(student.age),
                step=1,
            )
            new_photo = st.file_uploader(
                "Replace Picture (optional)",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=False,
            )
            save = st.form_submit_button("Update Student", type="primary")

        if save:
            try:
                nm = _clean_text(name)
                cl = _clean_text(student_class)
                crs = _clean_text(course)
                if not nm:
                    raise ValueError("Student name is required.")
                if not cl:
                    raise ValueError("Class is required.")
                if not crs:
                    raise ValueError("Course is required.")
                age_int = _validate_age(age)

                image_path = student.image_path
                if new_photo:
                    image_path = _save_uploaded_image(student.student_id, new_photo)

                db_upsert_student(
                    student_id=student.student_id,
                    name=nm,
                    student_class=cl,
                    course=crs,
                    age=age_int,
                    image_path=image_path,
                    mode="update",
                )
                st.success("Student updated. Use the menu to refresh view.")
            except Exception as e:
                st.error(str(e))

    st.write("")
    danger1, danger2 = st.columns([1, 2])
    with danger1:
        delete = st.button("Delete Student", type="secondary")
    with danger2:
        st.caption("Delete is permanent (removes the record and the saved image file).")

    if delete:
        try:
            db_delete_student(student.student_id)
            st.success("Student deleted. Use the menu to refresh view.")
        except Exception as e:
            st.error(str(e))

    st.markdown("</div>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🎓",
        layout="wide",
    )

    _inject_css()
    _init_db()

    df = db_list_students()

    with st.sidebar:
        st.markdown(f"### {APP_TITLE}")
        st.caption("A clean dashboard for student records.")
        page = st.radio(
            "Navigation",
            options=["Dashboard", "Add Student", "Manage Students"],
            index=0,
        )
        st.divider()
        st.caption("Storage")
        st.code(str(DB_PATH), language="text")

    if page == "Dashboard":
        render_dashboard(df)
    elif page == "Add Student":
        render_add_student()
    else:
        render_manage_students(df)


if __name__ == "__main__":
    main()

