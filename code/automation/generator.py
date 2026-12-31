"""Create Packet Tracer commands from the P7 address plan and cabling."""

import csv
import json
from ipaddress import IPv4Network
from pathlib import Path

import planner

folder = Path(__file__).resolve().parent
code = folder.parent


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def get_port(rows, role):
    for row in rows:
        if row["role"] == role:
            return row["interface"]
    raise ValueError(f"Missing {role} port on {rows[0]['device']}")


def switch_commands(rows, plan):
    commands = []
    vlans = set()
    for row in rows:
        vlans.update(row["vlan"].split(";"))

    for vlan in sorted(vlans, key=int):
        commands += [f"vlan {vlan}", f"name {plan[vlan]['name']}", "exit"]

    for row in rows:
        commands.append("interface " + row["interface"])
        if row["role"] == "trunk":
            allowed = row["vlan"].replace(";", ",")
            commands += ["switchport mode trunk", "switchport trunk allowed vlan " + allowed]
        elif row["role"] == "access":
            commands += ["switchport mode access", "switchport access vlan " + row["vlan"]]
        else:
            raise ValueError("Unknown switch port role " + row["role"])
        commands.append("exit")
    return commands


def routed_port(port, address, mask):
    return [f"interface {port}", f"ip address {address} {mask}", "no shutdown", "exit"]


def dhcp_commands(net, server):
    gateway = net["gateway"]
    exclude = "ip dhcp excluded-address " + gateway
    if net["name"] == "Servers":
        exclude += " " + server
    return [
        exclude,
        "ip dhcp pool " + net["name"].upper(),
        f"network {net['network']} {net['mask']}",
        "default-router " + gateway,
        "dns-server " + server,
        "exit"
    ]


def network_match(net):
    return net["network"] + " " + net["wildcard"]


def student_filter(port, departments, server, services):
    students = departments["Students"]
    source = network_match(students)
    commands = ["ip access-list extended STUDENT_FILTER", "permit udp any eq 68 any eq 67"]
    # Allow campus services before blocking the rest of the server subnet.
    for protocol, number in services:
        commands.append(f"permit {protocol} {source} host {server} eq {number}")
    for name in ["Staff", "Servers"]:
        commands.append(f"deny ip {source} {network_match(departments[name])}")
    commands += ["permit ip any any", "exit", f"interface {port}.{students['id']}",
                 "ip access-group STUDENT_FILTER in", "exit"]
    return commands


def router_commands(name, rows, plan, settings, server, parent):
    lan = get_port(rows, "trunk")
    transit = get_port(rows, "transit")
    link = plan["0"]
    local = []
    for row in rows:
        if row["role"] == "trunk":
            local = row["vlan"].split(";")

    commands = [f"interface {lan}", "no shutdown", "exit"]
    for vlan in local:
        net = plan[vlan]
        commands += [f"interface {lan}.{vlan}", f"encapsulation dot1Q {vlan}",
                     f"ip address {net['gateway']} {net['mask']}", "exit"]
        commands += dhcp_commands(net, server)

    address = link[name.lower() + "_ip"]
    commands += routed_port(transit, address, link["mask"])
    commands += ["router ospf 1", "router-id " + settings["router_ids"][name],
                 "passive-interface default", "no passive-interface " + transit]
    for vlan in local + ["0"]:
        commands.append("network " + network_match(plan[vlan]) + " area 0")
    if name == "R1":
        commands.append("default-information originate")
    commands.append("exit")

    if name == "R1":
        wan = IPv4Network(settings["wan"])
        outside = get_port(rows, "wan")
        commands += routed_port(outside, wan[1], wan.netmask)
        # Traffic from Building B enters R1 on the transit port.
        inside = [lan + "." + vlan for vlan in local]
        for port in inside + [transit]:
            commands += ["interface " + port, "ip nat inside", "exit"]
        commands += ["interface " + outside, "ip nat outside", "exit",
                     f"access-list 1 permit {parent.network_address} {parent.hostmask}",
                     f"ip nat inside source list 1 interface {outside} overload",
                     f"ip route 0.0.0.0 0.0.0.0 {wan[2]}"]
        departments = {net["name"]: net for net in plan.values()}
        commands += student_filter(lan, departments, server, settings["services"])
    return commands


def isp_commands(rows, settings):
    wan = IPv4Network(settings["wan"])
    external = IPv4Network(settings["external"])
    commands = routed_port(get_port(rows, "wan"), wan[2], wan.netmask)
    commands += routed_port(get_port(rows, "external"), external[1], external.netmask)
    return commands


def service_sheet(settings, servers, server, inventory):
    domain = settings["domain"]
    external = IPv4Network(settings["external"])
    lines = [
        "Campus-Server", f"Static IP {server}    Mask {servers['mask']}",
        f"Gateway {servers['gateway']}    DNS {server}",
        "Enable HTTP, DNS, SMTP and POP3. Keep the campus index.html page.",
        f"A record www.{domain} -> {server}", f"A record mail.{domain} -> {server}",
        f"Mail domain {domain}", "Create accounts for " + ", ".join(settings["mail_users"]),
        f"Use mail.{domain} for incoming and outgoing mail.",
        "Set lab passwords in Packet Tracer. Keep them out of Git.", "",
        "External-Server", f"Static IP {external[2]}    Mask {external.netmask}",
        f"Gateway {external[1]}    Enable HTTP and keep the external index.html page.", "",
        "Campus-AP", f"SSID {settings['ssid']}    WPA2-PSK / AES",
        "Set the same lab key on the AP and WiFi-Laptop.", "",
        "Clients", f"Use DHCP for the following clients. Expected DNS {server}."
    ]
    for row in inventory:
        if row["role"] == "access" and row["neighbor"] != "Campus-Server":
            device = row["neighbor"]
            if device == "Campus-AP":
                device = "WiFi-Laptop via Campus-AP"
            lines.append(f"{device}    VLAN {row['vlan']}")
    return lines


def main():
    settings = json.loads((folder / "settings.json").read_text(encoding="utf-8-sig"))
    parent = IPv4Network((folder / "parent.txt").read_text().strip())
    rows = read_csv(folder / "plan.csv")
    # Detect an old plan after input.csv changes.
    expected = planner.create_plan(parent, planner.read_input())
    expected = [{key: str(value) for key, value in net.items()} for net in expected]
    if not rows or rows != expected:
        raise ValueError("plan.csv is out of date. Run planner.py first.")
    plan = {row["id"]: row for row in rows}
    departments = {row["name"]: row for row in rows}
    servers = departments["Servers"]
    subnet = IPv4Network(servers["network"] + "/" + servers["prefix"])
    if subnet.num_addresses < 8:
        raise ValueError("Servers needs room for the gateway, server and test PC.")
    server = str(subnet[2])

    inventory = read_csv(code / "campus" / "inventory.csv")
    devices = {}
    for row in inventory:
        devices.setdefault(row["device"], []).append(row)

    files = {}
    for name in ["R1", "R2", "ISP", "Core-A", "Core-B", "Access-A", "Access-B"]:
        ports = devices[name]
        commands = ["enable", "configure terminal", "hostname " + name]
        if name == "ISP":
            commands += isp_commands(ports, settings)
        elif name in ["R1", "R2"]:
            commands += router_commands(name, ports, plan, settings, server, parent)
        else:
            commands += switch_commands(ports, plan)
        files[name] = commands + ["end", "write memory"]
    files["service_settings"] = service_sheet(settings, servers, server, inventory)

    output = code / "generated"
    output.mkdir(exist_ok=True)
    for name, lines in files.items():
        path = output / (name + ".txt")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("Created", path.name)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(f"Cannot generate configurations. Check input files. {error}")
