import base64
import hashlib
import hmac
import os
import zlib
import pickle
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import phpserialize

secret_key = "HXP6kx22QDNNg7qTZ8VC1za4dgrF4qvs"

def bytes_to_str(obj):
    if isinstance(obj, dict):
        return {bytes_to_str(k): bytes_to_str(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [bytes_to_str(i) for i in obj]
    elif isinstance(obj, bytes):
        try:
            return obj.decode('utf-8')
        except UnicodeDecodeError:
            return obj  # if cannot decode, keep as bytes
    else:
        return obj

def encode_array(data, secret_key: str) -> str:
    # Derive secret key (SHA256 hash, raw binary)
    key = hashlib.sha256(secret_key.encode()).digest()

    # Serialize to PHP associative array format
    serialized = phpserialize.dumps(data, charset='utf-8')
    
    # Compress
    compressed = zlib.compress(serialized)

    # Generate IV
    ivlen = 16  # AES block size for AES-256-CBC
    iv = os.urandom(ivlen)

    # Encrypt
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()

    # Pad to AES block size (PKCS7 padding)
    pad_len = 16 - (len(compressed) % 16)
    padded = compressed + bytes([pad_len] * pad_len)

    encrypted = encryptor.update(padded) + encryptor.finalize()

    # HMAC
    hmac_digest = hmac.new(key, encrypted, hashlib.sha256).digest()

    # Return base64 encoded result (IV + HMAC + ciphertext)
    return base64.b64encode(iv + hmac_digest + encrypted).decode()


def decode_array(encoded: str, secret_key: str = secret_key):
    # Replace spaces with "+" and base64 decode
    encoded = encoded.replace(" ", "+")
    try:
        decoded = base64.b64decode(encoded)
    except Exception:
        raise Exception("Base64 decode failed.")

    # Derive secret key
    key = hashlib.sha256(secret_key.encode()).digest()

    # Extract parts
    ivlen = 16
    iv = decoded[:ivlen]
    hmac_value = decoded[ivlen:ivlen + 32]
    encrypted_data = decoded[ivlen + 32:]

    # Verify HMAC
    calculated_hmac = hmac.new(key, encrypted_data, hashlib.sha256).digest()
    if not hmac.compare_digest(hmac_value, calculated_hmac):
        raise Exception("HMAC verification failed. Data may be corrupted or tampered.")

    # Decrypt
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded = decryptor.update(encrypted_data) + decryptor.finalize()

    # Remove PKCS7 padding
    pad_len = padded[-1]
    if pad_len < 1 or pad_len > 16:
        raise Exception("Invalid padding.")
    decrypted = padded[:-pad_len]

    # Decompress
    try:
        uncompressed = zlib.decompress(decrypted)
    except Exception:
        raise Exception("Decompression failed.")

    # Unserialize
    try:
        array = phpserialize.loads(uncompressed)
    except Exception:
        raise Exception("Unserialization failed.")

    return bytes_to_str(array)

if __name__=="__main__":
    arrr = {
            'clerk':{
                'name':"اصغر",
                'main_supervisory':0,
                'active_language':'fa'
            }
        }
    var = "Y7gGOE8UWMekST6/WhMnOkMaqIx6M2mYI5ZGFQVzCeI03zIDdylYUzsl5HbOb8OGBKcV vg1LRlZvbPlBGrRfgUw0oFPiIvRgkGoZEqct4rPL5ckYx9C olAeNzOtDiF/lVNar4nO o7QyqJDys yHzO8jSulyXhDumD1uzvTVwi/ZGgA76k2Ur4dSbrCHu/CwYOJ9LLtJjtw0U01zDEn82Lu 86zBcEiO0 7flFG2Y="
    '''
    [
            'clerk'=>[
                'name'=>'<clerk_name>',
                'Main_Supervisory'=>True/False,
                'active_language'=>'fa'
            ]
    ]
    '''

    # print(encode_array(var,secret_key))
    be = decode_array(var,secret_key)
    print(be)

