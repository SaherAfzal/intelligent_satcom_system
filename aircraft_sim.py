import time
import random
import threading
import socketio
from telemetry_encoder import pack_telemetry_secure

sio = socketio.Client()

class AircraftInstance:
    def __init__(self, flight_id, airline, airframe, dep, arr, start_lat, start_lon, heading_mode, is_doomed=False):
        self.flight_id = flight_id
        self.airline = airline
        self.airframe = airframe
        self.dep = dep
        self.arr = arr
        self.latitude = start_lat
        self.longitude = start_lon
        self.heading_mode = heading_mode  
        self.is_doomed = is_doomed        
        
        # Flight Variables
        self.altitude = random.uniform(8000.0, 15000.0)
        self.airspeed = random.uniform(270.0, 320.0)
        self.pitch = 3.5
        self.roll = 0.0
        self.hydraulic_psi = 3000.0
        self.egt = 580.0
        
        # Journey Variables
        self.eta_mins = random.randint(120, 480)
        self.emergency_triggered = False
        self.failure_tick = random.randint(50, 75) if is_doomed else 999999
        
        # 🎲 FIX: Randomize failure signature for true variable diagnostics on doom target
        self.failure_mode = random.choice(["HYD", "EGT"])

    def check_autonomous_limits(self):
        if not self.is_doomed or self.emergency_triggered:
            return self.emergency_triggered

        if self.hydraulic_psi < 1800.0:
            print(f"\n[💥 UNIVERSAL CORE ALERT] GADSS Safety Boundary Breached on {self.airline} {self.flight_id}!")
            self.emergency_triggered = True
        elif self.egt > 850.0:
            print(f"\n[💥 UNIVERSAL CORE ALERT] Thermal Exceedance Flagged on {self.airline} {self.flight_id}!")
            self.emergency_triggered = True
            
        return self.emergency_triggered

    def step_simulation(self, tick):
        # ⚠️ Degrade ONLY the chosen randomized failure asset path
        if self.is_doomed and tick >= self.failure_tick and not self.emergency_triggered:
            if self.failure_mode == "HYD":
                self.hydraulic_psi -= random.uniform(140, 200)
            else:
                self.egt += random.uniform(35, 60)

        self.check_autonomous_limits()

        if not self.emergency_triggered:
            if self.heading_mode == "NW":
                self.latitude += 0.0012
                self.longitude += 0.0008
            elif self.heading_mode == "NE":
                self.latitude += 0.0007
                self.longitude += 0.0015
            elif self.heading_mode == "W":
                self.latitude -= 0.0005
                self.longitude -= 0.0016
            elif self.heading_mode == "SW":
                self.latitude -= 0.0011
                self.longitude -= 0.0009
            elif self.heading_mode == "SE":
                self.latitude -= 0.0006
                self.longitude += 0.0014

            self.altitude = min(38000.0, self.altitude + random.uniform(60, 100))
            self.airspeed = min(475.0, self.airspeed + random.uniform(1, 4))
            self.pitch = 2.0 + random.uniform(-0.05, 0.05)
            self.roll = 0.2 + random.uniform(-0.1, 0.1)
            
            if tick % 10 == 0 and self.eta_mins > 1:
                self.eta_mins -= 1
            
            if not self.is_doomed or tick < self.failure_tick:
                self.hydraulic_psi = min(3050.0, max(2960.0, self.hydraulic_psi + random.uniform(-2, 2)))
                self.egt = min(640.0, max(590.0, self.egt + random.uniform(-1, 1)))
        else:
            self.eta_mins = 0  
            if self.altitude > 0:
                self.airspeed = max(100.0, self.airspeed - random.uniform(8, 12))
                speed_ratio = self.airspeed / 460.0
                if self.heading_mode == "NW":
                    self.latitude += 0.0004 * speed_ratio
                    self.longitude += 0.0001 * speed_ratio
                self.hydraulic_psi = max(0.0, self.hydraulic_psi - random.uniform(45, 65))
                self.egt = min(980.0, self.egt + random.uniform(8, 13))
                self.pitch = max(-24.0, self.pitch - random.uniform(1.5, 2.5))
                self.altitude = max(0.0, self.altitude - random.uniform(95, 165))
            else:
                self.airspeed, self.pitch, self.hydraulic_psi = 0.0, 0.0, 0.0

        return {
            "latitude": round(self.latitude, 5),
            "longitude": round(self.longitude, 5),
            "altitude": round(self.altitude, 1),
            "airspeed": round(self.airspeed, 1),
            "pitch": round(self.pitch, 2),
            "roll": round(self.roll, 2),
            "hydraulic_psi": round(self.hydraulic_psi, 1),
            "egt": round(self.egt, 1),
            "eta": self.eta_mins
        }

def run_aircraft_worker(aircraft):
    tick = 0
    while True:
        try:
            data = aircraft.step_simulation(tick)
            current_flag = 1 if aircraft.emergency_triggered else 0
            
            raw_string = f"{aircraft.flight_id},{current_flag},{data['latitude']},{data['longitude']},{data['altitude']}"
            raw_size = len(raw_string.encode('utf-8'))

            secure_packet = pack_telemetry_secure(
                current_flag, data['latitude'], data['longitude'],
                data['altitude'], data['airspeed'], data['pitch'], 
                data['roll'], data['hydraulic_psi'], data['egt']
            )
            
            payload_wrapper = {
                "flight_id": aircraft.flight_id,
                "airline": aircraft.airline,
                "airframe": aircraft.airframe,
                "dep": aircraft.dep,
                "arr": aircraft.arr,
                "packed_packet": secure_packet,
                "raw_size_bytes": raw_size
            }
            
            sio.emit('telemetry_packet', payload_wrapper)
            time.sleep(0.1)
            tick += 1
        except Exception:
            break

if __name__ == "__main__":
    print("📡 Booting Universal Alliance Global Core Gateway Router...")
    try:
        sio.connect('http://127.0.0.1:5001', transports=['websocket', 'polling'])
        print("[SUITE REGISTRY] Inter-carrier encryption data pipeline online.")
    except Exception as e:
        print(f"Error: {e}"); exit()

    fleet = [
        AircraftInstance("RX-151", "Riyadh Air", "Boeing 787-9 Dreamliner", "RUH", "ORD", 24.4330, 54.6511, "NW", is_doomed=True),
        AircraftInstance("EK-201", "Emirates", "Airbus A380-800", "DXB", "JFK", 24.4100, 54.6300, "NE", is_doomed=False),
        AircraftInstance("QR-077", "Qatar Airways", "Boeing 777-300ER", "DOH", "LHR", 24.4500, 54.6800, "W", is_doomed=False),
        AircraftInstance("QF-002", "Qantas", "Boeing 787-9", "SIN", "SYD", 24.3900, 54.6100, "SW", is_doomed=False),
        AircraftInstance("EY-283", "Etihad Airways", "Airbus A350-1000", "AUH", "CDG", 24.4600, 54.7100, "SE", is_doomed=False)
    ]

    for plane in fleet:
        t = threading.Thread(target=run_aircraft_worker, args=(plane,), daemon=True)
        t.start()
        print(f"[CARRIER AGENT DEPLOYED] {plane.airline} ({plane.flight_id}) -> Route Vector: {plane.dep}-{plane.arr}")

    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: print("\nSuite Offline.")