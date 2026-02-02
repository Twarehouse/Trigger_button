


from flask import Flask, jsonify, render_template_string
import roslibpy
import threading
import time

app = Flask(__name__)

ROSBRIDGE_IP = '192.163.2.18'
ROSBRIDGE_PORT = 9090
SERVICE_NAME = '/MV6001001/wait_trigger'
SERVICE_TYPE = 'std_srvs/Trigger'

# ---------------- GLOBAL ROS OBJECTS ----------------
ros = roslibpy.Ros(
    host=ROSBRIDGE_IP,
    port=ROSBRIDGE_PORT
)

service = None
ros_ready = False


def ros_thread():
    global service, ros_ready

    def on_ready():
        global service, ros_ready
        service = roslibpy.Service(
            ros,
            SERVICE_NAME,
            SERVICE_TYPE
        )
        ros_ready = True
        print("🟢 rosbridge connected")

    ros.on_ready(on_ready)
    ros.run()   # ⚠️ reactor starts ONCE here


# Start rosbridge ONCE
threading.Thread(target=ros_thread, daemon=True).start()


# ---------------- SERVICE CALL ----------------
def call_ros_service():
    if not ros_ready:
        raise RuntimeError("ROS bridge not ready")

    result = {"done": False, "data": None, "error": None}

    def success(res):
        result["done"] = True
        result["data"] = res

    def failure(err):
        result["done"] = True
        result["error"] = err

    request = roslibpy.ServiceRequest({})

    service.call(
        request,
        callback=success,
        errback=failure
    )

    timeout = 5.0
    start = time.time()

    while not result["done"]:
        if time.time() - start > timeout:
            raise TimeoutError("ROS service timeout")
        time.sleep(0.05)

    if result["error"]:
        raise RuntimeError(result["error"])

    return result["data"]

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Robot Trigger</title>

<style>
    body {
        background: radial-gradient(circle at top, #020617, #020617 40%, #000);
        color: #e5e7eb;
        font-family: "Segoe UI", system-ui, sans-serif;
        height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .panel {
        background: rgba(15, 23, 42, 0.8);
        padding: 40px 60px;
        border-radius: 20px;
        box-shadow: 0 0 40px rgba(37, 99, 235, 0.25);
        text-align: center;
    }

    h1 {
        margin-bottom: 30px;
        font-size: 26px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }

    button {
        font-size: 22px;
        padding: 18px 42px;
        border-radius: 14px;
        border: none;
        cursor: pointer;
        color: white;
        background: linear-gradient(135deg, #2563eb, #3b82f6);
        box-shadow:
            0 8px 20px rgba(37, 99, 235, 0.5),
            inset 0 0 0 rgba(255,255,255,0);
        transition: all 0.2s ease;
    }

    button:hover {
        transform: translateY(-2px);
        box-shadow:
            0 12px 28px rgba(59, 130, 246, 0.7);
    }

    button:active {
        transform: translateY(1px) scale(0.98);
        box-shadow:
            0 6px 14px rgba(37, 99, 235, 0.6);
    }

    button:disabled {
        background: linear-gradient(135deg, #334155, #475569);
        cursor: not-allowed;
        box-shadow: none;
        transform: none;
    }

    #status {
        margin-top: 24px;
        font-size: 18px;
        min-height: 1.4em;
        opacity: 0.9;
    }
</style>
</head>

<body>
<div class="panel">
    <h1>Robot Control</h1>

    <button id="btn" onclick="trigger()">🚀 Trigger Robot</button>

    <div id="status">Idle</div>
</div>

<script>
const btn = document.getElementById('btn');
const statusEl = document.getElementById('status');

function trigger() {
    btn.disabled = true;
    statusEl.innerText = '⏳ Sending trigger…';

    fetch('/trigger', { method: 'POST' })
        .then(r => r.json())
        .then(d => {
            statusEl.innerText = d.success
                ? '✅ ' + d.message
                : '❌ ' + d.error;
        })
        .catch(() => {
            statusEl.innerText = '❌ Backend error';
        })
        .finally(() => {
            btn.disabled = false;
        });
}
</script>
</body>
</html>
"""



@app.route('/')
def index():
    return render_template_string(HTML_PAGE)


@app.route('/trigger', methods=['POST'])
def trigger_robot():
    try:
        result = call_ros_service()
        return jsonify({
            "success": True,
            "message": result.get("message", "Triggered")
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ---------------- MAIN ----------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)



# from flask import Flask, jsonify, render_template_string, request
# import roslibpy
# import threading
# import time
# import socket

# app = Flask(__name__)

# ROSBRIDGE_PORT = 9090
# SERVICE_NAME = '/MV6001001/wait_trigger'
# SERVICE_TYPE = 'std_srvs/Trigger'

# # ---------------- AUTO-DETECT ROBOT IP ----------------
# def get_local_ip():
#     """Get primary IP of host machine."""
#     s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
#     try:
#         s.connect(("8.8.8.8", 80))
#         return s.getsockname()[0]
#     finally:
#         s.close()

# def detect_robot_ip():
#     """Scan subnet for ROS bridge port."""
#     local_ip = get_local_ip()
#     subnet = ".".join(local_ip.split(".")[:3]) + "."
#     print(f"🔍 Scanning subnet {subnet}0/24 for robot...")
#     for i in range(1, 255):
#         ip = f"{subnet}{i}"
#         try:
#             with socket.create_connection((ip, ROSBRIDGE_PORT), timeout=0.2):
#                 print(f"🟢 Robot detected at {ip}")
#                 return ip
#         except:
#             continue
#     return None  # return None if not found

# ROSBRIDGE_IP = detect_robot_ip()
# if not ROSBRIDGE_IP:
#     print("⚠️ Robot not auto-detected. User will enter IP manually in UI.")

# # ---------------- GLOBAL ROS OBJECTS ----------------
# ros = None
# service = None
# ros_ready = False

# def init_ros(ip):
#     global ros, service, ros_ready
#     ros = roslibpy.Ros(host=ip, port=ROSBRIDGE_PORT)

#     def on_ready():
#         global service, ros_ready
#         service = roslibpy.Service(ros, SERVICE_NAME, SERVICE_TYPE)
#         ros_ready = True
#         print(f"🟢 rosbridge connected @ {ip}")

#     ros.on_ready(on_ready)
#     ros.run()

# # Start ROS thread if IP detected
# if ROSBRIDGE_IP:
#     threading.Thread(target=lambda: init_ros(ROSBRIDGE_IP), daemon=True).start()

# # ---------------- SERVICE CALL ----------------
# def call_ros_service():
#     if not ros_ready:
#         raise RuntimeError("ROS bridge not ready")

#     result = {"done": False, "data": None, "error": None}

#     def success(res):
#         result["done"] = True
#         result["data"] = res

#     def failure(err):
#         result["done"] = True
#         result["error"] = err

#     request = roslibpy.ServiceRequest({})
#     service.call(request, callback=success, errback=failure)

#     start = time.time()
#     timeout = 5
#     while not result["done"]:
#         if time.time() - start > timeout:
#             raise TimeoutError("ROS service timeout")
#         time.sleep(0.05)

#     if result["error"]:
#         raise RuntimeError(result["error"])
#     return result["data"]

# # ---------------- HTML ----------------
# HTML_PAGE = """
# <!DOCTYPE html>
# <html lang="en">
# <head>
# <meta charset="UTF-8">
# <title>Robot Trigger</title>
# <style>
# body { background:#020617;color:#e5e7eb;font-family:system-ui; height:100vh; display:flex;align-items:center;justify-content:center;}
# .panel { background: rgba(15,23,42,0.8); padding:40px 60px; border-radius:20px; text-align:center; box-shadow:0 0 40px rgba(37,99,235,0.25);}
# button { font-size:22px;padding:18px 42px;border-radius:14px;border:none;background:linear-gradient(135deg,#2563eb,#3b82f6);color:white; cursor:pointer;}
# button:disabled {background:#475569; cursor:not-allowed;}
# #status {margin-top:24px;font-size:18px;}
# </style>
# </head>
# <body>
# <div class="panel">
# <h1>Robot Control</h1>
# <div id="ip_input_container" style="margin-bottom:20px;">
#   <input type="text" id="robot_ip" placeholder="Enter Robot IP" style="padding:10px;font-size:16px;border-radius:8px;border:none;"/>
#   <button onclick="setIP()">✔️ Set IP</button>
# </div>
# <button id="btn" onclick="trigger()">🚀 Trigger Robot</button>
# <div id="status">Idle</div>
# </div>

# <script>
# let ROS_IP = "{{ ros_ip }}";

# function setIP() {
#     const ip = document.getElementById('robot_ip').value;
#     if (!ip) return alert("Enter a valid IP");
#     ROS_IP = ip;
#     fetch('/set_ip', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ip})})
#       .then(()=>{document.getElementById('status').innerText="✅ Robot IP set";});
# }

# const btn = document.getElementById('btn');
# const statusEl = document.getElementById('status');

# function trigger() {
#     if (!ROS_IP) return alert("Set robot IP first!");
#     btn.disabled = true;
#     statusEl.innerText='⏳ Sending trigger…';
#     fetch('/trigger', { method:'POST' })
#         .then(r => r.json())
#         .then(d => { statusEl.innerText = d.success ? '✅ ' + d.message : '❌ ' + d.error; })
#         .catch(()=>{ statusEl.innerText='❌ Backend error'; })
#         .finally(()=>{ btn.disabled=false; });
# }
# </script>
# </body>
# </html>
# """

# @app.route('/')
# def index():
#     return render_template_string(HTML_PAGE, ros_ip=ROSBRIDGE_IP)

# @app.route('/set_ip', methods=['POST'])
# def set_ip():
#     global ROSBRIDGE_IP, ros_ready
#     data = request.get_json()
#     ip = data.get("ip")
#     if ip:
#         ROSBRIDGE_IP = ip
#         ros_ready = False
#         threading.Thread(target=lambda: init_ros(ip), daemon=True).start()
#         return jsonify({"success": True})
#     return jsonify({"success": False, "error": "Invalid IP"}), 400

# @app.route('/trigger', methods=['POST'])
# def trigger_robot():
#     try:
#         result = call_ros_service()
#         return jsonify({"success": True, "message": result.get("message","Triggered")})
#     except Exception as e:
#         return jsonify({"success": False, "error": str(e)}), 500

# if __name__ == '__main__':
#     print(f"🚀 Initial robot IP: {ROSBRIDGE_IP or 'not set'}")
#     app.run(host='0.0.0.0', port=5000, debug=False)












