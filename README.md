# NATSim — Network Address Translation Simulator

NATSim is an interactive Streamlit application that demonstrates how Network Address Translation (NAT) works. It simulates packet movement from private hosts through a NAT router to a public network and provides packet inspection, translation tables, analytics, and fault simulation.

## Features

- **Static NAT:** one-to-one private-to-public IP address mapping.
- **Dynamic NAT:** allocation and reuse of public IP addresses from a configured pool.
- **PAT (NAT Overload):** multiple private TCP/UDP flows share a public IP through unique public ports.
- **Network topology:** visual representation of four private hosts, a NAT router, the Internet, and a web server.
- **Packet simulator:** configure the source device, source port, protocol, NAT type, and fault-detection mode.
- **Packet inspector:** inspect original and translated endpoints, packet status, diagnosis, and packet journey.
- **NAT translation table:** view active mappings and PAT resource usage.
- **Analytics:** distinguish NAT-translated packets from packets delivered successfully, and review dropped packets and traffic distributions.
- **Fault simulation and detection:** demonstrate invalid sources, NAT mapping failures, port exhaustion, Dynamic NAT pool exhaustion, packet loss, link failure, and unreachable destinations.
- **Automated tests:** core NAT, fault-handling, packet-analysis, and statistics modules are covered by pytest.

## Tech Stack

- Python
- Streamlit
- NetworkX
- Plotly
- Pytest

## Project Structure

```text
NATSim/
├── app.py
├── requirements.txt
├── pytest.ini
├── README.md
├── src/
│   ├── __init__.py
│   ├── nat_engine.py
│   ├── network_fault.py
│   ├── fault_detector.py
│   ├── packet_analyzer.py
│   └── packet_statistics.py
└── tests/
    ├── test_nat_engine.py
    ├── test_network_fault.py
    ├── test_fault_detector.py
    ├── test_fault_detection_extended.py
    ├── test_packet_analyzer.py
    └── test_packet_statistics.py
```

## Setup and Run

Python 3.10 or newer is recommended.

1. Clone the repository:

   ```bash
   git clone https://github.com/varun99638/NATSim.git
   cd NATSim
   ```

2. Create and activate a virtual environment (recommended):

   **Windows PowerShell**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   streamlit run app.py
   ```

   Streamlit will print the local URL to open in your browser (usually `http://localhost:8501`).

## Run Tests

From the project root:

```bash
python -m pytest -v
```

The current project test suite contains **60 tests**. All 60 passed in the final verification run.

## How to Explore

1. Open **Packet Simulator**.
2. Select a source device, protocol, and NAT type.
3. Choose Automatic Detection or Manual Simulation.
4. Send a packet and observe the live network flow.
5. Open **Packet Inspector** to examine the packet transformation, diagnosis, and journey.
6. Open **NAT Table** to inspect active translations and PAT capacity.
7. Open **Analytics** to compare NAT translation outcomes with end-to-end delivery outcomes.

## Notes

- PAT supports TCP and UDP. Static NAT and Dynamic NAT can also demonstrate ICMP translation.
- The public IP ranges used by this educational simulator are documentation/example addresses; they are not intended as real Internet-routable configuration.
- NATSim is a learning and demonstration simulator, not a production network gateway.
