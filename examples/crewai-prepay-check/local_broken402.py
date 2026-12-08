"""Local HTTPS server with a deliberately malformed x402 challenge."""

import argparse
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer


class Broken402(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(402)
        self.send_header("PAYMENT-REQUIRED", "not-a-valid-payload")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"error": "payment required"}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cert", default="localhost.pem")
    parser.add_argument("--key", default="localhost-key.pem")
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", 8402), Broken402)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(args.cert, args.key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    print("Serving broken 402 at https://localhost:8402/paid", flush=True)
    server.serve_forever()
