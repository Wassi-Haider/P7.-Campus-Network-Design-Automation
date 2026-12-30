import csv
import ipaddress
from pathlib import Path

folder = Path(__file__).parent


# Calculate the required subnet prefix
def calculate_prefix(hosts):
    bits = 2

    while (2 ** bits) - 2 < hosts:
        bits += 1

    return 32 - bits


# Read department information
def read_input():
    departments = []
    used_ids = []

    with open(folder / "input.csv") as file:
        reader = csv.DictReader(file)

        for row in reader:
            vlan_id = int(row["id"])
            name = row["name"].strip()
            hosts = int(row["hosts"])

            if hosts <= 0:
                raise ValueError("Host count must be positive")

            if vlan_id in used_ids:
                raise ValueError("Duplicate VLAN ID")

            if not name:
                raise ValueError("Department name is missing")

            used_ids.append(vlan_id)

            departments.append({
                "id": vlan_id,
                "name": name,
                "hosts": hosts
            })

    departments.sort(key=lambda x: x["hosts"], reverse=True)

    return departments


# Allocate subnets
def create_plan(parent, departments):
    current_ip = int(parent.network_address)
    plan = []

    for dept in departments:
        prefix = calculate_prefix(dept["hosts"])

        if prefix < parent.prefixlen:
            raise ValueError("Insufficient address space")

        network = ipaddress.IPv4Network(
            (current_ip, prefix)
        )

        if not network.subnet_of(parent):
            raise ValueError("Insufficient address space")

        first_ip = network.network_address + 1
        last_ip = network.broadcast_address - 1

        plan.append({
            "id": dept["id"],
            "name": dept["name"],
            "hosts": dept["hosts"],
            "network": str(network.network_address),
            "prefix": prefix,
            "mask": str(network.netmask),
            "wildcard": str(network.hostmask),
            "first_ip": str(first_ip),
            "last_ip": str(last_ip),
            "gateway": str(first_ip) if dept["id"] != 0 else "",
            "broadcast": str(network.broadcast_address),
            "r1_ip": str(first_ip) if dept["id"] == 0 else "",
            "r2_ip": str(last_ip) if dept["id"] == 0 else ""
        })

        current_ip = int(network.broadcast_address) + 1

    return plan


# Save results in a CSV file
def save_plan(plan):
    with open(folder / "plan.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=plan[0].keys())

        writer.writeheader()
        writer.writerows(plan)


# Display results
def display_plan(plan):
    print("\nVLSM SUBNET PLAN")
    print("-" * 60)

    for row in plan:
        print("Department:", row["name"])
        print("Network:", row["network"], "/", row["prefix"])
        print("Subnet Mask:", row["mask"])
        print("First IP:", row["first_ip"])
        print("Last IP:", row["last_ip"])
        print("Gateway:", row["gateway"])
        print("Broadcast:", row["broadcast"])
        print("-" * 60)


def main():
    try:
        with open(folder / "parent.txt") as file:
            parent = ipaddress.IPv4Network(file.read().strip())

        departments = read_input()

        if not departments:
            raise ValueError("Input file is empty")

        plan = create_plan(parent, departments)

        save_plan(plan)
        display_plan(plan)

        print("plan.csv generated successfully!")

    except (ValueError, KeyError, TypeError,
            AttributeError, OSError) as error:
        print("Error:", error)


if __name__ == "__main__":
    main()