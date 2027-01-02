# Campus handover from Wassi Haider to Asma Qavi

Repository [Wassi-Haider/P7.-Campus-Network-Design-Automation](https://github.com/Wassi-Haider/P7.-Campus-Network-Design-Automation)

## What is ready

Start with code/campus/campus.pkt for the full campus. The generated topology, clean starting file and Python run order are explained in [code/README.md](code/README.md). Wassi applied the generated Cisco commands in a separate copy. Staff and Lab could reach each other. R1 blocked the Student-to-Staff ping and allowed external access. See [the test log](report/Campus_Test_Log.csv) for evidence and scope.

The last verified checker commit before adding these documents was 3b7b48c8b7f52d03e957c1e774e7e3dcbd0895dc. The handover revision is the later commit containing this file, report and topology evidence. Wassi should share the result of `git rev-parse HEAD` after pushing. Asma should record that hash below before her first change.

## Acceptance checks for Asma

1. Clone the repository into a fresh directory. Compare `git rev-parse HEAD` with Wassi's shared hash. If different, check out the shared commit in a new branch before testing.
2. Run the six commands in code/README.md. Verify four planner checks, four generator checks, 7/7 devices and 7/7 deliberate errors. Use `git diff -- code/automation/plan.csv code/generated` to check reproducibility.
3. Open campus.pkt. On Student-PC, run `ipconfig /release` and `ipconfig /renew`. Check for a 172.16.0.0/23 address, gateway 172.16.0.1 and DNS 172.16.3.194.
4. From Student-PC, open http://www.campus.test and verify that a ping to the current Staff-PC address fails. Check R1's `show access-lists` counters.
5. From Lab-PC, open http://198.51.100.2 and confirm the external web page loads. Save evidence for each check. Commit the acceptance record and any differences before starting the live lab.

## Acceptance record

- Handover commit received from Wassi — 2f9dc7f08723622e687dada0f3f77b3bb892c87e
- Verified by and date — Asma Qavi, 1 January 2027
- Packet Tracer version on Wassi's PC — 9.0.1
- Python version on Wassi's PC — 3.14.4
- Python version on Asma's PC — 3.15.2
- Checks passed out of five — 5/5


### Verification Results

| Test | Result |
|------|--------|
| VLSM Planner | 4/4 Passed |
| Configuration Generator | 4/4 Passed |
| Configuration Checker | 7/7 Passed |
| Intentional Error Detection | 7/7 Passed |
| DHCP Assignment | Passed |
| DNS and Web Access | Passed |
| Student-to-Staff Restriction | Passed |
| ACL Counter Verification | Passed |
| External Web Access | Passed |

- Differences — No differences found in regenerated files.
- Issues encountered — None during acceptance testing.
- Evidence — Screenshot filenames to be added.
- Next action — Implement TCP client-server measurement tool.

## Items to confirm together

- The current five VLAN demands and the two transit endpoints come from the sample plan. Confirm the host counts with the instructor. If changed, regenerate, apply and retest.
- Confirm the limited DNS, HTTP, SMTP and POP3 exceptions for students on 172.16.3.194. The current policy denies other student traffic to Staff and Servers.
- Complete the open evidence rows in report/Campus_Test_Log.csv. Test both mail directions using the lab accounts. Store any remaining captures under screenshots/. Do not use personal passwords.
- Keep figures and references numbered when merging report/P7_Campus_Report.docx. Add the course textbook and other sources used for the full report. Complete the remaining required sections, including the coverage matrix and actual contributions.

## Next implementation owner

Asma starts in code/probe/ after acceptance. Keep the live three-host network separate from the simulated 172.16.0.0/20 campus. Confirm section and group numbers for the live subnet. Implement and test the client, server and message protocol, complete the two-machine demonstration, then collect Wireshark evidence and run the performance experiments. The second extension is a Packet Tracer walkthrough of a permitted web request and a blocked staff request. Both members review the final report, prepare for the demo and complete their individual evaluations.
