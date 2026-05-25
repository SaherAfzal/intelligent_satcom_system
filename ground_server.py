from flask import Flask, render_template
from flask_socketio import SocketIO
import struct
import math
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

app = Flask(__name__)
app.config['SECRET_KEY'] = 'satcom_session_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

SECRET_KEY = b"AviationSecurityKey32BytesLong!!"
fleet_registry = {}

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('telemetry_packet')
def handle_telemetry(payload_wrapper=None):
    global fleet_registry
    if payload_wrapper is None:
        return

    try:
        flight_id = payload_wrapper["flight_id"]
        airline = payload_wrapper["airline"]
        airframe = payload_wrapper["airframe"]
        dep = payload_wrapper["dep"]
        arr = payload_wrapper["arr"]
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
        
        if flight_id not in fleet_registry:
            fleet_registry[flight_id] = {"altitude": altitude, "airspeed": airspeed, "hydraulic_psi": hydraulic_psi, "egt": egt}

        last_frame = fleet_registry[flight_id]
        descent_rate_fps = 100.0
        if last_frame["altitude"] > altitude:
            descent_rate_fps = max(10.0, last_frame["altitude"] - altitude)

        predicted_cause = "N/A"
        lkp_radius_meters = 0.0
        
        if altitude <= 0.5 and airspeed <= 5.0 and last_frame["altitude"] > 10:
            speed_mps = last_frame["airspeed"] * 0.514444
            time_aloft_seconds = last_frame["altitude"] / (descent_rate_fps * 10)
            lkp_radius_meters = max(500.0, speed_mps * time_aloft_seconds)
            
            final_hyd = last_frame.get("hydraulic_psi", 3000)
            final_egt = last_frame.get("egt", 610)
            
            if final_hyd < 500:
                predicted_cause = "Total Loss of Flight Control Integrity due to Catastrophic Hydraulic System Depressurization"
            elif final_egt > 850:
                predicted_cause = "Severe Propulsion Plant Failure triggered by Engine Thermal Runaway / Compressor Stall"
            else:
                predicted_cause = "Uncontrolled Aerodynamic Flight Envelope Stall / High-Velocity Dive Profile"

        ui_data = {
            "flight_id": flight_id,
            "airline": airline,
            "airframe": airframe,
            "dep": dep,
            "arr": arr,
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
            "lkp_radius": lkp_radius_meters,
            "predicted_cause": predicted_cause,
            "eta": int(packet_bytes[-1]) if ui_status == "CRUISE" else 0  # Dynamic ETA byte placeholder tracking estimation
        }
        
        if altitude > 1.0:
            fleet_registry[flight_id] = ui_data
            
        socketio.emit('ui_update', ui_data)
        
    except Exception as e:
        print(f"📡 Universal Server Parsing Error: {e}")

if __name__ == '__main__':
    print("✈️ Universal Cross-Carrier Global Hub Server Online on Port 5001")
    socketio.run(app, host='0.0.0.0', port=5001, debug=True)