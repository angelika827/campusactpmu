"""Run once: python seed.py  -> creates demo users and one programme."""
import secrets
from werkzeug.security import generate_password_hash as h
from db import execute

PW = h("password123")
admin = execute("INSERT INTO users (login_id,full_name,password_hash,role) VALUES (%s,%s,%s,'admin')", ("ADMIN01", "Admin JTMK", PW))
adv = execute("INSERT INTO users (login_id,full_name,password_hash,role) VALUES (%s,%s,%s,'advisor')", ("PA001", "Ts. Fairose Mohtar", PW))
org = execute("INSERT INTO users (login_id,full_name,password_hash,role) VALUES (%s,%s,%s,'committee')", ("20DIT24F2015", "Alister Leo Malang", PW))
stu = execute("INSERT INTO users (login_id,full_name,password_hash,role) VALUES (%s,%s,%s,'student')", ("20DIT24F2011", "Angelika Anak Maran", PW))
execute("INSERT INTO students (user_id,programme_name,class_name,advisor_id) VALUES (%s,'DIT','DIT5A',%s)", (stu, adv))
execute("""INSERT INTO programmes (name,category,session_year,semester,event_date,venue,qr_token,created_by)
           VALUES ('JTMK Sports Day','Sports','2026/2027',1,'2027-01-15','Main Hall',%s,%s)""", (secrets.token_urlsafe(16), org))
print("Done. Demo password for all accounts: password123")
