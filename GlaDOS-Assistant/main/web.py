# -*- coding: utf-8 -*-
"""
Flask control panel. Runs in a thread inside main.py (imported there,
not run standalone) so it can push commands into display.input_queue,
which keyboard_input_loop already consumes and matches against `nouns`.
"""

from flask import Flask, render_template_string, request
from display import input_queue

app = Flask(__name__)

PAGE = """
<!DOCTYPE html>
<html>
<head>
  <title>GLaDOS Control Panel</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body { background:#0d0f14; color:#4AF262; font-family: monospace;
           text-align:center; padding-top:20px; margin:0; }
    h1 { color:#e0a33d; font-size:18px; }
    button { background:#111318; color:#4AF262; border:1px solid #e0a33d;
             font-family: monospace; font-size:20px; padding:20px 40px;
             margin:12px; border-radius:4px; }
    button:active { background:#e0a33d; color:#0d0f14; }
  </style>
</head>
<body>
  <h1>APERTURE SCIENCE CONTROL PANEL</h1>
  <div>
    <form action="/cmd" method="post" style="display:inline"><button name="cmd" value="silent mode on">SILENT MODE ON</button></form>
    <form action="/cmd" method="post" style="display:inline"><button name="cmd" value="silent mode off">SILENT MODE OFF</button></form>
    <form action="/cmd" method="post" style="display:inline"><button name="cmd" value="weather">WEATHER</button></form>
    <form action="/cmd" method="post" style="display:inline"><button name="cmd" value="news">NEWS</button></form>
  </div>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(PAGE)

@app.route("/cmd", methods=["POST"])
def cmd():
    text = request.form.get("cmd", "")
    if text:
        input_queue.put(text)
    return render_template_string(PAGE)

def run_web_panel(host="0.0.0.0", port=8080):
    app.run(host=host, port=port, debug=False, use_reloader=False)