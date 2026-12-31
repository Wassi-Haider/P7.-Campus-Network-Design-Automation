# P7 Campus Network Design and Automation

Beaconhouse National University, CSC-332 Computer Networks, Fall 2026

| Student | Roll number | Responsibility |
|---|---|---|
| Wassi Haider | F2024-0281 | Campus design, Cisco configuration, Python automation, checker and campus tests |
| Asma Qavi | F2024-0018 | Campus acceptance, live measurements, captures, simulation walkthrough and report integration |

## Start here

Open [campus.pkt](code/campus/campus.pkt) in Cisco Packet Tracer for the main campus demo. It contains the two buildings, five VLANs, campus services, Wi-Fi, student access policy and simulated ISP. The Python programs calculate subnet sizes, generate device commands and check saved configurations.

- [Run instructions](code/README.md) cover all three Packet Tracer files, the Python commands and expected results.
- [Campus test log](report/Campus_Test_Log.csv) links the results to screenshots and lists checks still to document.
- [Editable campus report](report/P7_Campus_Report.docx) contains the simulated campus sections for the group report.
- [Handover](HANDOVER.md) gives the acceptance procedure and the remaining live-lab work.

The campus simulation uses 172.16.0.0/20. The live reachability and latency experiment is a separate part of the project under code/probe/. Packet Tracer ping times are not live measurements.
