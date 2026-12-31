"""Test the checker with changes to strings in memory. No export is edited."""

import sys
from pathlib import Path

code = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(code / "automation"))
import checker


def run_tests():
    checks = checker.build_checks()
    originals = {}
    for name in checker.devices:
        text = (code / "actual" / (name + ".txt")).read_text(encoding="utf-8-sig")
        errors = checker.check_device(name, text, checks[name])
        if errors:
            raise SystemExit("Fix the original export first.\n" + "\n".join(errors))
        originals[name] = text
    print("PASS - All seven original exports passed")
    print("The following errors are intentional. Only in-memory copies are changed.\n")

    tests = [
        ("Wrong DHCP gateway", "R1", "default-router 172.16.3.129",
         "default-router 172.16.3.150", "ip dhcp pool STAFF"),
        ("Missing VLAN tag", "R2", "encapsulation dot1Q 40", "", "interface G0/0.40"),
        ("Wrong subnet mask", "R2", "ip address 172.16.3.193 255.255.255.224",
         "ip address 172.16.3.193 255.255.255.0", "interface G0/0.40"),
        ("Missing trunk VLAN", "Core-B", "switchport trunk allowed vlan 30,40,50",
         "switchport trunk allowed vlan 30,50", "switchport trunk allowed vlan"),
        ("Incorrect access VLAN", "Access-A", "switchport access vlan 10",
         "switchport access vlan 20", "interface Fa0/1"),
        ("Missing ACL attachment", "R1", "ip access-group STUDENT_FILTER in",
         "", "interface G0/0.20"),
        ("Missing interface section", "ISP", "interface GigabitEthernet0/1",
         "interface GigabitEthernet0/9", "interface G0/1 | missing section")
    ]
    for title, name, old, new, detail in tests:
        changed = originals[name].replace(old, new, 1)
        if changed == originals[name]:
            raise SystemExit(f"Test input differs from the P7 sample. Could not find {old}")
        errors = checker.check_device(name, changed, checks[name])
        if not any(detail in error for error in errors):
            raise SystemExit("FAIL - Did not detect " + title)
        print("PASS - Detected", title)
        print(" ", errors[0])
    print(f"\n{len(tests)}/{len(tests)} intentional errors detected.")


if __name__ == "__main__":
    run_tests()
