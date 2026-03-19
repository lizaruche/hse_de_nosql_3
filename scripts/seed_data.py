"""
seed_data.py — генерация и вставка тестовых данных в MongoDB Sharded Cluster
Запуск: python seed_data.py
"""

import random
from datetime import datetime, timedelta
from pymongo import MongoClient, ASCENDING
from bson import ObjectId

client = MongoClient("mongodb://127.0.0.1:27017")
db = client["university_db"]

NUM_FACULTIES   = 5
NUM_DEPARTMENTS = 15
NUM_TEACHERS    = 80
NUM_COURSES     = 60
NUM_GROUPS      = 40
NUM_STUDENTS    = 1000
NUM_GRADES      = 15000 

SEMESTERS = ["2023-spring", "2023-fall", "2024-spring", "2024-fall"]
WORK_TYPES = ["exam", "test", "coursework", "lab", "homework"]
FIRST_NAMES = [
    "Иван", "Мария", "Алексей", "Анна", "Дмитрий", "Елена", "Сергей",
    "Ольга", "Андрей", "Татьяна", "Михаил", "Наталья", "Павел", "Юлия",
    "Артём", "Светлана", "Никита", "Ирина", "Роман", "Екатерина"
]
LAST_NAMES = [
    "Иванов", "Петров", "Сидоров", "Козлов", "Новиков", "Морозов",
    "Волков", "Алексеев", "Лебедев", "Семёнов", "Попов", "Фёдоров",
    "Соколов", "Михайлов", "Яковлев", "Захаров", "Зайцев", "Соловьёв",
    "Павлов", "Тихонов"
]
SUBJECTS = [
    "Математический анализ", "Линейная алгебра", "Физика", "Информатика",
    "Базы данных", "Алгоритмы и структуры данных", "Операционные системы",
    "Сети и телекоммуникации", "Машинное обучение", "Веб-разработка",
    "Программирование на Python", "Дискретная математика", "Статистика",
    "Экономика", "Иностранный язык", "История", "Философия", "Химия",
    "Биология", "Механика"
]


def random_name():
    return f"{random.choice(LAST_NAMES)} {random.choice(FIRST_NAMES)}"


def random_date(start_year=2020, end_year=2025):
    start = datetime(start_year, 1, 1)
    end   = datetime(end_year, 12, 31)
    return start + timedelta(days=random.randint(0, (end - start).days))


print(f"Вставка {NUM_GROUPS} групп...")
faculties  = [f"Факультет-{i}" for i in range(1, NUM_FACULTIES + 1)]
group_docs = []
for i in range(NUM_GROUPS):
    group_docs.append({
        "_id":          ObjectId(),
        "name":         f"ГР-{i+1:03d}",
        "faculty":      random.choice(faculties),
        "year":         random.randint(1, 5),
        "capacity":     random.randint(20, 30),
        "created_at":   random_date(2018, 2023),
    })
db["groups"].insert_many(group_docs)
group_ids = [g["_id"] for g in group_docs]
print(f"groups: {db['groups'].count_documents({})}")

print(f"Вставка {NUM_TEACHERS} преподавателей...")
departments  = [f"Кафедра-{i}" for i in range(1, NUM_DEPARTMENTS + 1)]
teacher_docs = []
for i in range(NUM_TEACHERS):
    teacher_docs.append({
        "_id":        ObjectId(),
        "name":       random_name(),
        "email":      f"teacher{i+1}@university.edu",
        "department": random.choice(departments),
        "rank":       random.choice(["ассистент", "доцент", "профессор"]),
        "hired_at":   random_date(2000, 2022),
    })
db["teachers"].insert_many(teacher_docs)
teacher_ids = [t["_id"] for t in teacher_docs]
print(f"teachers: {db['teachers'].count_documents({})}")

print(f"Вставка {NUM_COURSES} курсов...")
course_docs = []
for i in range(NUM_COURSES):
    course_docs.append({
        "_id":        ObjectId(),
        "name":       random.choice(SUBJECTS) + f" {i+1}",
        "teacher_id": random.choice(teacher_ids),
        "department": random.choice(departments),
        "credits":    random.randint(2, 6),
        "semester":   random.choice(SEMESTERS),
    })
db["courses"].insert_many(course_docs)
course_ids = [c["_id"] for c in course_docs]
print(f"courses: {db['courses'].count_documents({})}")

print(f"Вставка {NUM_STUDENTS} студентов...")
student_docs = []
for i in range(NUM_STUDENTS):
    student_docs.append({
        "_id":          ObjectId(),
        "name":         random_name(),
        "email":        f"student{i+1}@university.edu",
        "student_id":   f"STU-{i+1:05d}",
        "group_id":     random.choice(group_ids),
        "faculty":      random.choice(faculties),
        "year":         random.randint(1, 5),
        "enrolled_at":  random_date(2018, 2024),
        "gpa":          None,   # будет обновляться
    })
db["students"].insert_many(student_docs)
student_ids = [s["_id"] for s in student_docs]
print(f"students: {db['students'].count_documents({})}")

print(f"Вставка {NUM_GRADES} оценок (шардируемая коллекция)...")
grade_docs = []
for i in range(NUM_GRADES):
    student_id = random.choice(student_ids)
    grade_docs.append({
        "_id":        ObjectId(),
        "student_id": student_id,          # shard key!
        "course_id":  random.choice(course_ids),
        "semester":   random.choice(SEMESTERS),
        "work_type":  random.choice(WORK_TYPES),
        "score":      round(random.uniform(2.0, 5.0), 1),
        "max_score":  5.0,
        "graded_at":  random_date(2020, 2025),
        "comment":    random.choice([None, "Хорошая работа", "Требует доработки", "Отлично"]),
    })

batch_size = 1000
for i in range(0, len(grade_docs), batch_size):
    db["grades"].insert_many(grade_docs[i:i+batch_size])
    print(f"  ... вставлено {min(i+batch_size, NUM_GRADES)}/{NUM_GRADES}")

print(f"grades: {db['grades'].count_documents({})}")

print("\n=== Итог ===")
for col in ["students", "teachers", "courses", "groups", "grades"]:
    print(f"  {col:12s}: {db[col].count_documents({}):>6,} документов")

client.close()
print("\nГотово! Данные загружены.")
