import time
import random
import socketio
from telemetry_encoder import pack_telemetry_secure

sio = socketio.Client()

class AircraftSimulator:
    def __init__(self):
        # 🔄 HARDWARE STATE RESET: Forces clean factory-default boundaries on every initialization
        self.latitude = 24.4330        
        self.longitude = 54.6511       
        self.altitude = 5000.0         
        self.airspeed = 250.0          
        self.pitch = 4.5               
        self.roll = 0.0                
        self.hydraulic_psi = 3000.0     
        self.egt = 610.0                
        
        # System Flags
        self.emergency_triggered = False
        self.random_failure_tick = random.randint(40, 80) # Dynamic failure injection horizon
        self.failure_type = random.choice(["HYDRAULIC_BURST", "ENGINE_THERMAL_RUNAWAY"])

    def check_autonomous_limits(self):
        """
        🧠 AUTONOMOUS ANOMALY DETECTION MATRIX (GADSS Mandate Compliance)
        Monitors safety margins and flags emergencies without pilot input.
        """
        if self.emergency_triggered:
            return True

        # Rule 1: Hydraulic Pressure System Collapse
        if self.hydraulic_psi < 1800.0:
            print(f"\n[AUTONOMOUS TRIGGER] CRITICAL: Hydraulic Pressure dropped to {self.hydraulic_psi:.1f} PSI!")
            self.emergency_triggered = True

        # Rule 2: Exhaust Gas Temperature Thermal Exceedance
        elif self.egt > 850.0:
            print(f"\n[AUTONOMOUS TRIGGER] CRITICAL: Engine EGT Exceeded Thermal Limits at {self.egt:.1f}°C!")
            self.emergency_triggered = True

        # Rule 3: Extreme Pitch Boundary Breach (Uncontrolled Dive)
        elif self.pitch < -8.0:
            print(f"\n[AUTONOMOUS TRIGGER] CRITICAL: Extreme Aerodynamic Pitch Boundary Deflection ({self.pitch:.2f}°)")
            self.emergency_triggered = True

        if self.emergency_triggered:
            print("[GADSS ALERT] SYSTEM AUTONOMOUS STATE CHANGE: CRUISE -> DISTRESS. FORCING HIGH-FREQUENCY ENCRYPTED SATCOM CASCADE.\n")
            
        return self.emergency_triggered

    def inject_environmental_fault(self):
        """Simulates hidden real-world environmental system deterioration before trigger"""
        if self.failure_type == "HYDRAULIC_BURST":
            self.hydraulic_psi -= random.uniform(80, 150) # Steady line bleed
        elif self.failure_type == "ENGINE_THERMAL_RUNAWAY":
            self.egt += random.uniform(15, 30) # Internal compressor deterioration

    def update_telemetry(self, tick):
        # Degrade values sequentially only if we pass our randomly chosen tick horizon
        if tick >= self.random_failure_tick and not self.emergency_triggered:
            self.inject_environmental_fault()

        # Run the internal safety margin checker matrix
        self.check_autonomous_limits()

        if not self.emergency_triggered:
            # ✈️ NORMAL FLIGHT PROFILE: Steady climb heading North-West out over the coast
            self.latitude += 0.0015    
            self.longitude += 0.0010   
            
            self.altitude = min(35000.0, self.altitude + random.uniform(80, 120))
            self.airspeed = min(460.0, self.airspeed + random.uniform(2, 5))
            self.pitch = 4.5 + random.uniform(-0.1, 0.1)
            self.roll = 1.2 + random.uniform(-0.2, 0.2)
            
            # Keep systems completely stable within normal bounds during cruise phase
            if tick < self.random_failure_tick:
                self.hydraulic_psi = min(3050.0, max(2950.0, self.hydraulic_psi + random.uniform(-5, 5)))
                self.egt = min(640.0, max(600.0, self.egt + random.uniform(-1, 2)))
        else:
            # ⚠️ EMERGENCY PROFILE: Aerodynamic decay leading to absolute impact freeze
            if self.altitude > 0:
                self.airspeed = max(120.0, self.airspeed - random.uniform(4, 8)) 
                speed_ratio = self.airspeed / 460.0
                
                self.latitude += 0.0008 * speed_ratio + random.uniform(-0.0001, 0.0001)
                self.longitude += 0.0005 * speed_ratio + random.uniform(-0.0001, 0.0001)
                
                self.hydraulic_psi = max(150.0, self.hydraulic_psi - random.uniform(25, 45))
                self.egt = min(980.0, self.egt + random.uniform(4, 8))
                self.pitch = max(-20.0, self.pitch - random.uniform(0.8, 1.8))
                self.roll = max(-45.0, min(45.0, self.roll + random.uniform(-5.0, 5.0)))
                self.altitude = max(0.0, self.altitude - random.uniform(60, 120))
            else:
                self.airspeed = 0.0
                self.pitch = 0.0
                self.roll = 0.0
                self.hydraulic_psi = 0.0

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

    # Initialize simulator instance with default properties
    sim = AircraftSimulator()
    
    print("\n=====================================================")
    print("   UNIFIED SECURE SATCOM LINK OPERATIONAL (10Hz)   ")
    print("=====================================================")
    print(f"[PREDICTIVE INFO] Active Failure Event scheduled at Tick: {sim.random_failure_tick:04d} ({sim.failure_type})")
    print("=====================================================\n")
    
    tick = 0
    try:
        while True:
            data = sim.update_telemetry(tick)
            current_flag = 1 if sim.emergency_triggered else 0
            state_label = "NORMAL" if current_flag == 0 else "DISTRESS"
            
            raw_json_string = f"{current_flag},{data['latitude']},{data['longitude']},{data['altitude']},{data['airspeed']},{data['pitch']},{data['roll']},{data['hydraulic_psi']},{data['egt']}"
            raw_size_bytes = len(raw_json_string.encode('utf-8'))

            secure_packet = pack_telemetry_secure(
                current_flag, data['latitude'], data['longitude'],
                data['altitude'], data['airspeed'], data['pitch'], 
                data['roll'], data['hydraulic_psi'], data['egt']
            )
            
            payload_wrapper = {
                "packed_packet": secure_packet,
                "raw_size_bytes": raw_size_bytes
            }
            
            sio.emit('telemetry_packet', payload_wrapper)
            print(f"Tick {tick:04d} | STATE: {state_label} | Raw String: {raw_size_bytes}B -> Packed Binary: {len(secure_packet)}B | Streaming... ", end="\r")
            
            time.sleep(0.1)
            tick += 1
                
    except KeyboardInterrupt:
        print("\nSimulation terminated manually.")
        sio.disconnect()