import time
import random
import socketio
from telemetry_encoder import pack_telemetry_secure

sio = socketio.Client()

class AircraftSimulator:
    def __init__(self):
        # 🌐 STARTING COORDINATES: Abu Dhabi International Airport (AUH)
        self.latitude = 24.4330        
        self.longitude = 54.6511       
        
        # Flight Dynamics Parameters
        self.altitude = 5000.0         
        self.airspeed = 250.0          
        self.pitch = 4.5               
        self.roll = 0.0                
        self.hydraulic_psi = 3000.0     
        self.egt = 610.0                
        self.emergency_triggered = False

    def trigger_catastrophic_failure(self):
        self.emergency_triggered = True
        print("\n\n[ALERT] ALERT! CRITICAL HYDRAULIC LEAK DETECTED OVER THE GULF !!!")
        print("[SYSTEM] INITIALIZING HIGH-FREQUENCY SECURE TELEMETRY STREAM WITH LIVE GPS NAVIGATION DATA...\n")

    def update_telemetry(self):
        if not self.emergency_triggered:
            # ✈️ NORMAL FLIGHT PROFILE: Steady climb heading North-West out over the coast
            self.latitude += 0.0015    
            self.longitude += 0.0010   
            
            self.altitude = min(35000.0, self.altitude + random.uniform(80, 120))
            self.airspeed = min(460.0, self.airspeed + random.uniform(2, 5))
            self.pitch = 4.5 + random.uniform(-0.1, 0.1)
            self.roll = 1.2 + random.uniform(-0.2, 0.2)
            self.hydraulic_psi = min(3050.0, self.hydraulic_psi + random.uniform(-3, 3))
            self.egt = min(680.0, self.egt + random.uniform(-0.5, 1.5))
        else:
            # ⚠️ EMERGENCY PROFILE: Aerodynamic decay leading to absolute impact freeze
            if self.altitude > 0:
                # 1. Airspeed decays as engines/systems lose performance
                self.airspeed = max(120.0, self.airspeed - random.uniform(4, 8)) 
                
                # 2. Velocity scaler (Slower forward speed = shorter distance covered per tick)
                speed_ratio = self.airspeed / 460.0
                
                # 3. Dynamic coordinate updates based on remaining momentum
                self.latitude += 0.0008 * speed_ratio + random.uniform(-0.0001, 0.0001)
                self.longitude += 0.0005 * speed_ratio + random.uniform(-0.0001, 0.0001)
                
                # 4. Critical parameters fail side-by-side
                self.hydraulic_psi = max(150.0, self.hydraulic_psi - random.uniform(25, 45))
                self.egt = min(980.0, self.egt + random.uniform(4, 8))
                self.pitch = max(-20.0, self.pitch - random.uniform(0.8, 1.8))
                self.roll = max(-45.0, min(45.0, self.roll + random.uniform(-5.0, 5.0)))
                self.altitude = max(0.0, self.altitude - random.uniform(60, 120))
            else:
                # 🛑 IMPACT / DITCH STATE: Altitude hits 0. Everything locks into a permanent freeze.
                self.airspeed = 0.0
                self.pitch = 0.0
                self.roll = 0.0
                self.hydraulic_psi = 0.0
                # Coordinates lock completely in place where the aircraft touched down.

        return {
            "latitude": round(self.latitude, 5),
            "longitude": round(self.longitude, 5),
            "altitude": round(self.altitude, 1),
            "airspeed": round(self.airspeed, 1),
            "pitch": round(self.pitch, 2),
            "roll": round(self.roll, 2),
            "hydraulic_psi": round(self.hydraulic_psi, 1),
            "egt": round(self.egt, 1)
        }

if __name__ == "__main__":
    connected = False
    print("📡 Initializing SATCOM hardware link interface...")
    
    while not connected:
        try:
            sio.connect('http://127.0.0.1:5001', transports=['websocket', 'polling'])
            connected = True
            print("[NETWORK] Success! Connected and synced with Ground Station Server.")
        except Exception:
            print("⏳ Server handshake pending... Retrying connection link in 2 seconds...", end="\r")
            time.sleep(2)

    sim = AircraftSimulator()
    print("\n=====================================================")
    print("   UNIFIED SECURE SATCOM LINK OPERATIONAL (10Hz)   ")
    print("=====================================================")
    
    tick = 0
    try:
        while True:
            data = sim.update_telemetry()
            current_flag = 1 if sim.emergency_triggered else 0
            state_label = "NORMAL" if current_flag == 0 else "DISTRESS"
            
            # 📐 COMPRESSION LOGIC: Calculate size of unoptimized plain text string 
            raw_json_string = f"{current_flag},{data['latitude']},{data['longitude']},{data['altitude']},{data['airspeed']},{data['pitch']},{data['roll']},{data['hydraulic_psi']},{data['egt']}"
            raw_size_bytes = len(raw_json_string.encode('utf-8'))

            # Pack data using your binary bit-packing and cryptographic engine
            secure_packet = pack_telemetry_secure(
                current_flag, data['latitude'], data['longitude'],
                data['altitude'], data['airspeed'], data['pitch'], 
                data['roll'], data['hydraulic_psi'], data['egt']
            )
            
            # Encapsulate components into a unified pipeline network wrapper
            payload_wrapper = {
                "packed_packet": secure_packet,
                "raw_size_bytes": raw_size_bytes
            }
            
            sio.emit('telemetry_packet', payload_wrapper)
            print(f"Tick {tick:04d} | STATE: {state_label} | Raw String: {raw_size_bytes}B -> Packed Binary: {len(secure_packet)}B | Streaming... ", end="\r")
            
            time.sleep(0.1)
            tick += 1
            
            if tick == 60:
                sim.trigger_catastrophic_failure()
                
    except KeyboardInterrupt:
        print("\nSimulation terminated manually.")
        sio.disconnect()