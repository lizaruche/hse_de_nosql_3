#!/usr/bin/env python3

import sys
from datetime import datetime
from pymongo import MongoClient
from bson import ObjectId

client = MongoClient("mongodb://127.0.0.1:27017")
db = client["university_db"]


def cmd_grades(student_id):
    student = db.students.find_one({"student_id": student_id})
    if not student:
        print(f"Студент {student_id} не найден")
        return

    print(f"\nОценки студента: {student['name']} ({student_id})")
    print("-" * 60)

    grades = list(db.grades.find({"student_id": student["_id"]}))
    if not grades:
        print("Оценок нет")
        return

    for g in grades:
        course = db.courses.find_one({"_id": g["course_id"]})
        course_name = course["name"] if course else "—"
        print(f"  {g['semester']:15} {course_name[:30]:30} {g['work_type']:12} {g['score']}")

    avg = sum(g["score"] for g in grades) / len(grades)
    print(f"\nСредний балл: {avg:.2f}  (всего оценок: {len(grades)})")


def cmd_gpa(student_id):
    student = db.students.find_one({"student_id": student_id})
    if not student:
        print(f"Студент {student_id} не найден")
        return

    pipeline = [
        {"$match":  {"student_id": student["_id"]}},
        {"$group":  {"_id": "$semester", "avg": {"$avg": "$score"}, "cnt": {"$sum": 1}}},
        {"$sort":   {"_id": 1}},
    ]
    rows = list(db.grades.aggregate(pipeline))
    if not rows:
        print("Оценок нет")
        return

    print(f"\nGPA студента: {student['name']}")
    print("-" * 40)
    for r in rows:
        print(f"  {r['_id']:15}  avg={r['avg']:.2f}  оценок={r['cnt']}")

    total = sum(r["avg"] for r in rows) / len(rows)
    print(f"\nИтоговый GPA: {total:.2f}")


def cmd_add(student_id, course_id, score):
    student = db.students.find_one({"student_id": student_id})
    if not student:
        print(f"Студент {student_id} не найден")
        return

    course = db.courses.find_one({"name": {"$regex": course_id, "$options": "i"}})
    if not course:
        print(f"Курс '{course_id}' не найден")
        return

    score = float(score)
    if not (2.0 <= score <= 5.0):
        print("Оценка должна быть от 2.0 до 5.0")
        return

    db.grades.insert_one({
        "_id":        ObjectId(),
        "student_id": student["_id"],
        "course_id":  course["_id"],
        "semester":   "2024-fall",
        "work_type":  "exam",
        "score":      score,
        "max_score":  5.0,
        "graded_at":  datetime.utcnow(),
    })
    print(f"Добавлена оценка {score} | {student['name']} | {course['name']}")


def cmd_debtors():
    pipeline = [
        {"$match":  {"score": {"$lt": 3.0}}},
        {"$group":  {"_id": "$student_id", "cnt": {"$sum": 1}, "avg": {"$avg": "$score"}}},
        {"$sort":   {"cnt": -1}},
        {"$limit":  20},
        {"$lookup": {"from": "students", "localField": "_id", "foreignField": "_id", "as": "s"}},
        {"$unwind": "$s"},
    ]
    rows = list(db.grades.aggregate(pipeline))
    if not rows:
        print("Должников нет")
        return

    print(f"\nАкадемические должники (оценка < 3.0), топ-20:")
    print("-" * 60)
    for r in rows:
        print(f"  {r['s']['student_id']:12} {r['s']['name']:30} задолженностей={r['cnt']}  avg={r['avg']:.2f}")


def cmd_stats(course_query):
    course = db.courses.find_one({"name": {"$regex": course_query, "$options": "i"}})
    if not course:
        print(f"Курс '{course_query}' не найден")
        return

    pipeline = [
        {"$match":  {"course_id": course["_id"]}},
        {"$group":  {
            "_id":  "$semester",
            "avg":  {"$avg": "$score"},
            "min":  {"$min": "$score"},
            "max":  {"$max": "$score"},
            "cnt":  {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ]
    rows = list(db.grades.aggregate(pipeline))
    if not rows:
        print("Данных нет")
        return

    print(f"\nСтатистика по курсу: {course['name']}")
    print("-" * 55)
    for r in rows:
        print(f"  {r['_id']:15} avg={r['avg']:.2f}  min={r['min']}  max={r['max']}  всего={r['cnt']}")


def cmd_shards():
    try:
        shards = client.admin.command("listShards")["shards"]
        print(f"\nШардов в кластере: {len(shards)}")
        for s in shards:
            print(f"  {s['_id']:15} {s['host']}")
    except Exception as e:
        print(f"Ошибка: {e}")

    print("\nДокументов в коллекциях:")
    for col in ["students", "teachers", "courses", "groups", "grades"]:
        print(f"  {col:12} {db[col].count_documents({}):>8,}")


# ─── ТОЧКА ВХОДА ──────────────────────────────────────────────────────────────
COMMANDS = {
    "grades":  (cmd_grades,  1, "grades <student_id>"),
    "gpa":     (cmd_gpa,     1, "gpa <student_id>"),
    "add":     (cmd_add,     3, "add <student_id> <course_id> <score>"),
    "debtors": (cmd_debtors, 0, "debtors"),
    "stats":   (cmd_stats,   1, "stats <course_name>"),
    "shards":  (cmd_shards,  0, "shards"),
}

if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
    print(__doc__)
    sys.exit(0)

cmd = sys.argv[1]
fn, nargs, usage = COMMANDS[cmd]
args = sys.argv[2:]

if len(args) < nargs:
    print(f"Использование: python3 interface.py {usage}")
    sys.exit(1)

fn(*args[:nargs])
client.close()