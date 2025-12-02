# src/network/message_protocol.py
import json
from typing import Dict

def encode(kind: str, payload: Dict) -> bytes:
    return json.dumps({"kind": kind, "payload": payload}).encode("utf-8")

def decode(data: bytes) -> Dict:
    return json.loads(data.decode("utf-8"))
