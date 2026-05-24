import struct
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

# 🔒 SHARED SECRET KEY (Exactly 32 bytes for ChaCha20)
SECRET_KEY = b"AviationSecurityKey32BytesLong!!"

def pack_telemetry_secure(status_flag, latitude, longitude, altitude, airspeed, pitch, roll, hydraulic_psi, egt):
    """
    Compresses 1 status flag + 2 geographic coordinates + 6 flight parameters into exactly 29 bytes, 
    then encrypts it using ChaCha20.
    Format Specifier: '!BffffffHH'
    """
    try:
        egt_int = int(egt)
        hyd_int = int(hydraulic_psi)
        
        # Pack elements using strict network bit alignment
        raw_binary_payload = struct.pack('!BffffffHH', 
            status_flag, latitude, longitude, altitude, airspeed, pitch, roll, hyd_int, egt_int
        )
        
        # Generate a unique 16-byte Nonce for this specific packet frame
        nonce = os.urandom(16)
        
        # Initialize ChaCha20 encryption
        algorithm = algorithms.ChaCha20(SECRET_KEY, nonce)
        cipher = Cipher(algorithm, mode=None)
        encryptor = cipher.encryptor()
        
        # Scramble the bytes safely
        encrypted_payload = encryptor.update(raw_binary_payload)
        
        # Return the complete 45-byte network frame packet (16-byte Nonce + 29-byte Ciphertext)
        return nonce + encrypted_payload
    except Exception as e:
        print(f"Serialization Error: {e}")
        return None