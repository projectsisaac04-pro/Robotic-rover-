from flask import Flask, render_template_string, Response, request
import RPi.GPIO as GPIO
import cv2
import face_recognition
import os
import time

app = Flask(__name__)

last_alert = 0
latest_frame = None # Shared frame for add_face

# ================= GPIO =================
IN1, IN2, IN3, IN4 = 17, 27, 22, 23
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup([IN1, IN2, IN3, IN4], GPIO.OUT)

# ================= CAMERA =================
camera = cv2.VideoCapture(0, cv2.CAP_V4L2)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Make sure folder exists
os.makedirs("known_faces", exist_ok=True)

# ================= FACE DATA =================
known_encodings = []
known_names = []

def load_faces():
    global known_encodings, known_names
    known_encodings = []
    known_names = []

    for file in os.listdir("known_faces"):
        img = face_recognition.load_image_file(f"known_faces/{file}")
        enc = face_recognition.face_encodings(img)
        if enc:
            known_encodings.append(enc[0])
            known_names.append(os.path.splitext(file)[0])

load_faces()

# ================= MOTOR =================
def stop():
    GPIO.output([IN1, IN2, IN3, IN4], 0)

def forward():
    GPIO.output(IN1, 1); GPIO.output(IN2, 0)
    GPIO.output(IN3, 1); GPIO.output(IN4, 0)

def backward():
    GPIO.output(IN1, 0); GPIO.output(IN2, 1)
    GPIO.output(IN3, 0); GPIO.output(IN4, 1)

def turn_left():
    GPIO.output(IN1, 0); GPIO.output(IN2, 1)
    GPIO.output(IN3, 1); GPIO.output(IN4, 0)

def turn_right():
    GPIO.output(IN1, 1); GPIO.output(IN2, 0)
    GPIO.output(IN3, 0); GPIO.output(IN4, 1)

# ================= ALERT =================
alerts = []

def send_alert():
    global last_alert
    if time.time() - last_alert < 30:
        return

    timestamp = time.strftime("%H:%M:%S")
    msg = f"⚠️ [{timestamp}] Unknown person detected!"
    print(msg)
    alerts.append(msg)
    if len(alerts) > 10:
        alerts.pop(0)
    last_alert = time.time()

# ================= CAMERA STREAM =================
def gen_frames():
    global latest_frame
    frame_count = 0
    while True:
        success, frame = camera.read()
        if not success:
            continue

        # Save latest frame for add_face to use (avoids camera conflict)
        latest_frame = frame.copy()

        # Only process every 3rd frame to reduce Pi CPU load
        process_this_frame = (frame_count % 3 == 0)
        frame_count += 1

        if process_this_frame:
            small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            # Use cvtColor instead of slice trick (avoids dlib segfault)
            rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
            rgb = rgb.copy() # Ensure contiguous array

            faces = face_recognition.face_locations(rgb)
            encodings = face_recognition.face_encodings(rgb, faces)

            for enc, (top, rgt, bottom, lft) in zip(encodings, faces):
                matches = face_recognition.compare_faces(known_encodings, enc)

                if True in matches:
                    name = known_names[matches.index(True)]
                    color = (0, 255, 0)
                else:
                    name = "Unknown"
                    color = (0, 0, 255)
                    send_alert()

                # Scale back up (we resized by 0.5)
                top *= 2; rgt *= 2; bottom *= 2; lft *= 2
                cv2.rectangle(frame, (lft, top), (rgt, bottom), color, 2)
                cv2.putText(frame, name, (lft, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        _, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

# ================= ADD FACE =================
@app.route('/add_face', methods=['POST'])
def add_face():
    global latest_frame
    name = request.form.get("name")
    if not name:
        return "Name required ❌"

    if latest_frame is None:
        return "No camera frame yet, wait a few seconds ❌"

    cv2.imwrite(f"known_faces/{name}.jpg", latest_frame)
    load_faces()
    return f"Face Added ✅ ({name})"

# ================= ALERTS API =================
@app.route('/alerts')
def get_alerts():
    return "<br>".join(reversed(alerts)) if alerts else "No alerts"

# ================= UI =================
HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {
    margin:0;
    background:#0f2027;
    color:white;
    text-align:center;
    font-family:Arial;
}
h2 {margin:10px;}
img {
    width:90%;
    max-width:400px;
    border-radius:15px;
}
button {
    padding:15px;
    margin:5px;
    font-size:18px;
    border-radius:10px;
    border:none;
}
input {
    padding:10px;
    border-radius:10px;
}
#alertBox {
    background:#1a3a4a;
    padding:10px;
    margin:15px;
    border-radius:10px;
    min-height:40px;
    font-size:14px;
}
</style>
</head>

<body>

<h2>🤖 AI Security Rover</h2>

<img src="/video"><br><br>

<button onclick="send('forward')">⬆</button><br>
<button onclick="send('left')">⬅</button>
<button onclick="send('stop')">⏹</button>
<button onclick="send('right')">➡</button><br>
<button onclick="send('backward')">⬇</button>

<br><br>

<h3>Add Authorized Face</h3>
<input id="name" placeholder="Enter name">
<button onclick="addFace()">Add Face</button>

<h3>🚨 Alerts</h3>
<div id="alertBox">Loading...</div>

<script>
function send(cmd){
    fetch('/'+cmd);
}

function addFace(){
    let name = document.getElementById("name").value;
    if (!name) {
        alert("Please enter a name first");
        return;
    }
    fetch('/add_face', {
        method: 'POST',
        headers: {'Content-Type': 'application/x-www-form-urlencoded'},
        body: 'name=' + encodeURIComponent(name)
    }).then(r=>r.text()).then(alert);
}

// Poll alerts every 2 seconds
function refreshAlerts(){
    fetch('/alerts')
      .then(r => r.text())
      .then(t => document.getElementById("alertBox").innerHTML = t);
}
setInterval(refreshAlerts, 2000);
refreshAlerts();
</script>

</body>
</html>
"""

# ================= ROUTES =================
@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/forward')
def f():
    forward(); return "ok"

@app.route('/backward')
def b():
    backward(); return "ok"

@app.route('/left')
def l():
    turn_left(); return "ok"

@app.route('/right')
def r():
    turn_right(); return "ok"

@app.route('/stop')
def s():
    stop(); return "ok"

@app.route('/video')
def video():
    return Response(gen_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# ================= RUN =================
if __name__ == '__main__':
    try:
        app.run(host='0.0.0.0', port=5000, threaded=True)
    finally:
        camera.release()
        GPIO.cleanup()
