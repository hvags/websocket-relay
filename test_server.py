#!/usr/bin/env python3
"""
WebSocket test server for relay testing.
Accepts keyboard input and displays messages from clients.
Run multiple instances on different ports for testing.

Usage:
    python test_server.py [port]

Examples:
    python test_server.py 8765
    python test_server.py 8766
"""
import asyncio
import sys
import ssl
import os
import websockets
from websockets.asyncio.server import ServerConnection
from typing import Set
import signal


class WebSocketTestServer:
    def __init__(
        self,
        port: int = 8765,
        use_ssl: bool = False,
        cert_file: str = None,
        key_file: str = None,
    ):
        self.port = port
        self.use_ssl = use_ssl

        # Auto-select certificate based on port if not specified
        if use_ssl and not cert_file:
            if port == 8765:
                cert_file = "certs/server1_cert.pem"
                key_file = "certs/server1_key.pem"
            elif port == 8766:
                cert_file = "certs/server2_cert.pem"
                key_file = "certs/server2_key.pem"
            else:
                cert_file = "certs/server1_cert.pem"
                key_file = "certs/server1_key.pem"

        self.cert_file = cert_file or "certs/server1_cert.pem"
        self.key_file = key_file or "certs/server1_key.pem"
        self.clients: Set[ServerConnection] = set()
        self.is_running = False
        self.stop_event = asyncio.Event()

    async def handle_client(self, websocket: ServerConnection):
        """Handle a connected client."""
        client_id = f"{websocket.remote_address[0]}:{websocket.remote_address[1]}"
        self.clients.add(websocket)
        print(f"\n✓ Client connected: {client_id}")
        print(f"  Total clients: {len(self.clients)}")

        try:
            async for message in websocket:
                # Display received message
                if isinstance(message, bytes):
                    print(
                        f"\n← Received from {client_id} (binary, {len(message)} bytes):"
                    )
                    print(f"   {message[:100]}{'...' if len(message) > 100 else ''}")
                else:
                    print(f"\n← Received from {client_id} (text):")
                    print(f"   {message}")

        except websockets.ConnectionClosed as e:
            print(f"\n✗ Client disconnected: {client_id} ({e})")
        except Exception as e:
            print(f"\n✗ Error with client {client_id}: {e}")
        finally:
            self.clients.discard(websocket)
            print(f"  Total clients: {len(self.clients)}")

    async def handle_keyboard_input(self):
        """Handle keyboard input from console and broadcast to all clients."""
        loop = asyncio.get_event_loop()

        input_task = None

        while self.is_running:
            try:
                # Create a task for reading input
                if input_task is None:
                    input_task = loop.run_in_executor(None, sys.stdin.readline)

                # Wait for input with a timeout so we can check is_running
                try:
                    line = await asyncio.wait_for(
                        asyncio.shield(input_task), timeout=0.5
                    )
                    input_task = None  # Reset for next iteration
                except asyncio.TimeoutError:
                    # Timeout - check if we should continue
                    continue

                if not line:
                    break

                line = line.rstrip("\n")

                if not line:
                    continue

                # Broadcast to all connected clients
                if self.clients:
                    disconnected = set()
                    for client in self.clients:
                        try:
                            await client.send(line)
                        except Exception as e:
                            print(f"\n✗ Failed to send to client: {e}")
                            disconnected.add(client)

                    # Remove disconnected clients
                    self.clients -= disconnected

                    print(f"→ Sent to {len(self.clients)} client(s): {line}")
                else:
                    print("⚠ No clients connected")

            except Exception as e:
                if self.is_running:
                    print(f"\n✗ Input error: {e}")
                break

    async def run(self):
        """Start the WebSocket server and input handler."""
        self.is_running = True

        # Set up SSL context if enabled
        ssl_context = None
        protocol = "ws"
        if self.use_ssl:
            if not os.path.exists(self.cert_file) or not os.path.exists(self.key_file):
                print(f"✗ Error: SSL certificate files not found!")
                print(f"  Expected: {self.cert_file} and {self.key_file}")
                print(f"  Run: bash generate_certs.sh")
                sys.exit(1)

            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ssl_context.load_cert_chain(self.cert_file, self.key_file)
            protocol = "wss"

        # Start WebSocket server
        async with websockets.serve(
            self.handle_client,
            "0.0.0.0",
            self.port,
            ssl=ssl_context,
            ping_interval=20,
            ping_timeout=10,
        ):
            print(f"╔═══════════════════════════════════════════╗")
            print(f"║  WebSocket Test Server                    ║")
            print(f"╚═══════════════════════════════════════════╝")
            print(f"  Protocol:     {protocol.upper()}")
            print(f"  Listening on: {protocol}://0.0.0.0:{self.port}")
            print(f"  Local:        {protocol}://localhost:{self.port}")
            if self.use_ssl:
                print(f"  Certificate:  {self.cert_file}")
                print(f"  Private key:  {self.key_file}")
            print(f"\nType messages and press Enter to send to all connected clients.")
            print(f"Press Ctrl+C to stop.\n")

            # Run keyboard input handler until stopped
            input_task = asyncio.create_task(self.handle_keyboard_input())

            # Wait for stop event
            await self.stop_event.wait()

            # Cancel input task
            input_task.cancel()
            try:
                await input_task
            except asyncio.CancelledError:
                pass

    async def shutdown(self):
        """Gracefully shutdown the server."""
        print("\n\nShutting down...")
        self.is_running = False
        self.stop_event.set()

        # Close all client connections
        if self.clients:
            await asyncio.gather(
                *[client.close() for client in self.clients], return_exceptions=True
            )


def main():
    """Main entry point."""
    # Parse command line args
    port = 8765
    use_ssl = False
    cert_file = None
    key_file = None

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--ssl", "-s"):
            use_ssl = True
        elif arg in ("--cert", "-c"):
            i += 1
            if i < len(args):
                cert_file = args[i]
        elif arg in ("--key", "-k"):
            i += 1
            if i < len(args):
                key_file = args[i]
        elif arg in ("--help", "-h"):
            print(f"Usage: {sys.argv[0]} [port] [options]")
            print(f"")
            print(f"Options:")
            print(f"  --ssl, -s           Enable SSL/TLS (wss://)")
            print(
                f"  --cert, -c FILE     SSL certificate file (default: certs/cert.pem)"
            )
            print(
                f"  --key, -k FILE      SSL private key file (default: certs/key.pem)"
            )
            print(f"  --help, -h          Show this help message")
            print(f"")
            print(f"Examples:")
            print(f"  {sys.argv[0]} 8765              # HTTP WebSocket on port 8765")
            print(f"  {sys.argv[0]} 8766 --ssl        # HTTPS WebSocket on port 8766")
            sys.exit(0)
        else:
            try:
                port = int(arg)
            except ValueError:
                print(f"Error: Invalid argument '{arg}'")
                print(f"Use --help for usage information")
                sys.exit(1)
        i += 1

    # Create and run server
    server = WebSocketTestServer(port, use_ssl, cert_file, key_file)

    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        print("\n\nStopped by user")
    except Exception as e:
        print(f"\n✗ Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
