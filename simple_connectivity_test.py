"""Test if API is reachable."""
import socket

def test_port():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    try:
        result = sock.connect_ex(('localhost', 8000))
        if result == 0:
            print("Port 8000 is OPEN")
            return True
        else:
            print(f"Port 8000 is CLOSED (error code: {result})")
            return False
    except Exception as e:
        print(f"Connection error: {e}")
        return False
    finally:
        sock.close()

if __name__ == "__main__":
    test_port()
