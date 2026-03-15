"""
airgap_drive.py
Flash drive authorization and verification
Drive IS the authorization — no network registry
Two authorized machines per drive default
Fold opens only on authorized machines
"""

import uuid
import json
import hashlib
import time
from pathlib import Path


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


def authorize_machine(drive_root):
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


def verify_drive_auth(drive_root):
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


def open_fold(drive_root):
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
    return folded


def drive_status(drive_root):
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
    import sys
    if len(sys.argv) < 3:
        print("Usage: python airgap_drive.py "
              "<authorize|verify|open|status> <drive_root>")
        sys.exit(1)
    cmd  = sys.argv[1]
    root = sys.argv[2]
    if cmd == "authorize":
        authorize_machine(root)
    elif cmd == "verify":
        verify_drive_auth(root)
    elif cmd == "open":
        fold = open_fold(root)
        if fold:
            import json
            print(json.dumps(
                fold.get("payload"), indent=2
            ))
    elif cmd == "status":
        drive_status(root)
