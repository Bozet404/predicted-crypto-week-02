"""Sandbox entrypoint: copy the bind receipt to the output folder."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "PREDICTED.json")
    if not os.path.exists(source):
        source = "/bot/PREDICTED.json"
    os.makedirs("/output", exist_ok=True)
    with open(source, "rb") as fh:
        payload = fh.read()
    with open("/output/PREDICTED.json", "wb") as fh:
        fh.write(payload)
    print("PREDICTED.json copied", len(payload), "bytes")


if __name__ == "__main__":
    main()
