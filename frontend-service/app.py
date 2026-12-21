import os
import requests
from flask import Flask, request, render_template_string, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "devops-lab-secret-key"

AUTH_URL = os.getenv("AUTH_URL", "http://auth-service:5001")
TASK_URL = os.getenv("TASK_URL", "http://task-service:5002")

HTML = """
<!DOCTYPE html>
<html>
<head>
  <title>TaskFlow Microservices</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 650px; margin: 40px auto; padding: 0 20px; background: #f8f9fa; }
    .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); margin-bottom: 20px; }
    input, button { padding: 8px 12px; margin: 4px 0; }
    button { background: #2563eb; color: white; border: none; border-radius: 4px; cursor: pointer; }
    .task-item { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #eee; }
    .msg { color: #b91c1c; font-weight: bold; }
  </style>
</head>
<body>
  <h1>TaskFlow (v1)</h1>
  {% if msg %}<p class="msg">{{ msg }}</p>{% endif %}

  {% if not user %}
  <div class="card">
    <h3>Register / Login</h3>
    <form method="POST" action="/register">
      <input name="username" placeholder="Username" required>
      <input name="password" type="password" placeholder="Password" required>
      <button type="submit">Register</button>
    </form>
    <form method="POST" action="/login">
      <input name="username" placeholder="Username" required>
      <input name="password" type="password" placeholder="Password" required>
      <button type="submit">Login</button>
    </form>
  </div>
  {% else %}
  <div class="card">
    <p>Logged in as <strong>{{ user }}</strong> | <a href="/logout">Logout</a></p>
    <form method="POST" action="/add-task">
      <input name="title" placeholder="New task title" required>
      <button type="submit">Add Task</button>
    </form>
  </div>
  <div class="card">
    <h3>Tasks</h3>
    {% for t in tasks %}
      <div class="task-item">
        <span>{{ t.title }} <small>(by {{ t.owner }})</small></span>
        <a href="/delete-task/{{ t.id }}">Delete</a>
      </div>
    {% else %}
      <p>No tasks yet.</p>
    {% endfor %}
  </div>
  {% endif %}
</body>
</html>
"""

@app.route("/health")
def health():
    return {"status": "ok", "service": "frontend-service"}, 200

@app.route("/")
def index():
    user = session.get("user")
    tasks = []
    if user:
        try:
            tasks = requests.get(f"{TASK_URL}/tasks", timeout=5).json()
        except Exception:
            tasks = []
    return render_template_string(HTML, user=user, tasks=tasks, msg=request.args.get("msg"))

@app.route("/register", methods=["POST"])
def register():
    r = requests.post(f"{AUTH_URL}/register", json={
        "username": request.form["username"],
        "password": request.form["password"]
    }, timeout=5)
    msg = "Registered! You can now log in." if r.status_code == 201 else r.json().get("error", "Error")
    return redirect(url_for("index", msg=msg))

@app.route("/login", methods=["POST"])
def login():
    r = requests.post(f"{AUTH_URL}/login", json={
        "username": request.form["username"],
        "password": request.form["password"]
    }, timeout=5)
    if r.status_code == 200:
        session["user"] = request.form["username"]
        return redirect(url_for("index"))
    return redirect(url_for("index", msg="Invalid login"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/add-task", methods=["POST"])
def add_task():
    if "user" in session:
        requests.post(f"{TASK_URL}/tasks", json={
            "title": request.form["title"],
            "owner": session["user"]
        }, timeout=5)
    return redirect(url_for("index"))

@app.route("/delete-task/<int:task_id>")
def delete_task(task_id):
    if "user" in session:
        requests.delete(f"{TASK_URL}/tasks/{task_id}", timeout=5)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
