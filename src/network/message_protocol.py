# src/network/message_protocol.py
import json
from typing import Dict

def encode(kind: str, payload: Dict) -> bytes:
    return json.dumps({"kind": kind, "payload": payload}).encode("utf-8")

def decode(data: bytes) -> Dict:
    return json.loads(data.decode("utf-8"))
#         Uniformise les messages pour tous les types de communication (chat, urgence, trafic,
# propositions).
# 2. Facilite le multithreading et le networking :
# o Le ReceiverThread reçoit des octets → decode() → queue → Node traite le
# message.
# 3. Interopérabilité : tous les nœuds, même sur différentes machines, peuvent
# comprendre le format JSON.


#         1. Node A détecte un accident → encode un message événement :
# msg = encode("event", {"type": "accident", "location": "(10,20)", "priority": "medium"})
# net.broadcast(msg)
# 2. Node B reçoit ce message → decode → traite → UI affiche notification et ajuste feux
# si nécessaire.