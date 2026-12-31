"""P7 checker for Packet Tracer show running-config exports."""

import csv
import json
import re
from ipaddress import IPv4Network
from pathlib import Path

folder = Path(__file__).resolve().parent
code = folder.parent
devices = ["R1", "R2", "ISP", "Core-A", "Core-B", "Access-A", "Access-B"]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def short_port(line):
    # Packet Tracer uses full interface names in saved configurations.
    line = re.sub(r"\b(?:GigabitEthernet|Gi)(?=\d)", "G", line, flags=re.I)
    return re.sub(r"\bFastEthernet(?=\d)", "Fa", line, flags=re.I)


def split_config(text):
    sections = {"global": []}
    current = "global"
    for raw in text.splitlines():
        line = short_port(" ".join(raw.split()))
        if not line:
            continue
        if line.startswith(("interface ", "ip dhcp pool ", "router ospf ",
                            "ip access-list extended ")):
            current = line
            sections.setdefault(current, [])
        elif line in ("!", "exit", "end"):
            current = "global"
        else:
            sections[current].append(line)
    return sections


def build_checks():
    plan = {row["id"]: row for row in read_csv(folder / "plan.csv")}
    inventory = read_csv(code / "campus" / "inventory.csv")
    settings = json.loads((folder / "settings.json").read_text(encoding="utf-8-sig"))
    wan = IPv4Network(settings["wan"])
    external = IPv4Network(settings["external"])
    checks = {name: {"global": ["hostname " + name]} for name in devices}
    departments = {net["name"]: net for net in plan.values()}
    servers = departments["Servers"]
    server = IPv4Network(servers["network"] + "/" + servers["prefix"])[2]

    for row in inventory:
        name = row["device"]
        port = short_port(row["interface"])
        role = row["role"]
        parts = checks[name]
        commands = parts.setdefault("interface " + port, [])
        vlans = row["vlan"].split(";")

        if role == "access":
            commands += ["switchport mode access", "switchport access vlan " + row["vlan"]]
        elif role == "trunk" and name not in ("R1", "R2"):
            commands += ["switchport mode trunk", "switchport trunk allowed vlan " + ",".join(vlans)]
        elif role == "trunk":
            for vlan in vlans:
                net = plan[vlan]
                section = f"interface {port}.{vlan}"
                parts[section] = [f"encapsulation dot1Q {vlan}",
                                  f"ip address {net['gateway']} {net['mask']}"]
                if name == "R1":
                    parts[section].append("ip nat inside")
                if net["name"] == "Students":
                    parts[section].append("ip access-group STUDENT_FILTER in")
                pool = "ip dhcp pool " + net["name"].upper()
                parts[pool] = [f"network {net['network']} {net['mask']}",
                               "default-router " + net["gateway"], f"dns-server {server}"]
                exclude = "ip dhcp excluded-address " + net["gateway"]
                if net["name"] == "Servers":
                    exclude += " " + str(server)
                parts["global"].append(exclude)
        elif role == "transit":
            link = plan["0"]
            address = link[name.lower() + "_ip"]
            commands.append(f"ip address {address} {link['mask']}")
            if name == "R1":
                commands.append("ip nat inside")
            parts["router ospf 1"] = ["router-id " + settings["router_ids"][name],
                                      "passive-interface default", "no passive-interface " + port]
        elif role == "wan":
            address = wan[1] if name == "R1" else wan[2]
            commands.append(f"ip address {address} {wan.netmask}")
            if name == "R1":
                commands.append("ip nat outside")
                parts["global"] += [f"ip route 0.0.0.0 0.0.0.0 {wan[2]}",
                                    f"ip nat inside source list 1 interface {port} overload"]
        elif role == "external":
            commands.append(f"ip address {external[1]} {external.netmask}")
        else:
            raise ValueError("Unknown inventory role " + role)

    for name in devices:
        if len(checks[name]) == 1:
            raise ValueError("No inventory ports for " + name)
    for row in inventory:
        name = row["device"]
        if name in ("R1", "R2") and row["role"] == "trunk":
            for vlan in row["vlan"].split(";") + ["0"]:
                net = plan[vlan]
                checks[name]["router ospf 1"].append(
                    f"network {net['network']} {net['wildcard']} area 0")
    checks["R1"]["router ospf 1"].append("default-information originate")
    parent = IPv4Network((folder / "parent.txt").read_text().strip())
    checks["R1"]["global"].append(f"access-list 1 permit {parent.network_address} {parent.hostmask}")

    # The student service exceptions must be above the two deny rules.
    students = departments["Students"]
    source = students["network"] + " " + students["wildcard"]
    rules = ["permit udp any eq 68 any eq 67"]
    for protocol, number in settings["services"]:
        rules.append(f"permit {protocol} {source} host {server} eq {number}")
    for name in ["Staff", "Servers"]:
        net = departments[name]
        rules.append(f"deny ip {source} {net['network']} {net['wildcard']}")
    rules.append("permit ip any any")
    checks["R1"]["ip access-list extended STUDENT_FILTER"] = rules
    return checks


def normalize_rule(line):
    ports = {"bootpc": "68", "bootps": "67", "domain": "53",
             "www": "80", "smtp": "25", "pop3": "110"}
    return " ".join(ports.get(word, word) for word in line.split())


def check_device(name, text, expected):
    errors = []
    actual = split_config(text)
    if not text.strip():
        return [f"{name} | empty export"]
    if not re.search(r"(?m)^\s*end\s*$", text) or "--More--" in text:
        errors.append(f"{name} | incomplete export | copy through end without paging markers")
    for section, wanted in expected.items():
        label = f"{name} | {section}"
        if section not in actual:
            errors.append(f"{label} | missing section")
            continue
        found = actual[section]
        if section.startswith("interface ") and "shutdown" in found:
            errors.append(f"{label} | expected enabled | actual shutdown")
        if section.startswith("ip access-list extended "):
            rules = [normalize_rule(line) for line in found]
            for i in range(max(len(wanted), len(rules))):
                need = wanted[i] if i < len(wanted) else "no extra rule"
                got = rules[i] if i < len(rules) else "missing"
                if need != got:
                    errors.append(f"{label} rule {i+1} | expected {need} | actual {got}")
            continue
        for command in wanted:
            if command in found:
                continue
            prefix = command.rsplit(" ", 1)[0] + " "
            for field in ["ip address ", "ip access-group ", "network ", "ip nat ",
                          "encapsulation dot1Q ", "ip dhcp excluded-address "]:
                if command.startswith(field):
                    prefix = field
            matches = [line for line in found if line.startswith(prefix)]
            got = ", ".join(matches) or "missing"
            errors.append(f"{label} | expected {command} | actual {got}")
    return errors


def main():
    checks = build_checks()
    passed = 0
    for name in devices:
        path = code / "actual" / (name + ".txt")
        if not path.is_file():
            print("FAIL", name, "| missing export", path.name)
            continue
        errors = check_device(name, path.read_text(encoding="utf-8-sig"), checks[name])
        if errors:
            for error in errors:
                print("FAIL", error)
        else:
            print("PASS", name)
            passed += 1
    print(f"\n{passed}/{len(devices)} devices passed the configuration checks.")
    return 0 if passed == len(devices) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, ValueError, OSError) as error:
        raise SystemExit(f"Check the P7 input files. {error}")
