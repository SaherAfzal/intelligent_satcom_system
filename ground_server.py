from flask import Flask, render_template
from flask_socketio import SocketIO
import struct
import math
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

app = Flask(__name__)
app.config['SECRET_KEY'] = 'satcom_session_secret_key'

socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

SECRET_KEY = b"AviationSecurityKey32BytesLong!!"

# Track historical frames to calculate the trajectory vectors dynamically
last_valid_telemetry = None

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('telemetry_packet')
def handle_telemetry(payload_wrapper=None):
    global last_valid_telemetry
    if payload_wrapper is None:
        return

    try:
        packet_bytes = payload_wrapper["packed_packet"]
        raw_size_bytes = payload_wrapper["raw_size_bytes"]

        nonce = packet_bytes[:16]
        encrypted_payload = packet_bytes[16:]
        
        algorithm = algorithms.ChaCha20(SECRET_KEY, nonce)
        cipher = Cipher(algorithm, mode=None)
        decryptor = cipher.decryptor()
        decrypted_payload = decryptor.update(encrypted_payload)
        
        (status_flag, lat, lon, altitude, airspeed, 
         pitch, roll, hydraulic_psi, egt) = struct.unpack('!BffffffHH', decrypted_payload)
        
        ui_status = "CRUISE" if status_flag == 0 else "DISTRESS"
        
        # Calculate dynamic descent rate if we have historical points
        descent_rate_fps = 100.0  # Default fallback estimation
        if last_valid_telemetry and last_valid_telemetry["altitude"] > altitude:
            descent_rate_fps = max(10.0, last_valid_telemetry["altitude"] - altitude)

        # 📐 KINEMATIC PREDICTOR CORE: Calculate Search Area if Impact State occurs
        lkp_radius_meters = 0.0
        if altitude <= 0.5 and airspeed <= 5.0 and last_valid_telemetry and last_valid_telemetry["altitude"] > 10:
            # Gliding physics formula approximation: Speed (Knots to m/s) * Time aloft (Remaining Alt / Descent rate)
            speed_mps = last_valid_telemetry["airspeed"] * 0.514444
            time_aloft_seconds = last_valid_telemetry["altitude"] / (descent_rate_fps * 10) # Adj for sample rate
            lkp_radius_meters = max(500.0, speed_mps * time_aloft_seconds)
            print(f"[💥 RESCUE ENGINE] LKP Triggered! Projecting Debris Zone Radius: {lkp_radius_meters:.1f} meters.")

        ui_data = {
            "status": ui_status,
            "latitude": float(lat),
            "longitude": float(lon),
            "altitude": round(altitude, 1),
            "airspeed": round(airspeed, 1),
            "pitch": round(pitch, 2),
            "roll": round(roll, 2),
            "hydraulic_psi": int(hydraulic_psi),
            "egt": int(egt),
            "raw_size": int(raw_size_bytes),
            "packed_size": int(len(packet_bytes)),
            "lkp_radius": lkp_radius_meters  # Pass radius to front-end Map engine
        }
        
        # Cache current frame as history for next delta calculation
        if altitude > 1.0:
            last_valid_telemetry = ui_data
            
        socketio.emit('ui_update', ui_data)
        
    except Exception as e:
        print(f"📡 SATCOM Decoder Error: Unpacking failure frame dropped: {e}")

if __name__ == '__main__':
    print("✈️ Secure GIS SATCOM Server online on Port 5001")
    socketio.run(app, host='0.0.0.0', port=5001, debug=True)