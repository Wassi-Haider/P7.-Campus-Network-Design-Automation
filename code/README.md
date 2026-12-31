# Run the P7 campus demo

Use Cisco Packet Tracer 9.0.1 and Python 3. The Windows test environment used Python 3.14.4. The campus scripts use only the Python standard library. No pip install is needed. Run the commands below from the repository root. On systems without the Windows py launcher, use python3.

## Choose the topology

| File under code/campus/ | Purpose |
|---|---|
| campus.pkt | Main demo. Use this file for DNS, web, mail, Wi-Fi, ACL and external access checks. |
| campus_test.pkt | Clean starting topology from commit 28fd498. Save a separate copy before applying commands. |
| campus_generated.pkt | Saved after the generated commands and wired connectivity tests. Use the main demo for the complete service setup. |

## Reproduce the Python results

```powershell
py code/automation/planner.py
py tests/test_planner.py
py code/automation/generator.py
py tests/test_generator.py
py code/automation/checker.py
py tests/test_checker.py
```

1. The planner reads code/automation/input.csv and parent.txt, then rewrites plan.csv. Expect six networks. Check the console for errors before continuing. The planner tests cover 62 and 63 hosts, insufficient space for 4,095 hosts and overlap.
2. The generator reads the plan, inventory.csv and settings.json. It writes seven Cisco command files and service_settings.txt under code/generated/. The test changes the Staff demand to 130 and moves one port in temporary files.
3. The checker compares code/actual/*.txt against the plan, inventory and settings. Expect 7/7 devices to pass, followed by 7/7 deliberate errors detected by the test script. The errors are simulated in memory. Restore the sample inputs before running the tests if you experimented with different values.

## Rebuild a test copy

Open campus_test.pkt and use File > Save As to work on a new file. On each device, decline the initial configuration dialog if it appears and start at the normal CLI prompt. Paste the corresponding file from code/generated/ in this order.

1. Access-A, Access-B, Core-A and Core-B.
2. R1, R2 and ISP.
3. Configure the servers, access point and clients through the GUI using service_settings.txt. For a wired routing test, enable DHCP on Staff-PC, Student-PC and Lab-PC. Set External-Server to 198.51.100.2/24 with gateway 198.51.100.1 and enable HTTP. For full service testing, configure the campus server and wireless settings too. Use the group's lab-only credentials.

Check the console for rejected commands. On each core switch, use `show vlan brief` and `show interfaces trunk`. Both links should forward VLANs 10,20 in A and 30,40,50 in B. On R1 and R2, use `show ip ospf neighbor` and `show ip route`. Expect FULL and an OSPF default route via 172.16.3.225 on R2.

## Check current settings

The checker reads files, not a running Packet Tracer session. To check a new topology, use a separate project copy. Export `show running-config` from all seven devices into code/actual/ using the device names as filenames, for example R1.txt. Copy through the final end line without pagination markers. Keep generated commands separate from exports. Rerun the checker. Verify switch VLAN names and forwarding in Packet Tracer because the running configuration alone may omit the VLAN database.

## Troubleshooting

- If a ping fails, confirm the current destination using ipconfig. Staff is in 172.16.3.128/26. The test address 172.17.3.130 is outside this campus.
- A student ping to Staff or the campus server should fail. Use a browser and the mail client to test the permitted services.
- Generate external traffic first, then check `show ip nat translations` on R1 before entries expire.
- If the planner changes the network after a host count edit, regenerate the device files and update any static client addresses. The existing exports still describe the previous network.
