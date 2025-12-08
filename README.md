# SmartCity Multimodal Distributed System

Run a node:

```
python -m src.main --port 9000 --neighbors 127.0.0.1:9001,127.0.0.1:9002
```

Features:
- PyQt5 dark UI with traffic map, dashboard, controls, chat
- Traffic simulation with cars, buses, accidents, parking
- TCP JSON networking, neighbor state exchange
- Discrete Q-learning agent controlling lights/parking
- Simple consensus prioritizing urgent events
- Audio siren detection and camera motion density

Dependencies are listed in `requirements.txt`.