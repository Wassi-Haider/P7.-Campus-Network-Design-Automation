"""Check the P7 sample and a larger Staff department using temporary files."""

import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

code = Path(__file__).resolve().parents[1] / "code"


def run(script):
    subprocess.run([sys.executable, automation / script], check=True, stdout=subprocess.DEVNULL)


def check(file, text):
    if text not in (output / file).read_text():
        raise AssertionError(f"{file} is missing {text}")


with TemporaryDirectory() as temp:
    automation = Path(temp) / "automation"
    output = Path(temp) / "generated"
    campus = Path(temp) / "campus"
    automation.mkdir()
    campus.mkdir()
    for name in ["input.csv", "parent.txt", "planner.py", "generator.py", "settings.json"]:
        shutil.copy(code / "automation" / name, automation)
    shutil.copy(code / "campus" / "inventory.csv", campus)

    run("planner.py")
    run("generator.py")
    for device in ["Core-A", "Core-B", "Access-A", "Access-B", "R1", "R2", "ISP"]:
        check(device + ".txt", "hostname " + device)
    check("Core-A.txt", "switchport trunk allowed vlan 10,20")
    check("Core-B.txt", "switchport trunk allowed vlan 30,40,50")
    check("Access-A.txt", "interface Fa0/2\nswitchport mode access\nswitchport access vlan 20")
    check("Access-B.txt", "interface Fa0/4\nswitchport mode access\nswitchport access vlan 40")
    check("ISP.txt", "ip address 198.51.100.1 255.255.255.0")
    check("R1.txt", "interface G0/1\nip nat inside")
    check("R1.txt", "ip nat inside source list 1 interface G0/2 overload")
    check("R1.txt", "ip access-group STUDENT_FILTER in")
    check("R1.txt", "ip address 172.16.3.129 255.255.255.192")
    check("R2.txt", "ip dhcp excluded-address 172.16.3.193 172.16.3.194")
    check("service_settings.txt", "mail.campus.test -> 172.16.3.194")
    print("PASS - Seven device files and service settings match the sample checks")

    data = automation / "input.csv"
    data.write_text(data.read_text().replace("10,Staff,51", "10,Staff,130"))
    stale = subprocess.run([sys.executable, automation / "generator.py"], capture_output=True)
    if stale.returncode == 0 or b"out of date" not in stale.stderr:
        raise AssertionError("Expected a warning about the old plan")
    print("PASS - Refused to use an old plan after input.csv changed")

    run("planner.py")
    run("generator.py")
    check("R1.txt", "ip address 172.16.3.1 255.255.255.0")
    check("R1.txt", "default-router 172.16.3.1")
    check("R1.txt", "network 172.16.3.0 0.0.0.255 area 0")
    check("R1.txt", "deny ip 172.16.0.0 0.0.1.255 172.16.3.0 0.0.0.255")
    check("R1.txt", "host 172.16.4.130 eq 80")
    check("R2.txt", "ip dhcp excluded-address 172.16.4.129 172.16.4.130")
    check("R2.txt", "ip address 172.16.4.162 255.255.255.252")
    check("service_settings.txt", "www.campus.test -> 172.16.4.130")
    print("PASS - Staff 51 to 130 updated DHCP, OSPF, ACLs, transit and DNS")

    ports = campus / "inventory.csv"
    ports.write_text(ports.read_text().replace("Fa0/4,Server-Test-PC", "Fa0/8,Server-Test-PC"))
    run("generator.py")
    check("Access-B.txt", "interface Fa0/8\nswitchport mode access\nswitchport access vlan 40")
    print("PASS - Access-B followed the changed port in the inventory")
