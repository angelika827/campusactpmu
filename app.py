import io, secrets
from functools import wraps
import pymysql, qrcode
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, send_file, abort)
from werkzeug.security import check_password_hash
from config import SECRET_KEY
from db import query, execute

app = Flask(__name__)
app.secret_key = SECRET_KEY

HOME = {"student": "student_home", "committee": "organizer",
        "advisor": "admin", "admin": "admin"}

def login_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **k):
            if "uid" not in session:
                return redirect(url_for("login", next=request.path))
            if roles and session["role"] not in roles:
                abort(403)
            return f(*a, **k)
        return wrapper
    return deco

# ---------- 1. LOGIN (FDD 1.1 Auth & RBAC) ----------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = query("SELECT * FROM users WHERE login_id=%s AND is_active=1",
                  (request.form["login_id"].strip(),), one=True)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.update(uid=u["id"], role=u["role"], name=u["full_name"])
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for(HOME[u["role"]]))
        flash("Invalid ID or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------- 2. STUDENT (FDD 1.3, 3.1) ----------
@app.route("/student")
@login_required("student")
def student_home():
    rows = query("""SELECT p.name, p.category, p.event_date, a.status
                    FROM attendance a JOIN programmes p ON p.id=a.programme_id
                    WHERE a.student_id=%s ORDER BY p.event_date DESC""", (session["uid"],))
    roles = query("SELECT COUNT(*) n FROM committee_members WHERE student_id=%s",
                  (session["uid"],), one=True)["n"]
    me = query("""SELECT u.full_name, u.login_id, s.class_name, s.programme_name
                  FROM users u JOIN students s ON s.user_id=u.id WHERE u.id=%s""",
               (session["uid"],), one=True)
    return render_template("student.html", rows=rows, roles=roles, me=me)

@app.route("/attend/<token>")          # the QR code opens this link
@login_required("student")
def attend(token):
    p = query("SELECT * FROM programmes WHERE qr_token=%s", (token,), one=True)
    if not p:
        abort(404)
    if p["status"] != "draft":
        flash("Attendance is closed for this programme.")
    else:
        try:
            execute("INSERT INTO attendance (programme_id,student_id) VALUES (%s,%s)",
                    (p["id"], session["uid"]))
            flash(f"Attendance logged for {p['name']} (Draft).")
        except pymysql.err.IntegrityError:
            flash("You have already logged attendance.")
    return redirect(url_for("student_home"))

# ---------- 3. ORGANISER / COMMITTEE (FDD 2.x, 3.2) ----------
@app.route("/organizer")
@login_required("committee", "admin")
def organizer():
    progs = query("""SELECT p.*, (SELECT COUNT(*) FROM attendance a WHERE a.programme_id=p.id) total
                     FROM programmes p ORDER BY event_date DESC""")
    return render_template("organizer.html", progs=progs)

@app.route("/organizer/new", methods=["GET", "POST"])
@login_required("committee", "admin")
def new_programme():
    if request.method == "POST":
        f = request.form
        pid = execute("""INSERT INTO programmes
            (name,category,session_year,semester,event_date,venue,qr_token,created_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (f["name"], f["category"], f["session_year"], f["semester"],
             f["event_date"], f["venue"], secrets.token_urlsafe(16), session["uid"]))
        return redirect(url_for("programme", pid=pid))
    return render_template("new_programme.html")

@app.route("/organizer/programme/<int:pid>")
@login_required("committee", "admin")
def programme(pid):
    p = query("SELECT * FROM programmes WHERE id=%s", (pid,), one=True) or abort(404)
    att = query("""SELECT a.id, u.login_id, u.full_name, a.scanned_at, a.status
                   FROM attendance a JOIN users u ON u.id=a.student_id
                   WHERE a.programme_id=%s ORDER BY a.scanned_at""", (pid,))
    team = query("""SELECT c.role_name, c.unit, u.full_name FROM committee_members c
                    JOIN users u ON u.id=c.student_id WHERE c.programme_id=%s""", (pid,))
    return render_template("programme.html", p=p, att=att, team=team)

@app.route("/organizer/programme/<int:pid>/committee", methods=["POST"])
@login_required("committee", "admin")
def add_committee(pid):
    s = query("SELECT id FROM users WHERE login_id=%s AND role='student' AND is_active=1",
              (request.form["login_id"].strip(),), one=True)
    if not s:
        flash("Student not found.")
    else:
        execute("INSERT INTO committee_members (programme_id,student_id,role_name,unit) VALUES (%s,%s,%s,%s)",
                (pid, s["id"], request.form["role_name"], request.form["unit"]))
    return redirect(url_for("programme", pid=pid))

@app.route("/organizer/programme/<int:pid>/qr.png")
@login_required("committee", "admin")
def qr_image(pid):
    p = query("SELECT qr_token FROM programmes WHERE id=%s", (pid,), one=True) or abort(404)
    img = qrcode.make(request.host_url + "attend/" + p["qr_token"])
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    return send_file(buf, mimetype="image/png")

@app.route("/organizer/attendance/<int:aid>/remove", methods=["POST"])
@login_required("committee", "admin")
def remove_attendance(aid):
    a = query("""SELECT a.programme_id FROM attendance a JOIN programmes p ON p.id=a.programme_id
                 WHERE a.id=%s AND p.status='draft'""", (aid,), one=True)
    if a:                               # only editable while Draft
        execute("DELETE FROM attendance WHERE id=%s", (aid,))
        return redirect(url_for("programme", pid=a["programme_id"]))
    abort(403)

@app.route("/organizer/programme/<int:pid>/lock", methods=["POST"])
@login_required("committee", "admin")
def lock(pid):                          # Draft -> Verified
    execute("UPDATE programmes SET status='verified' WHERE id=%s", (pid,))
    execute("UPDATE attendance SET status='verified' WHERE programme_id=%s", (pid,))
    flash("Record confirmed and locked.")
    return redirect(url_for("programme", pid=pid))

# ---------- 4. ADMIN / ADVISOR DASHBOARD (FDD 3.3, 4.1, 4.2) ----------
@app.route("/admin")
@login_required("admin", "advisor")
def admin():
    year = request.args.get("year", ""); sem = request.args.get("semester", "")
    cat = request.args.get("category", "")
    cond, args = ["1=1"], []
    if year: cond.append("p.session_year=%s"); args.append(year)
    if sem:  cond.append("p.semester=%s"); args.append(sem)
    if cat:  cond.append("p.category=%s"); args.append(cat)
    where = " AND ".join(cond)
    adv_sql, adv_args = "", []
    if session["role"] == "advisor":
        adv_sql, adv_args = " AND s.advisor_id=%s", [session["uid"]]
    prog = request.args.get("prog", "")
    if prog:
        adv_sql += " AND s.programme_name=%s"; adv_args.append(prog)
    rows = query(f"""
        SELECT u.id, u.full_name, s.programme_name,
               COUNT(v.programme_id) AS joined,
               (SELECT COUNT(*) FROM committee_members c WHERE c.student_id=u.id) AS roles,
               EXISTS(SELECT 1 FROM award_nominations n WHERE n.student_id=u.id) AS nominated
        FROM users u JOIN students s ON s.user_id=u.id
        LEFT JOIN (SELECT a.student_id, a.programme_id FROM attendance a
                   JOIN programmes p ON p.id=a.programme_id
                   WHERE a.status='verified' AND {where}) v ON v.student_id=u.id
        WHERE u.is_active=1 {adv_sql}
        GROUP BY u.id, u.full_name, s.programme_name
        ORDER BY joined DESC, roles DESC""", args + adv_args)
    stats = dict(
        students=len(rows),
        programmes=query(f"SELECT COUNT(*) n FROM programmes p WHERE p.status='verified' AND {where}", args, one=True)["n"],
        attendance=query(f"""SELECT COUNT(*) n FROM attendance a JOIN programmes p ON p.id=a.programme_id
                             WHERE a.status='verified' AND {where}""", args, one=True)["n"],
        nominees=query("SELECT COUNT(*) n FROM award_nominations", one=True)["n"])
    only = request.args.get("cand", "")
    if only:
        rows = [r for r in rows if r["nominated"]]
    progs = [x["programme_name"] for x in query("SELECT DISTINCT programme_name FROM students ORDER BY 1")]
    verified = query("SELECT id,name,session_year FROM programmes WHERE status='verified' ORDER BY event_date DESC")
    return render_template("admin.html", rows=rows, stats=stats, verified=verified,
                           year=year, sem=sem, cat=cat, prog=prog, progs=progs, only=only)

@app.route("/admin/reopen/<int:pid>", methods=["POST"])
@login_required("admin")
def reopen(pid):                        # Admin correction: Verified -> Draft
    execute("UPDATE programmes SET status='draft' WHERE id=%s", (pid,))
    execute("UPDATE attendance SET status='draft' WHERE programme_id=%s", (pid,))
    flash("Record reopened to Draft. Re-lock after correction.")
    return redirect(url_for("admin"))

@app.route("/admin/nominate/<int:sid>", methods=["POST"])
@login_required("admin")
def nominate(sid):
    execute("INSERT IGNORE INTO award_nominations (student_id,nominated_by) VALUES (%s,%s)",
            (sid, session["uid"]))
    return redirect(url_for("admin"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
