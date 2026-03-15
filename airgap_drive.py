"""
airgap_drive.py
Flash drive authorization and verification
Drive IS the authorization — no network registry
Two authorized machines per drive default
Fold opens only on authorized machines
"""

import sys
import uuid
import json
import hashlib
import time
from pathlib import Path

# Allow import of data_to_fold from the same directory
# as this script regardless of working directory
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))


def get_machine_id():
    """Stable machine fingerprint — MAC based."""
    mac_int = uuid.getnode()
    mac_hex = ':'.join(
        f'{(mac_int >> i) & 0xff:02x}'
        for i in range(40, -1, -8)
    )
    return hashlib.sha256(mac_hex.encode()).hexdigest()


def load_drive(drive_root):
    reg_path = Path(drive_root) / "drive_registry.json"
    if not reg_path.exists():
        raise FileNotFoundError(
            f"No drive_registry.json at {drive_root}"
        )
    with open(reg_path) as f:
        return json.load(f), reg_path


def save_drive(registry, reg_path):
    with open(reg_path, 'w') as f:
        json.dump(registry, f, indent=2)


def authorize_machine(drive_root="."):
    """
    Register this machine on the drive.
    Fails if max_machines already reached.
    Drive carries its own authorization list.
    No network call. No external registry.
    """
    registry, reg_path = load_drive(drive_root)
    machine_id = get_machine_id()

    authorized = registry.get("authorized_machines", [])

    # Already registered
    if any(m["machine_id"] == machine_id
           for m in authorized):
        print(f"[✔] Machine already authorized on drive")
        return True

    # At capacity
    if len(authorized) >= registry["max_machines"]:
        print(f"[!] Drive at capacity — "
              f"{registry['max_machines']} machines max")
        print(f"[!] Cannot authorize new machine")
        return False

    authorized.append({
        "machine_id":  machine_id,
        "hint":        machine_id[:16] + "...",
        "authorized":  time.time(),
        "open_count":  0
    })
    registry["authorized_machines"] = authorized
    save_drive(registry, reg_path)

    print(f"[✔] Machine authorized on drive")
    print(f"[✔] Machine ID: {machine_id[:16]}...")
    print(f"[✔] Slot {len(authorized)}"
          f" of {registry['max_machines']}")
    return True


def verify_drive_auth(drive_root="."):
    """
    Verify this machine is authorized for this drive.
    Returns True if authorized. False if not.
    Does NOT fire network alerts — airgap has no network.
    """
    registry, reg_path = load_drive(drive_root)
    machine_id = get_machine_id()
    authorized = registry.get("authorized_machines", [])

    for m in authorized:
        if m["machine_id"] == machine_id:
            # Record open
            m["open_count"] = m.get("open_count", 0) + 1
            m["last_opened"] = time.time()
            registry["open_count"] = (
                registry.get("open_count", 0) + 1
            )
            save_drive(registry, reg_path)
            print(f"[✔] Drive authorized — "
                  f"machine confirmed")
            print(f"[✔] Open count: "
                  f"{registry['open_count']}")
            return True

    print(f"[!] Machine NOT authorized for this drive")
    print(f"[!] Machine ID: {machine_id[:16]}...")
    print(f"[!] Authorized slots: "
          f"{len(authorized)}/{registry['max_machines']}")
    return False


def open_fold(drive_root="."):
    """
    Verify authorization then return fold payload.
    This is the gate — no auth, no fold.
    """
    if not verify_drive_auth(drive_root):
        print("[!] FOLD ACCESS DENIED — "
              "unauthorized machine")
        return None

    fold_path = Path(drive_root) / "fold.json"
    if not fold_path.exists():
        print("[!] No fold.json on drive")
        return None

    with open(fold_path) as f:
        folded = json.load(f)

    print(f"[✔] Fold opened — "
          f"{folded['strand_length']} bits")
    print(f"[✔] Payload hash: "
          f"{folded['payload_hash'][:16]}...")
    print()
    payload = folded.get("payload", {})
    print(json.dumps(payload, indent=2))
    return folded


def update_fold(data_json_path, drive_root="."):
    """
    Replace fold on drive with new data.
    Machine must already be authorized.
    New drive not required — fold updates in place.
    """
    if not verify_drive_auth(drive_root):
        print("[!] UPDATE DENIED — unauthorized machine")
        return False

    from data_to_fold import encode_to_6base

    with open(data_json_path) as f:
        new_data = json.load(f)

    new_fold = encode_to_6base(new_data)

    fold_path = Path(drive_root) / "fold.json"
    with open(fold_path, 'w') as f:
        json.dump(new_fold, f, indent=2)

    # Update registry metadata
    registry, reg_path = load_drive(drive_root)
    registry["strand_length"]  = new_fold["strand_length"]
    registry["payload_hash"]   = new_fold["payload_hash"]
    registry["last_updated"]   = time.time()
    save_drive(registry, reg_path)

    print(f"[✔] Fold updated — no new drive needed")
    print(f"[✔] New strand:  {new_fold['strand_length']} bits")
    print(f"[✔] Payload hash: "
          f"{new_fold['payload_hash'][:16]}...")
    return True


def drive_status(drive_root="."):
    registry, _ = load_drive(drive_root)
    print(f"\n== DRIVE STATUS ==")
    print(f"  Drive ID:    {registry['drive_id'][:16]}...")
    print(f"  Strand:      "
          f"{registry['strand_length']} bits")
    print(f"  Max machines:{registry['max_machines']}")
    print(f"  Authorized:  "
          f"{len(registry['authorized_machines'])}")
    print(f"  Open count:  {registry.get('open_count', 0)}")
    if "network_trust" in registry:
        t = registry["network_trust"]
        print(f"  Net trust:   {t['trust_level']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"

    # Optional drive root — defaults to "."
    root = sys.argv[2] if len(sys.argv) > 2 else "."

    if cmd in ("authorize", "install"):
        authorize_machine(root)
    elif cmd == "verify":
        verify_drive_auth(root)
    elif cmd == "open":
        open_fold(root)
    elif cmd == "update":
        # argv[2] = data file, argv[3] = drive_root (opt)
        data_file  = sys.argv[2] if len(sys.argv) > 2 else None
        drive_root = sys.argv[3] if len(sys.argv) > 3 else "."
        if not data_file:
            print("Usage: airgap_drive.py update <data.json> [drive_root]")
        else:
            update_fold(data_file, drive_root)
    elif cmd == "status":
        drive_status(root)
