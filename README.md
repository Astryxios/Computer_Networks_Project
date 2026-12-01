# CloudLab shared canvas
Upload the extracted canvas_project folder from PowerShell:
scp -P 25674 -r .\canvas_project TDavis@pc606.emulab.net:~/
SSH in three separate windows:
ssh -p 25674 TDavis@pc606.emulab.net
cd ~/canvas_project
Host: python3 canvas.py host
Each client: python3 canvas.py client --host 127.0.0.1
Use WASD, 1–8, space, q. Enlarge terminal for three or more peers. Restart all processes with TRANSPORT_LOSS=0.1 before each python command to demonstrate loss. Optional TRANSPORT_DELAY=17.5 at both sides adds 35 ms RTT. Run TRANSPORT_LOSS=0 python3 conformance.py, then repeat with 0.1 and 0.2. Case 8 requires a different cluster with python3 conformance.py --echo and local python3 conformance.py --remote REMOTE_HOSTNAME (same loss on both). For stub comparison: cp canvas.py stub/ then cd stub and run the same host/client commands from that directory. Stop reliable host first. SSH forwarded port 25674 is not the application UDP port 42000. Never use netem. If needed type reset or stty sane. Save files before CloudLab expires.
