# Robotic-rover

# 🤖 AI Security Rover

A Wi-Fi controlled 6-wheel surveillance rover built with Raspberry Pi 4. Stream live video from a USB webcam and drive the rover from any device on your local network through a web interface.



---

## ✨ Features

- 📹 **Live video streaming** via USB webcam (MJPEG, ~30 fps)
- 🎮 **Web-based control** — drive from phone, tablet, or laptop
- 🚗 **6-wheel drive** with rocker-arm suspension
- 🔄 **Auto-starts on boot** via systemd — no terminal needed
- 📡 **Wi-Fi controlled** over local network
- 🌙 **Dark-themed UI** with hold-to-move controls

---

## 🛠️ Hardware

| Component | Description |
|---|---|
| Raspberry Pi 4 | Main controller |
| L298N | Dual H-bridge motor driver |
| 6× DC TT motors | Drive motors with yellow gear wheels |
| USB Webcam | Zebronics (with built-in LEDs) |
| 18650 Battery Pack | Power for motors |
| Power Bank | 5V power for Raspberry Pi |
| Wooden Chassis | Laser-cut rocker-arm frame |

---

## 🔌 Wiring

### Motor Driver (L298N) → Raspberry Pi (BCM)

| L298N Pin | Pi GPIO |
|---|---|
| IN1 | GPIO 17 |
| IN2 | GPIO 27 |
| IN3 | GPIO 22 |
| IN4 | GPIO 23 |
| ENA | GPIO 18 (PWM) |
| ENB | GPIO 19 (PWM) |
| GND | Pi GND |

### Power

- Battery pack (+) → L298N `12V` terminal
- Battery pack (−) → L298N `GND` + Pi `GND` (common ground)
- Pi powered separately by USB power bank

> ⚠️ **Never power the Pi directly from the L298N 5V output** — it's unstable and can damage the Pi.

---

## 📦 Software Stack

- **OS:** Raspberry Pi OS (Bookworm)
- **Language:** Python 3
- **Web framework:** Flask
- **Video:** OpenCV with V4L2 backend
- **Service manager:** systemd
- **Virtual env:** `myenv`

---

## 🚀 Setup

### 1. Clone or copy project files
```bash
cd ~/Documents
# place main.py here
```

### 2. Create virtual environment
```bash
python3 -m venv myenv
source myenv/bin/activate
```

### 3. Install dependencies
```bash
pip install flask opencv-python RPi.GPIO
```

### 4. Test manually
```bash
python3 main.py
```
Open `http://<pi-ip>:5000` on your phone.

### 5. Enable auto-start on boot

Create the systemd service:
```bash
sudo nano /etc/systemd/system/rover.service
```

Paste:
```ini
[Unit]
Description=AI Security Rover
After=network.target

[Service]
User=isaacrock
WorkingDirectory=/home/isaacrock/Documents
ExecStart=/home/isaacrock/Documents/myenv/bin/python /home/isaacrock/Documents/main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable rover.service
sudo systemctl start rover.service
sudo systemctl status rover.service
```

---

## 🎮 Usage

1. Power on the Pi (no HDMI, keyboard, or mouse needed)
2. Wait ~30 seconds for boot + service start
3. Connect your phone to the **same Wi-Fi** as the Pi
4. Open browser → `http://<pi-ip>:5000`
5. Drive! Hold direction buttons to move, release to stop

### Find the Pi's IP
```bash
hostname -I
```

> 💡 **Tip:** Set a static IP via your router's DHCP reservation so the address never changes.

---

## 🛠️ Useful Commands

| Task | Command |
|---|---|
| Check service status | `sudo systemctl status rover.service` |
| Stop the rover | `sudo systemctl stop rover.service` |
| Restart the rover | `sudo systemctl restart rover.service` |
| Disable auto-start | `sudo systemctl disable rover.service` |
| View live logs | `journalctl -u rover.service -f` |
| Find Pi's IP | `hostname -I` |
| List webcam formats | `v4l2-ctl --list-formats-ext -d /dev/video0` |

---

## 📁 Project Structure

```
~/Documents/
├── main.py              # Main Flask + motor + camera control
├── myenv/               # Python virtual environment
└── README.md            # This file
```

---

## 🐛 Troubleshooting

**Page shows "Offline" in browser**
- Make sure phone is on Wi-Fi, NOT mobile data
- Both devices must be on the same network

**Video feed not loading**
- Check webcam is detected: `ls /dev/video*`
- Test webcam: `fswebcam test.jpg`

**Buttons don't move motors**
- Verify L298N has power (LED indicator should be on)
- Check battery voltage
- Confirm common ground between Pi and L298N
- Test routes manually: `curl http://localhost:5000/forward`

**Service won't start**
- Check logs: `journalctl -u rover.service -n 50`
- Verify Python path in service file matches your venv

---

## 🔮 Future Improvements

- [ ] Pan-tilt servo for camera
- [ ] Battery voltage monitoring
- [ ] OLED status display showing IP and battery
- [ ] AI object detection (TensorFlow Lite)
- [ ] HTTPS via Let's Encrypt
- [ ] Remote access through Tailscale or Cloudflare Tunnel
- [ ] Recording functionality with motion detection
- [ ] Voice control via Bluetooth mic

---

## 👤 Author

**Immanuel Isaac**  
Built as a personal robotics project — June 2026

---

## 📄 License

Free to use, modify, and learn from. Attribution appreciated.
