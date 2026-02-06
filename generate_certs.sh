#!/bin/bash
# Generate self-signed certificates for testing wss:// connections
# Creates separate certificates for two test servers

CERT_DIR="./certs"
DAYS=365

# Create certs directory if it doesn't exist
mkdir -p "$CERT_DIR"

echo "Generating self-signed certificates for testing..."
echo ""

# Generate certificates for Server 1
echo "[1/2] Generating certificate for Server 1 (port 8765)..."
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout "$CERT_DIR/server1_key.pem" \
  -out "$CERT_DIR/server1_cert.pem" \
  -days $DAYS \
  -subj "/C=US/ST=Test/L=Test/O=TestServer1/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
  2>/dev/null

# Generate certificates for Server 2
echo "[2/2] Generating certificate for Server 2 (port 8766)..."
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout "$CERT_DIR/server2_key.pem" \
  -out "$CERT_DIR/server2_cert.pem" \
  -days $DAYS \
  -subj "/C=US/ST=Test/L=Test/O=TestServer2/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
  2>/dev/null

echo ""
echo "✓ Certificates generated in $CERT_DIR/"
echo "  Server 1:"
echo "    - server1_cert.pem (certificate)"
echo "    - server1_key.pem  (private key)"
echo "  Server 2:"
echo "    - server2_cert.pem (certificate)"
echo "    - server2_key.pem  (private key)"
echo ""
echo "Usage examples:"
echo "  # Terminal 1 - Server 1 with SSL"
echo "  python test_server.py 8765 --ssl --cert certs/server1_cert.pem --key certs/server1_key.pem"
echo ""
echo "  # Terminal 2 - Server 2 with SSL"
echo "  python test_server.py 8766 --ssl --cert certs/server2_cert.pem --key certs/server2_key.pem"
echo ""
echo "  # Terminal 3 - Run relay (update .env first)"
echo "  # Set in .env:"
echo "  #   SOURCE_WS_URL=wss://localhost:8765"
echo "  #   TARGET_WS_URL=wss://localhost:8766"
echo "  #   VERIFY_SSL=false"
echo "  python relay.py"
