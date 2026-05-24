from flask import Flask, render_template
from flask_socketio import SocketIO
import struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

app = Flask(__name__)
app.config['SECRET_KEY'] = 'satcom_session_secret_key'

# 📡 ENGINE CONFIGURATION: Bound to standard threading mode
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 🔒 MUST MATCH THE TELEMETRY ENCODER KEY EXACTLY
SECRET_KEY = b"AviationSecurityKey32BytesLong!!"

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('telemetry_packet')
def handle_telemetry(payload_wrapper=None):
    if payload_wrapper is None:
        return

    try:
        # 📐 EXTRACTION: Pull the packed telemetry byte array and raw size integer
        packet_bytes = payload_wrapper["packed_packet"]
        raw_size_bytes = payload_wrapper["raw_size_bytes"]

        # 1. Parse packet frame: First 16 bytes = Nonce, remaining bytes = Encrypted Data
        nonce = packet_bytes[:16]
        encrypted_payload = packet_bytes[16:]
        
        # 2. Run the decryption sequence
        algorithm = algorithms.ChaCha20(SECRET_KEY, nonce)
        cipher = Cipher(algorithm, mode=None)
        decryptor = cipher.decryptor()
        decrypted_payload = decryptor.update(encrypted_payload)
        
        # 3. Unpack all 9 elements cleanly with Network Byte Order alignment
        (status_flag, lat, lon, altitude, airspeed, 
         pitch, roll, hydraulic_psi, egt) = struct.unpack('!BffffffHH', decrypted_payload)
        
        ui_status = "CRUISE" if status_flag == 0 else "DISTRESS"
        
        # 4. Broadcast parameters along with live payload sizing down to your UI tracking listener
        socketio.emit('ui_update', {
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
            "packed_size": int(len(packet_bytes))  # Actual length over the network wire
        })
        
    except Exception as e:
        print(f"📡 SATCOM Decoder Error: Unpacking failure frame dropped: {e}")

if __name__ == '__main__':
    print("✈️ Secure GIS SATCOM Server online on Port 5001")
    # Bound to 0.0.0.0 and moved to Port 5001 to bypass Windows loopback blocks
    socketio.run(app, host='0.0.0.0', port=5001, debug=True)