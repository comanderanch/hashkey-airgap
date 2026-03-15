"""
airgap_creator.py
Creates flash drive packages for air gapped transfer
Folds data into 89-bit strand
Writes drive_registry.json with drive identity
No network dependency — standalone creator
"""

import json
import hashlib
import secrets
import time
from pathlib import Path
from data_to_fold import encode_to_6base


def create_drive_package(data_path, output_dir,
                          max_machines=2):
    """
    Encode data into fold and write drive package.
    output_dir is the flash drive root (or sim).
    max_machines: how many machines may open this drive.
    """
    with open(data_path) as f:
        data = json.load(f)

    folded = encode_to_6base(data)

    drive_id = hashlib.sha256(
        (secrets.token_hex(16) +
         str(time.time())).encode()
    ).hexdigest()

    registry = {
        "drive_id":           drive_id,
        "created":            time.time(),
        "max_machines":       max_machines,
        "authorized_machines": [],
        "open_count":         0,
        "strand_length":      folded["strand_length"],
        "payload_hash":       folded["payload_hash"]
    }

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    (out / "fold.json").write_text(
        json.dumps(folded, indent=2)
    )
    (out / "drive_registry.json").write_text(
        json.dumps(registry, indent=2)
    )

    print(f"[✔] Drive package created")
    print(f"[✔] Drive ID:      {drive_id[:16]}...")
    print(f"[✔] Strand length: {folded['strand_length']} bits")
    print(f"[✔] Max machines:  {max_machines}")
    print(f"[✔] Output:        {out.resolve()}")
    return drive_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python airgap_creator.py"
              " <data.json> <output_dir> [max_machines]")
        sys.exit(1)
    max_m = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    create_drive_package(sys.argv[1], sys.argv[2], max_m)
