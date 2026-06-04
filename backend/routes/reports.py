"""YGB 3.1.3.4 — Analitik raporların CSV/JSON formatında dışa aktarımı."""
import csv
import io
import psycopg2.extras
from flask import Blueprint, jsonify, Response
from database import get_connection
from auth import role_required, manager_scope

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


def _csv_response(filename, headers, rows):
    buf = io.StringIO()
    buf.write("﻿")  # Excel için BOM (Türkçe karakter)
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(headers)
    for r in rows:
        writer.writerow(r)
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _fetch(sql, params=None):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows


def _scoped_sql(base_sql, where_user_alias, order_clause):
    """Manager için departman filtresini ekleyip SQL+params döner."""
    dept = manager_scope()
    if dept is not None:
        # WHERE clause varsa AND ekle, yoksa WHERE
        joiner = " AND " if " WHERE " in base_sql.upper() else " WHERE "
        return base_sql + joiner + f"{where_user_alias}.department_id = %s " + order_clause, (dept,)
    return base_sql + " " + order_clause, ()


# ---------- Özet (JSON) ----------

@reports_bp.route("/summary", methods=["GET"])
@role_required("admin", "manager")
def summary():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    dept = manager_scope()

    if dept is not None:
        cur.execute("SELECT COUNT(*) AS c FROM users WHERE status=TRUE AND department_id=%s", (dept,))
        user_count = cur.fetchone()["c"]
        cur.execute("SELECT 1 AS c")
        dept_count = 1
        cur.execute("SELECT COUNT(*) AS c FROM question_sets WHERE is_active=TRUE")
        set_count = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM user_assessments ua JOIN users u ON ua.user_id=u.user_id WHERE ua.status='Completed' AND u.department_id=%s", (dept,))
        completed = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM user_assessments ua JOIN users u ON ua.user_id=u.user_id WHERE ua.status='InProgress' AND u.department_id=%s", (dept,))
        in_progress = cur.fetchone()["c"]
        cur.execute("SELECT COALESCE(AVG(s.total_score),0)::numeric(6,2) AS avg FROM individual_scores s JOIN user_assessments ua ON ua.assessment_id=s.assessment_id JOIN users u ON ua.user_id=u.user_id WHERE u.department_id=%s", (dept,))
        avg_score = cur.fetchone()["avg"]
        cur.execute("SELECT COUNT(*) AS c FROM risk_indicators r JOIN users u ON r.user_id=u.user_id WHERE r.occurence_date >= NOW() - INTERVAL '90 days' AND u.department_id=%s", (dept,))
        recent_risk = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM assignments a JOIN users u ON a.user_id=u.user_id WHERE u.department_id=%s", (dept,))
        train_total = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM assignments a JOIN users u ON a.user_id=u.user_id WHERE a.completion_status=TRUE AND u.department_id=%s", (dept,))
        train_done = cur.fetchone()["c"]
    else:
        cur.execute("SELECT COUNT(*) AS c FROM users WHERE status=TRUE")
        user_count = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM departments")
        dept_count = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM question_sets WHERE is_active=TRUE")
        set_count = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM user_assessments WHERE status='Completed'")
        completed = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM user_assessments WHERE status='InProgress'")
        in_progress = cur.fetchone()["c"]
        cur.execute("SELECT COALESCE(AVG(total_score),0)::numeric(6,2) AS avg FROM individual_scores")
        avg_score = cur.fetchone()["avg"]
        cur.execute("SELECT COUNT(*) AS c FROM risk_indicators WHERE occurence_date >= NOW() - INTERVAL '90 days'")
        recent_risk = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM assignments")
        train_total = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM assignments WHERE completion_status=TRUE")
        train_done = cur.fetchone()["c"]
    cur.close(); conn.close()
    return jsonify({
        "users": user_count,
        "departments": dept_count,
        "active_question_sets": set_count,
        "assessments_completed": completed,
        "assessments_in_progress": in_progress,
        "avg_total_score": float(avg_score),
        "risk_events_90d": recent_risk,
        "trainings_total": train_total,
        "trainings_completed": train_done,
        "training_completion_rate": round(train_done / train_total * 100, 2) if train_total else 0,
    })


# ---------- Anket Sonuçları ----------

ASSESSMENT_BASE = """
SELECT ua.assessment_id, u.username, u.email, d.department_name,
       qs.set_name, ua.status, ua.start_time, ua.end_time,
       s.knowledge_score, s.behavior_score, s.total_score
FROM user_assessments ua
JOIN users u ON ua.user_id = u.user_id
LEFT JOIN departments d ON u.department_id = d.department_id
JOIN question_sets qs ON ua.set_id = qs.set_id
LEFT JOIN individual_scores s ON s.assessment_id = ua.assessment_id
"""


def _assessment_rows():
    sql, params = _scoped_sql(ASSESSMENT_BASE, "u", "ORDER BY ua.assessment_id DESC")
    return _fetch(sql, params)


@reports_bp.route("/assessments.json", methods=["GET"])
@role_required("admin", "manager")
def assessments_json():
    return jsonify(_assessment_rows())


@reports_bp.route("/assessments.csv", methods=["GET"])
@role_required("admin", "manager")
def assessments_csv():
    rows = _assessment_rows()
    headers = ["AssessmentID", "Kullanici", "Email", "Departman", "Soru Seti", "Durum",
               "Baslangic", "Bitis", "Bilgi", "Davranis", "Toplam"]
    data = [[
        r["assessment_id"], r["username"], r["email"], r["department_name"] or "",
        r["set_name"], r["status"],
        r["start_time"].isoformat() if r["start_time"] else "",
        r["end_time"].isoformat() if r["end_time"] else "",
        r["knowledge_score"] if r["knowledge_score"] is not None else "",
        r["behavior_score"] if r["behavior_score"] is not None else "",
        r["total_score"] if r["total_score"] is not None else "",
    ] for r in rows]
    return _csv_response("anket_sonuclari.csv", headers, data)


# ---------- Olgunluk Skorları ----------

MATURITY_BASE = """
SELECT u.username, d.department_name, ms.integrated_score,
       ms.calculation_method, ms.updated_at
FROM maturity_scores ms
JOIN users u ON ms.user_id = u.user_id
LEFT JOIN departments d ON ms.department_id = d.department_id
"""


def _maturity_rows():
    sql, params = _scoped_sql(MATURITY_BASE, "u", "ORDER BY ms.integrated_score ASC")
    return _fetch(sql, params)


@reports_bp.route("/maturity.json", methods=["GET"])
@role_required("admin", "manager")
def maturity_json():
    return jsonify(_maturity_rows())


@reports_bp.route("/maturity.csv", methods=["GET"])
@role_required("admin", "manager")
def maturity_csv():
    rows = _maturity_rows()
    headers = ["Kullanici", "Departman", "Olgunluk Skoru", "Yontem", "Hesaplama Tarihi"]
    data = [[
        r["username"], r["department_name"] or "",
        r["integrated_score"], r["calculation_method"] or "",
        r["updated_at"].isoformat() if r["updated_at"] else "",
    ] for r in rows]
    return _csv_response("kurumsal_olgunluk.csv", headers, data)


# ---------- Risk Olayları ----------

RISK_BASE = """
SELECT r.indicator_id, u.username, d.department_name, r.source_system,
       r.event_category, r.severity, r.occurence_date
FROM risk_indicators r
JOIN users u ON r.user_id = u.user_id
LEFT JOIN departments d ON u.department_id = d.department_id
"""


def _risk_rows():
    sql, params = _scoped_sql(RISK_BASE, "u", "ORDER BY r.occurence_date DESC NULLS LAST")
    return _fetch(sql, params)


@reports_bp.route("/risk.json", methods=["GET"])
@role_required("admin", "manager")
def risk_json():
    return jsonify(_risk_rows())


@reports_bp.route("/risk.csv", methods=["GET"])
@role_required("admin", "manager")
def risk_csv():
    rows = _risk_rows()
    headers = ["ID", "Kullanici", "Departman", "Kaynak", "Kategori", "Siddet", "Olay Tarihi"]
    data = [[
        r["indicator_id"], r["username"], r["department_name"] or "",
        r["source_system"], r["event_category"], r["severity"],
        r["occurence_date"].isoformat() if r["occurence_date"] else "",
    ] for r in rows]
    return _csv_response("risk_olaylari.csv", headers, data)


# ---------- Eğitim Atamaları ----------

TRAINING_BASE = """
SELECT a.assignment_id, u.username, d.department_name, tc.title, tc.content_type,
       a.progress, a.completion_status, a.assigned_reason, a.due_date
FROM assignments a
JOIN users u ON a.user_id = u.user_id
LEFT JOIN departments d ON u.department_id = d.department_id
JOIN training_content tc ON a.content_id = tc.content_id
"""


def _training_rows():
    sql, params = _scoped_sql(TRAINING_BASE, "u", "ORDER BY a.assignment_id DESC")
    return _fetch(sql, params)


@reports_bp.route("/trainings.json", methods=["GET"])
@role_required("admin", "manager")
def trainings_json():
    return jsonify(_training_rows())


@reports_bp.route("/trainings.csv", methods=["GET"])
@role_required("admin", "manager")
def trainings_csv():
    rows = _training_rows()
    headers = ["ID", "Kullanici", "Departman", "Egitim", "Tip", "Ilerleme",
               "Tamamlandi", "Sebep", "Termin"]
    data = [[
        r["assignment_id"], r["username"], r["department_name"] or "",
        r["title"], r["content_type"], r["progress"],
        "Evet" if r["completion_status"] else "Hayir",
        r["assigned_reason"] or "",
        r["due_date"].isoformat() if r["due_date"] else "",
    ] for r in rows]
    return _csv_response("egitim_atamalari.csv", headers, data)
