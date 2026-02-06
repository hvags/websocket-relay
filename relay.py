#!/usr/bin/env python3
import asyncio
import os
import signal
import sys
from typing import Optional
import websockets
from websockets.asyncio.client import ClientConnection
import ssl
from dotenv import load_dotenv


class WebSocketRelay:
    def __init__(
        self,
        source_url: str,
        target_url: str,
        reconnect_delay: int = 5,
        ping_interval: int = 30,
        verify_ssl: bool = True,
    ):
        self.source_url = source_url
        self.target_url = target_url
        self.reconnect_delay = reconnect_delay
        self.ping_interval = ping_interval
        self.verify_ssl = verify_ssl

        self.source_ws: Optional[ClientConnection] = None
        self.target_ws: Optional[ClientConnection] = None
        self.is_running = False

        # SSL context for wss:// connections
        self.ssl_context = None
        if not verify_ssl:
            self.ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            self.ssl_context.check_hostname = False
            self.ssl_context.verify_mode = ssl.CERT_NONE

    async def connect_source(self) -> Optional[ClientConnection]:
        """Connect to the source WebSocket server."""
        while self.is_running:
            try:
                print(f"Connecting to source: {self.source_url}")
                ws = await websockets.connect(
                    self.source_url,
                    ssl=self.ssl_context,
                    ping_interval=self.ping_interval,
                    ping_timeout=10,
                )
                print("✓ Source connection established")
                return ws
            except Exception as e:
                print(f"✗ Failed to connect to source: {e}")
                print(f"Retrying in {self.reconnect_delay} seconds...")
                await asyncio.sleep(self.reconnect_delay)
        return None

    async def connect_target(self) -> Optional[ClientConnection]:
        """Connect to the target WebSocket server."""
        while self.is_running:
            try:
                print(f"Connecting to target: {self.target_url}")
                ws = await websockets.connect(
                    self.target_url,
                    ssl=self.ssl_context,
                    ping_interval=self.ping_interval,
                    ping_timeout=10,
                )
                print("✓ Target connection established")
                return ws
            except Exception as e:
                print(f"✗ Failed to connect to target: {e}")
                print(f"Retrying in {self.reconnect_delay} seconds...")
                await asyncio.sleep(self.reconnect_delay)
        return None

    async def relay_source_to_target(self):
        """Relay messages from source to target."""
        while self.is_running:
            try:
                self.source_ws = await self.connect_source()
                if not self.source_ws:
                    break

                async for message in self.source_ws:
                    if self.target_ws:
                        try:
                            await self.target_ws.send(message)
                            msg_type = (
                                "binary" if isinstance(message, bytes) else "text"
                            )
                            size = len(message)
                            print(
                                f"→ Relayed {size} bytes ({msg_type}) from source to target"
                            )
                        except Exception:
                            print("⚠ Target not connected, dropping message")
                    else:
                        print("⚠ Target not connected, dropping message")

            except websockets.ConnectionClosed as e:
                print(f"✗ Source connection closed: {e}")
            except Exception as e:
                print(f"✗ Source relay error: {e}")
            finally:
                if self.source_ws:
                    await self.source_ws.close()
                    self.source_ws = None

                if self.is_running:
                    print(
                        f"Reconnecting to source in {self.reconnect_delay} seconds..."
                    )
                    await asyncio.sleep(self.reconnect_delay)

    async def relay_target_to_source(self):
        """Relay messages from target to source."""
        while self.is_running:
            try:
                self.target_ws = await self.connect_target()
                if not self.target_ws:
                    break

                async for message in self.target_ws:
                    if self.source_ws:
                        try:
                            await self.source_ws.send(message)
                            msg_type = (
                                "binary" if isinstance(message, bytes) else "text"
                            )
                            size = len(message)
                            print(
                                f"← Relayed {size} bytes ({msg_type}) from target to source"
                            )
                        except Exception:
                            print("⚠ Source not connected, dropping message")
                    else:
                        print("⚠ Source not connected, dropping message")

            except websockets.ConnectionClosed as e:
                print(f"✗ Target connection closed: {e}")
            except Exception as e:
                print(f"✗ Target relay error: {e}")
            finally:
                if self.target_ws:
                    await self.target_ws.close()
                    self.target_ws = None

                if self.is_running:
                    print(
                        f"Reconnecting to target in {self.reconnect_delay} seconds..."
                    )
                    await asyncio.sleep(self.reconnect_delay)

    async def start(self):
        """Start the relay service."""
        print("Starting WebSocket relay...")
        print(f"Source: {self.source_url}")
        print(f"Target: {self.target_url}")
        print(f"Reconnect delay: {self.reconnect_delay}s")
        print(f"Ping interval: {self.ping_interval}s")
        print(f"SSL verification: {self.verify_ssl}")

        self.is_running = True

        # Run both relay tasks concurrently
        await asyncio.gather(
            self.relay_source_to_target(),
            self.relay_target_to_source(),
            return_exceptions=True,
        )

    async def stop(self):
        """Stop the relay service."""
        print("\nStopping WebSocket relay...")
        self.is_running = False

        if self.source_ws:
            await self.source_ws.close()
        if self.target_ws:
            await self.target_ws.close()

        print("Relay stopped")


async def main():
    # Load environment variables from .env file (override existing env vars)
    load_dotenv(override=True)

    # Load configuration from environment variables
    source_url = os.getenv("SOURCE_WS_URL", "ws://localhost:8765")
    target_url = os.getenv("TARGET_WS_URL", "ws://localhost:8766")
    reconnect_delay = int(os.getenv("RECONNECT_DELAY", "5"))
    ping_interval = int(os.getenv("PING_INTERVAL", "30"))
    verify_ssl = os.getenv("VERIFY_SSL", "true").lower() == "true"

    relay = WebSocketRelay(
        source_url=source_url,
        target_url=target_url,
        reconnect_delay=reconnect_delay,
        ping_interval=ping_interval,
        verify_ssl=verify_ssl,
    )

    # Setup signal handlers for graceful shutdown
    loop = asyncio.get_running_loop()

    def signal_handler():
        print("\nReceived shutdown signal")
        asyncio.create_task(relay.stop())

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, signal_handler)

    try:
        await relay.start()
    except KeyboardInterrupt:
        await relay.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown complete")
        sys.exit(0)
