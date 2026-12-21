import os
import time
import psycopg2
from flask import Flask, request, jsonify, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "postgres-service")
DB_NAME = os.getenv("DB_NAME", "taskdb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "postgres")

REQUEST_COUNT = Counter("task_service_requests_total", "Total HTTP requests", ["method", "endpoint"])
REQUEST_LATENCY = Histogram("task_service_request_latency_seconds", "Request latency", ["endpoint"])

def get_conn():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASS)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            owner VARCHAR(100) NOT NULL
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route("/metrics", methods=["GET"])
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "task-service"}), 200

@app.route("/tasks", methods=["GET"])
def list_tasks():
    start = time.time()
    REQUEST_COUNT.labels("GET", "/tasks").inc()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, title, owner FROM tasks ORDER BY id DESC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    REQUEST_LATENCY.labels("/tasks").observe(time.time() - start)
    return jsonify([{"id": r[0], "title": r[1], "owner": r[2]} for r in rows]), 200

@app.route("/tasks", methods=["POST"])
def create_task():
    start = time.time()
    REQUEST_COUNT.labels("POST", "/tasks").inc()
    data = request.get_json() or {}
    title = data.get("title")
    owner = data.get("owner", "guest")
    if not title:
        return jsonify({"error": "title required"}), 400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO tasks (title, owner) VALUES (%s, %s) RETURNING id;", (title, owner))
    task_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    REQUEST_LATENCY.labels("/tasks").observe(time.time() - start)
    return jsonify({"id": task_id, "title": title, "owner": owner}), 201

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    REQUEST_COUNT.labels("DELETE", "/tasks").inc()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id=%s;", (task_id,))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"message": "deleted", "id": task_id}), 200

if __name__ == "__main__":
    try:
        init_db()
    except Exception as e:
        print(f"DB init skipped: {e}")
    app.run(host="0.0.0.0", port=5002)
