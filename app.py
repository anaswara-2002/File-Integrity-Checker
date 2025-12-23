from flask import Flask, render_template_string, request
import os
import hashlib
import json
import datetime
import shutil
app = Flask(__name__)
CHUNK_SIZE = 8192  
def get_file_hash(path):
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
            sha256.update(chunk)
    return sha256.hexdigest()
def scan_folder(folder, baseline_path=None):
    folder = os.path.abspath(folder)
    result = {}
    abs_baseline_path = os.path.abspath(baseline_path) if baseline_path else None

    for root, _, files in os.walk(folder):
        for fname in files:
            path = os.path.join(root, fname)
            if abs_baseline_path and os.path.abspath(path) == abs_baseline_path:
                continue
            rel = os.path.relpath(path, folder)
            try:
                h = get_file_hash(path)
                result[rel] = h
            except:
                result[rel] = "ERROR"
    return result
def compare_hashes(current, baseline):
    modified, missing, new_files = [], [], []

    for f, h in baseline.items():
        if f not in current:
            missing.append(f)
        elif current[f] != h:
            modified.append(f)
    for f in current:
        if f not in baseline:
            new_files.append(f)
    return modified, missing, new_files
def save_baseline_with_history(folder, baseline_file):
    data = scan_folder(folder, baseline_file)
    baseline_data = {
        "meta": {"folder": os.path.abspath(folder)},
        "files": data
    }
    os.makedirs(os.path.dirname(baseline_file), exist_ok=True)
    with open(baseline_file, "w") as f:
        json.dump(baseline_data, f, indent=2)
    os.makedirs("history", exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    history_file = f"history/baseline_{timestamp}.json"
    shutil.copyfile(baseline_file, history_file)
    return len(data), history_file
def build_table(modified, missing, new_files):
    table_html = "<table><tr><th>Status</th><th>Files</th></tr>"
    def row(status, files, color):
        if files:
            badges = " ".join([f"<span class='badge {color}'>{f}</span>" for f in files])
            return f"<tr><td>{status}</td><td>{badges}</td></tr>"
        return ""
    table_html += row("Modified", modified, "badge-orange")
    table_html += row("Missing", missing, "badge-red")
    table_html += row("New", new_files, "badge-green")
    table_html += "</table>"
    return table_html
def get_history_files():
    os.makedirs("history", exist_ok=True)
    files = sorted(os.listdir("history"), reverse=True)
    return files
@app.route("/", methods=["GET", "POST"])
def index():
    report = ""
    if request.method == "POST":
        folder = request.form.get("folder")
        baseline_file = request.form.get("baseline")

        if request.form.get("action") == "create":
            count, history_file = save_baseline_with_history(folder, baseline_file)
            report = f"<b>Baseline created with {count} files.</b><br>Snapshot saved: {history_file}"
        else:
            if not os.path.exists(baseline_file):
                report = "<b style='color:red'>Baseline file not found!</b>"
            else:
                with open(baseline_file, "r") as f:
                    data = json.load(f)
                baseline = data.get("files", {})
                current = scan_folder(folder, baseline_file)
                modified, missing, new_files = compare_hashes(current, baseline)
                report = build_table(modified, missing, new_files)

    history_files = get_history_files()

    html = """
    <html>
    <head>
    <title>File Integrity Checker</title>
    <style>
    body {font-family: Arial, sans-serif; background:#f0f2f5; margin:0; padding:0;}
    .container {max-width:900px; margin:auto; padding:30px;}
    .card {background:white; padding:30px; border-radius:10px; box-shadow:0 4px 15px rgba(0,0,0,0.1);}
    h1 {text-align:center; color:#007BFF;}
    form {margin-bottom:20px; text-align:center;}
    input {width:60%; padding:10px; margin:5px 0; border-radius:5px; border:1px solid #ccc;}
    button {padding:10px 20px; margin:5px; border:none; border-radius:5px; background:#007BFF; color:white; cursor:pointer;}
    button:hover {background:#0056b3;}
    table {width:100%; border-collapse: collapse; margin-top:20px;}
    th, td {border:1px solid #ddd; padding:12px; text-align:left;}
    th {background:#007BFF; color:white;}
    tr:hover {background:#f1f1f1;}
    .badge {padding:5px 8px; border-radius:5px; color:white; display:inline-block; margin:2px;}
    .badge-red {background:#dc3545;}
    .badge-green {background:#28a745;}
    .badge-orange {background:#fd7e14;}
    .history {background:#f8f9fa; padding:15px; margin-top:20px; border-radius:8px;}
    .history h3 {margin-top:0;}
    .history ul {list-style:none; padding-left:0;}
    .history li {padding:5px 0; border-bottom:1px solid #ddd;}
    </style>
    </head>
    <body>
    <div class="container">
        <div class="card">
            <h1>Local File Integrity Checker</h1>
            <form method="post">
                <input type="text" name="folder" placeholder="Folder to scan" value="test_folder"><br>
                <input type="text" name="baseline" placeholder="Baseline file" value="test_folder/baseline.json"><br>
                <button name="action" value="create">Create Baseline</button>
                <button name="action" value="verify">Verify Integrity</button>
            </form>
            <div class="report">{{ report|safe }}</div>
            <div class="history">
                <h3>History Log</h3>
                <ul>
                {% for file in history_files %}
                    <li>{{ file }}</li>
                {% endfor %}
                </ul>
            </div>
        </div>
    </div>
    </body>
    </html>
    """
    return render_template_string(html, report=report, history_files=history_files)

if __name__ == "__main__":
    app.run(debug=True)
