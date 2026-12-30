import sys
import ipaddress
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]
                    / "code" / "automation"))

from planner import calculate_prefix, create_plan, read_input


print("VLSM Testing")
print("---------------------------")

# Test 1
if calculate_prefix(62) == 26:
    print("Test 1: 62 hosts - PASS")
else:
    print("Test 1: FAIL")

# Test 2
if calculate_prefix(63) == 25:
    print("Test 2: 63 hosts - PASS")
else:
    print("Test 2: FAIL")

# Test 3
parent = ipaddress.IPv4Network("172.16.0.0/20")

try:
    create_plan(parent, [
        {"id": 10, "name": "Test", "hosts": 4095}
    ])
    print("Test 3: FAIL")

except ValueError:
    print("Test 3: Insufficient space - PASS")

# Test 4
departments = read_input()
plan = create_plan(parent, departments)

networks = []

for row in plan:
    address = row["network"] + "/" + str(row["prefix"])
    networks.append(ipaddress.IPv4Network(address))

overlap = False

for i in range(len(networks)):
    for j in range(i + 1, len(networks)):
        if networks[i].overlaps(networks[j]):
            overlap = True

if overlap == False:
    print("Test 4: No overlapping networks - PASS")
else:
    print("Test 4: FAIL")