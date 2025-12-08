#!/usr/bin/env bash
python -m src.main --port 9000 --neighbors 127.0.0.1:9001 &
python -m src.main --port 9001 --neighbors 127.0.0.1:9000 &
wait