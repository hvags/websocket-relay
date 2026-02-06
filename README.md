# WebSocket Relay Service

A bidirectional WebSocket relay that forwards traffic between two WebSocket servers. Acts as a client to both connections with optional TLS support.

## Features

- ✅ Bidirectional message relay
- ✅ TLS/SSL support (wss://)
- ✅ Automatic reconnection with configurable delay
- ✅ Keep-alive ping/pong mechanism
- ✅ Binary and text message support
- ✅ Graceful shutdown handling
- ✅ Environment variable configuration
- ✅ Optional SSL certificate verification

## Requirements

- Python 3.7+
- websockets library

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Create a `.env` file or set environment variables:

```bash
SOURCE_WS_URL=ws://localhost:8080        # Source WebSocket URL
TARGET_WS_URL=wss://example.com/ws       # Target WebSocket URL
RECONNECT_DELAY=5                        # Reconnect delay in seconds
PING_INTERVAL=30                         # Keep-alive ping interval in seconds
VERIFY_SSL=true                          # Verify SSL certificates (true/false)
```

## Usage

### Basic Usage

```bash
python relay.py
```

### With Environment Variables

```bash
SOURCE_WS_URL=ws://source:8080 TARGET_WS_URL=wss://target/ws python relay.py
```

### With .env File

```bash
# Load from .env file
python -c "from dotenv import load_dotenv; load_dotenv()" && python relay.py
```

Or use a wrapper script:

```bash
#!/bin/bash
source .env
python relay.py
```

### Docker

```bash
docker build -t websocket-relay .
docker run -e SOURCE_WS_URL=ws://source:8080 -e TARGET_WS_URL=wss://target/ws websocket-relay
```

## Protocol Support

- `ws://` - Unencrypted WebSocket
- `wss://` - TLS-encrypted WebSocket (SSL/TLS)

## Architecture

```
Source WebSocket Server  ←→  Relay Service  ←→  Target WebSocket Server
     (Client)                 (This app)              (Client)
```

The relay service:
1. Connects to both WebSocket servers as a client
2. Forwards all messages from source to target
3. Forwards all messages from target to source
4. Automatically reconnects if either connection drops
5. Sends periodic pings to keep connections alive

## Handling Self-Signed Certificates

If you need to connect to WebSocket servers with self-signed certificates, set:

```bash
VERIFY_SSL=false
```

This will disable SSL certificate verification (not recommended for production).

## Graceful Shutdown

Press `Ctrl+C` or send `SIGTERM` to gracefully shut down the relay:

```bash
# Send SIGTERM
kill -TERM <pid>

# Or use Ctrl+C
^C
```

## Example

```bash
# Terminal 1: Start a WebSocket echo server
python -m websockets ws://localhost:8080

# Terminal 2: Start another WebSocket echo server  
python -m websockets ws://localhost:9090

# Terminal 3: Start the relay
SOURCE_WS_URL=ws://localhost:8080 TARGET_WS_URL=ws://localhost:9090 python relay.py

# Terminal 4: Connect to either server and see messages relayed
python -m websockets ws://localhost:8080
```

## License

MIT
