import time

import streamlit as st
import networkx as nx
import plotly.graph_objects as go

from src.nat_engine import NATEngine
from src.packet_analyzer import PacketAnalyzer
from src.packet_statistics import PacketStatistics
from src.network_fault import NetworkFaultSimulator
from src.fault_detector import FaultDetector


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="NATSim | NAT & Packet Flow Simulator",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# DESIGN SYSTEM
# =========================================================

st.markdown(
    """
    <style>
        .stApp { background: #0b1120; color: #e5e7eb; }
        .block-container { padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1450px; }
        [data-testid="stSidebar"] { background: #0f172a; border-right: 1px solid #1e293b; }
        .hero { background: linear-gradient(135deg,#111827,#0f172a); border:1px solid #243044; border-radius:18px; padding:26px 30px; margin-bottom:22px; }
        .hero h1 { margin:0; color:#f8fafc; font-size:2.35rem; }
        .hero p { margin:8px 0 0; color:#94a3b8; font-size:1rem; }
        .card { background:#111827; border:1px solid #1f2937; border-radius:14px; padding:18px; margin-bottom:16px; }
        .card-title { color:#f8fafc; font-size:1.05rem; font-weight:700; margin-bottom:8px; }
        .muted { color:#94a3b8; font-size:.9rem; }
        .flow-box { background:#0f172a; border:1px solid #334155; border-radius:14px; padding:18px; text-align:center; }
        .flow-label { color:#94a3b8; font-size:.8rem; text-transform:uppercase; letter-spacing:.08em; }
        .flow-value { color:#f8fafc; font-size:1.15rem; font-weight:700; margin-top:8px; word-break:break-word; }
        .status-ok { background:#052e16; border:1px solid #166534; color:#bbf7d0; border-radius:10px; padding:10px 14px; margin:8px 0 14px; }
        .status-warn { background:#451a03; border:1px solid #92400e; color:#fed7aa; border-radius:10px; padding:10px 14px; margin:8px 0 14px; }
        .status-error { background:#450a0a; border:1px solid #991b1b; color:#fecaca; border-radius:10px; padding:10px 14px; margin:8px 0 14px; }
        .trace-line { padding:7px 10px; border-left:3px solid #334155; margin:4px 0; background:#0f172a; border-radius:0 8px 8px 0; }
        .small-badge { display:inline-block; padding:4px 9px; border-radius:999px; background:#1e293b; color:#cbd5e1; font-size:.75rem; margin-right:5px; }
        h1,h2,h3 { color:#f8fafc; }
        .journey-step { background:#111827; border:1px solid #243044; border-radius:14px; padding:16px; min-height:118px; }
        .journey-step.active { border-color:#2563eb; box-shadow:0 0 0 1px #2563eb inset; }
        .journey-step.success { border-color:#166534; background:#052e16; }
        .journey-step.failed { border-color:#991b1b; background:#450a0a; }
        .journey-number { color:#60a5fa; font-size:.75rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
        .journey-title { color:#f8fafc; font-size:1rem; font-weight:700; margin-top:5px; }
        .journey-detail { color:#94a3b8; font-size:.82rem; margin-top:6px; line-height:1.45; }
        .method-card { background:#111827; border:1px solid #243044; border-radius:16px; padding:20px; min-height:190px; }
        .method-name { color:#f8fafc; font-size:1.2rem; font-weight:750; }
        .method-tag { display:inline-block; margin-top:7px; padding:4px 9px; border-radius:999px; background:#1e293b; color:#cbd5e1; font-size:.72rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# SIMULATION CONFIGURATION
# =========================================================

PAT_CAPACITY = 8

DEVICES = {
    "PC-1": {"ip": "192.168.1.10", "port": 52341},
    "PC-2": {"ip": "192.168.1.11", "port": 52342},
    "PC-3": {"ip": "192.168.1.12", "port": 52343},
    "PC-4": {"ip": "192.168.1.13", "port": 52344},
}

STATIC_MAPPINGS = {
    "192.168.1.10": "203.0.113.20",
    "192.168.1.11": "203.0.113.21",
    "192.168.1.12": "203.0.113.22",
    "192.168.1.13": "203.0.113.23",
}


def create_nat_engine():
    engine = NATEngine(pat_port_limit=PAT_CAPACITY)
    for private_ip, public_ip in STATIC_MAPPINGS.items():
        engine.add_static_mapping(private_ip, public_ip)
    return engine


# =========================================================
# SESSION STATE
# =========================================================

DEFAULT_STATE = {
    "nat_engine": create_nat_engine,
    "packet_analyzer": PacketAnalyzer,
    "packet_statistics": PacketStatistics,
    "network_fault": NetworkFaultSimulator,
    "fault_detector": FaultDetector,
    "packets_sent": 0,
    "packets_dropped": 0,
    "packet_history": [],
    "last_packet": None,
    "analyzed_packets": {},
    "statistics_snapshot": None,
    "statistics_packet_count": -1,
    "network_state": {
        "internet_link_up": True,
        "web_server_up": True,
    },
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value() if callable(value) else value

if not hasattr(st.session_state.nat_engine, "pat_port_limit"):
    st.session_state.nat_engine = create_nat_engine()

nat_engine = st.session_state.nat_engine
packet_analyzer = st.session_state.packet_analyzer
packet_statistics = st.session_state.packet_statistics
network_fault = st.session_state.network_fault
fault_detector = st.session_state.fault_detector


# =========================================================
# HELPERS
# =========================================================

def reset_simulation():
    st.session_state.nat_engine = create_nat_engine()
    st.session_state.packet_analyzer = PacketAnalyzer()
    st.session_state.packet_statistics = PacketStatistics()
    st.session_state.network_fault = NetworkFaultSimulator()
    st.session_state.fault_detector = FaultDetector()
    st.session_state.packets_sent = 0
    st.session_state.packets_dropped = 0
    st.session_state.packet_history = []
    st.session_state.last_packet = None
    st.session_state.analyzed_packets = {}
    st.session_state.statistics_snapshot = None
    st.session_state.statistics_packet_count = -1
    st.session_state.network_state = {
        "internet_link_up": True,
        "web_server_up": True,
    }


def create_topology():
    graph = nx.DiGraph()
    graph.add_nodes_from([
        *DEVICES.keys(), "NAT Router", "Internet", "Web Server"
    ])
    graph.add_edges_from([
        *((device_name, "NAT Router") for device_name in DEVICES),
        ("NAT Router", "Internet"),
        ("Internet", "Web Server"),
    ])
    return graph


def topology_positions():
    return {
        "PC-1": (0, 3),
        "PC-2": (0, 2),
        "PC-3": (0, 1),
        "PC-4": (0, 0),
        "NAT Router": (2.2, 1.5),
        "Internet": (4.4, 1.5),
        "Web Server": (6.6, 1.5),
    }


def topology_figure(packet_position=None, packet_label="", packet_status=""):
    positions = topology_positions()
    graph = create_topology()
    network_state = st.session_state.network_state

    # Draw each edge as its own trace so Plotly can apply the correct
    # state-dependent color to that individual connection.
    edge_traces = []
    for source, target in graph.edges():
        x0, y0 = positions[source]
        x1, y1 = positions[target]

        link_is_down = (
            source == "NAT Router"
            and target == "Internet"
            and not network_state["internet_link_up"]
        )
        server_is_down = (
            source == "Internet"
            and target == "Web Server"
            and not network_state["web_server_up"]
        )

        edge_color = "#ef4444" if (link_is_down or server_is_down) else "#475569"
        edge_traces.append(
            go.Scatter(
                x=[x0, x1],
                y=[y0, y1],
                mode="lines",
                line=dict(width=4, color=edge_color),
                hoverinfo="none",
                showlegend=False,
            )
        )

    node_x, node_y, node_text, node_colors = [], [], [], []
    for node in graph.nodes():
        x, y = positions[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(node)

        if node == "Internet" and not network_state["internet_link_up"]:
            node_colors.append("#f59e0b")
        elif node == "Web Server" and not network_state["web_server_up"]:
            node_colors.append("#dc2626")
        else:
            node_colors.append("#2563eb")

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_text,
        textposition="bottom center",
        marker=dict(size=40, color=node_colors, line=dict(width=2, color="#bfdbfe")),
        hoverinfo="text",
        showlegend=False,
    )

    traces = edge_traces + [node_trace]

    if packet_position:
        px, py = packet_position
        packet_color = "#22c55e" if packet_status == "TRANSLATED" else "#ef4444"
        packet_trace = go.Scatter(
            x=[px],
            y=[py],
            mode="markers+text",
            text=[packet_label],
            textposition="top center",
            marker=dict(size=18, color=packet_color, line=dict(width=2, color="#f8fafc")),
            hoverinfo="none",
            showlegend=False,
        )
        traces.append(packet_trace)

    figure = go.Figure(data=traces)
    figure.update_layout(
        height=440,
        paper_bgcolor="#0b1120",
        plot_bgcolor="#0b1120",
        showlegend=False,
        xaxis=dict(visible=False, range=[-0.7, 7.3]),
        yaxis=dict(visible=False, range=[-0.7, 3.7]),
        margin=dict(l=20, r=20, t=25, b=20),
    )
    return figure


def packet_journey_steps(packet):
    source = packet.get("source", "PC-1")
    private = packet.get("private") or "N/A"
    public = packet.get("public") or "N/A"
    status = packet.get("status")
    fault = packet.get("fault_type", FaultDetector.FAULT_NONE)
    reason = packet.get("drop_reason", "")

    if status == "TRANSLATED":
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Translation", f"{private} → {public}"),
            ("3", "Public Network", "Internet", "Packet forwarded"),
            ("4", "Destination", "Web Server", "Packet delivered successfully"),
        ]

    if fault == FaultDetector.FAULT_INVALID_SOURCE:
        return [
            ("1", "Packet Created", source, f"Source: {private or 'Unconfigured'}"),
            ("2", "Source Validation", "Rejected", reason or "Source device is not configured"),
            ("3", "NAT Router", "Not reached", "Packet was rejected before NAT processing"),
            ("4", "Destination", "Not reached", "Packet never entered the public network"),
        ]

    if fault == FaultDetector.FAULT_NAT_MAPPING:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Mapping failed", reason or "NAT mapping is unavailable"),
            ("3", "Packet Stopped", "NAT Mapping Failure", "No successful translation was created"),
            ("4", "Destination", "Not reached", "Packet never entered the public network"),
        ]

    if fault == NetworkFaultSimulator.FAULT_PACKET_LOSS:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Translated", f"{private} → {public}"),
            ("3", "Public Network", "Packet lost", reason or "Packet was dropped during transit"),
            ("4", "Destination", "Not reached", "Packet was lost before reaching the Web Server"),
        ]

    if fault == FaultDetector.FAULT_DYNAMIC_POOL_EXHAUSTION:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Dynamic NAT allocation", "No public IP available in the pool"),
            ("3", "Packet Stopped", "Dynamic NAT Pool Exhaustion", reason),
            ("4", "Destination", "Not reached", "Packet never entered the public network"),
        ]

    if fault == FaultDetector.FAULT_PORT_EXHAUSTION:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "PAT allocation", "No mapping slot available"),
            ("3", "Packet Stopped", "Port Exhaustion", reason),
            ("4", "Destination", "Not reached", "Packet never entered the public network"),
        ]

    if fault == FaultDetector.FAULT_LINK_FAILURE:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Translated", f"{private} → {public}"),
            ("3", "Network Link", "Link Down", reason),
            ("4", "Destination", "Not reached", "Packet stopped before Internet"),
        ]

    if fault == FaultDetector.FAULT_DESTINATION_UNREACHABLE:
        return [
            ("1", "Packet Created", source, f"Source: {private}"),
            ("2", "NAT Router", "Translated", f"{private} → {public}"),
            ("3", "Public Network", "Internet", "Packet forwarded"),
            ("4", "Destination", "Unavailable", reason),
        ]

    return [
        ("1", "Packet Created", source, f"Source: {private}"),
        ("2", "NAT Processing", "Failed", reason or "Translation could not be completed"),
        ("3", "Packet Stopped", fault, "Packet was not delivered"),
        ("4", "Destination", "Not reached", "Packet stopped before successful delivery"),
    ]


def render_packet_journey(packet, replay=False):
    steps = packet_journey_steps(packet)
    st.markdown("### Packet Journey")
    st.caption("A packet-specific journey, not the static network topology. Replay shows the packet moving through each stage.")

    if replay:
        journey_placeholder = st.empty()
        positions = topology_positions()
        source_pos = positions.get(packet.get("source", "PC-1"), positions["PC-1"])
        nat_pos = positions["NAT Router"]
        internet_pos = positions["Internet"]
        server_pos = positions["Web Server"]
        status = packet.get("status", "DROPPED")

        if status == "TRANSLATED":
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "● Reached NAT Router"),
                (internet_pos, "● Forwarded to Internet"),
                (server_pos, "● Delivered to Web Server"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_INVALID_SOURCE:
            replay_steps = [
                (source_pos, "● Packet created"),
                (source_pos, "✕ Source validation rejected packet"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_NAT_MAPPING:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "✕ NAT mapping failed"),
            ]
        elif packet.get("fault_type") == NetworkFaultSimulator.FAULT_PACKET_LOSS:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "● NAT translated"),
                (internet_pos, "✕ Packet lost in transit"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_DYNAMIC_POOL_EXHAUSTION:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "✕ Dynamic NAT public IP pool exhausted"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_PORT_EXHAUSTION:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "✕ PAT allocation failed"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_LINK_FAILURE:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "● NAT translated"),
                ((3.3, 1.5), "✕ Link unavailable"),
            ]
        elif packet.get("fault_type") == FaultDetector.FAULT_DESTINATION_UNREACHABLE:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "● NAT translated"),
                (internet_pos, "● Internet"),
                (server_pos, "✕ Destination unavailable"),
            ]
        else:
            replay_steps = [
                (source_pos, "● Packet created"),
                (nat_pos, "✕ Processing failed"),
            ]

        for position, label in replay_steps:
            journey_placeholder.plotly_chart(
                topology_figure(position, label, status),
                width="stretch",
                config={"displayModeBar": False},
            )
            time.sleep(0.65)

    cols = st.columns(4, gap="medium")
    for index, (number, title, value, detail) in enumerate(steps):
        with cols[index]:
            if packet.get("status") == "TRANSLATED":
                css_class = "journey-step success"
            elif index >= 2 or (index == 1 and packet.get("status") == "DROPPED"):
                css_class = "journey-step failed"
            else:
                css_class = "journey-step active"
            st.markdown(
                f'<div class="{css_class}"><div class="journey-number">Step {number}</div>'
                f'<div class="journey-title">{title}</div><div class="journey-detail"><b>{value}</b><br>{detail}</div></div>',
                unsafe_allow_html=True,
            )


def metric_card(title, value):
    st.markdown(
        f'<div class="card"><div class="muted">{title}</div><div style="font-size:1.8rem;font-weight:750;color:#f8fafc;margin-top:5px;">{value}</div></div>',
        unsafe_allow_html=True,
    )


def flow_box(label, value):
    st.markdown(
        f'<div class="flow-box"><div class="flow-label">{label}</div><div class="flow-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def get_pat_usage():
    return nat_engine.get_pat_usage()


def render_pat_status(compact=False):
    usage = get_pat_usage()
    active = usage["active_mappings"]
    capacity = usage["capacity"]
    available = usage["available"]
    utilization = usage["utilization"]

    if utilization >= 100:
        st.markdown(
            '<div class="status-error"><b>PAT Resource Status</b><br>PAT capacity reached. A new unique flow will be rejected.</div>',
            unsafe_allow_html=True,
        )
    elif utilization >= 75:
        st.markdown(
            '<div class="status-warn"><b>PAT Resource Status</b><br>PAT resources are nearly full. New unique flows have limited capacity.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="status-ok"><b>PAT Resource Status</b><br>PAT resources are available.</div>',
            unsafe_allow_html=True,
        )

    c1, c2, c3 = st.columns(3)
    with c1: st.metric("Active", active)
    with c2: st.metric("Capacity", capacity)
    with c3: st.metric("Available", available)
    st.caption(f"PAT utilization: {utilization:.1f}%")
    st.progress(min(utilization / 100, 1.0))


def network_condition():
    if not st.session_state.network_state["internet_link_up"]:
        return "link"
    if not st.session_state.network_state["web_server_up"]:
        return "destination"
    return None


def make_dropped_packet(packet_number, source_device, protocol, nat_type, private_endpoint, fault_type, reason, detection_mode, public_endpoint=""):
    packet = {
        "id": packet_number,
        "source": source_device,
        "protocol": protocol,
        "nat_type": nat_type,
        "private": private_endpoint,
        "public": public_endpoint,
        "status": "DROPPED",
        "fault_type": fault_type,
        "drop_reason": reason,
        "detection_mode": detection_mode,
    }
    st.session_state.packets_dropped += 1
    st.session_state.packet_history.append(packet)
    st.session_state.last_packet = packet
    return packet


def process_packet(source_device, source_port, protocol, nat_type, detection_mode, fault_type):
    packet_number = len(st.session_state.packet_history) + 1
    device = DEVICES.get(source_device)
    private_ip = device["ip"] if device else ""
    private_endpoint = f"{private_ip}:{source_port}" if private_ip else ""

    # Validate the source before any NAT processing in both modes.
    if detection_mode == "Automatic Detection":
        source_result = fault_detector.detect(source_device, DEVICES)
        if source_result["fault_detected"]:
            return make_dropped_packet(
                packet_number, source_device, protocol, nat_type,
                private_endpoint, source_result["fault_type"],
                source_result["reason"], detection_mode,
            )
    elif fault_type == NetworkFaultSimulator.FAULT_INVALID_SOURCE:
        result = network_fault.evaluate(fault_type, stage="pre_nat")
        return make_dropped_packet(
            packet_number, source_device, protocol, nat_type,
            private_endpoint, result["fault_type"], result["reason"],
            detection_mode,
        )

    # NAT-specific failures occur at the NAT router, before a mapping is
    # created. Manual mode injects these failures at the same processing stage.
    if detection_mode == "Manual Simulation" and fault_type in {
        NetworkFaultSimulator.FAULT_NAT_MAPPING,
        NetworkFaultSimulator.FAULT_PORT_EXHAUSTION,
    }:
        result = network_fault.evaluate(fault_type, stage="pre_nat")
        return make_dropped_packet(
            packet_number, source_device, protocol, nat_type,
            private_endpoint, result["fault_type"], result["reason"],
            detection_mode,
        )

    try:
        if nat_type == "PAT":
            mapping = nat_engine.pat_translate(private_ip, source_port, protocol)
            private_endpoint = f"{private_ip}:{source_port}"
            public_endpoint = f"{mapping.public_ip}:{mapping.public_port}"
        elif nat_type == "Static NAT":
            mapping = nat_engine.static_translate(private_ip)
            private_endpoint = private_ip
            public_endpoint = mapping.public_ip
        else:
            mapping = nat_engine.dynamic_translate(private_ip)
            private_endpoint = private_ip
            public_endpoint = mapping.public_ip

        packet = {
            "id": packet_number,
            "source": source_device,
            "protocol": protocol,
            "nat_type": mapping.nat_type,
            "private": private_endpoint,
            "public": public_endpoint,
            "status": "TRANSLATED",
            "fault_type": FaultDetector.FAULT_NONE,
            "drop_reason": "",
            "detection_mode": detection_mode,
        }

        # Count successful NAT translations even if a later network hop drops
        # the packet. This distinguishes translation success from delivery.
        st.session_state.packets_sent += 1

        # Network delivery faults occur after NAT translation in both modes.
        if detection_mode == "Automatic Detection":
            condition = network_condition()
            if condition:
                result = fault_detector.detect(
                    source_device, DEVICES, network_condition=condition
                )
                return make_dropped_packet(
                    packet_number, source_device, protocol, nat_type,
                    private_endpoint, result["fault_type"], result["reason"],
                    detection_mode, public_endpoint=public_endpoint,
                )
        else:
            post_nat_faults = {
                NetworkFaultSimulator.FAULT_PACKET_LOSS,
                NetworkFaultSimulator.FAULT_LINK_FAILURE,
                NetworkFaultSimulator.FAULT_DESTINATION_UNREACHABLE,
            }
            if fault_type in post_nat_faults:
                result = network_fault.evaluate(fault_type, stage="post_nat")
                return make_dropped_packet(
                    packet_number, source_device, protocol, nat_type,
                    private_endpoint, result["fault_type"], result["reason"],
                    detection_mode, public_endpoint=public_endpoint,
                )

    except Exception as error:
        if detection_mode == "Automatic Detection":
            result = fault_detector.detect(
                source_device, DEVICES, translation_error=error
            )
            fault_type_detected = result["fault_type"]
            drop_reason = result["reason"]
        else:
            fault_type_detected = FaultDetector.FAULT_NAT_TRANSLATION
            drop_reason = str(error)

        return make_dropped_packet(
            packet_number, source_device, protocol, nat_type,
            private_endpoint, fault_type_detected, drop_reason,
            detection_mode,
        )

    st.session_state.packet_history.append(packet)
    st.session_state.last_packet = packet
    return packet


def animate_packet(packet, placeholder=None):
    if placeholder is None:
        placeholder = st.empty()
    positions = topology_positions()
    source = packet.get("source", "PC-1")
    source_pos = positions.get(source, positions["PC-1"])
    nat_pos = positions["NAT Router"]
    internet_pos = positions["Internet"]
    server_pos = positions["Web Server"]
    status = packet["status"]

    if status == "TRANSLATED":
        steps = [
            (source_pos, f'{source} • created'),
            ((source_pos[0] + 1.1, source_pos[1]), "→ NAT Router"),
            (nat_pos, "NAT • translating"),
            ((3.3, 1.5), "→ Internet"),
            (internet_pos, "Internet"),
            ((5.5, 1.5), "→ Web Server"),
            (server_pos, "✓ delivered"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_INVALID_SOURCE:
        steps = [
            (source_pos, f'{source} • created'),
            (source_pos, "✕ source validation rejected"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_NAT_MAPPING:
        steps = [
            (source_pos, f'{source} • created'),
            ((source_pos[0] + 1.1, source_pos[1]), "→ NAT Router"),
            (nat_pos, "✕ NAT mapping failed"),
        ]
    elif packet.get("fault_type") == NetworkFaultSimulator.FAULT_PACKET_LOSS:
        steps = [
            (source_pos, f'{source} • created'),
            (nat_pos, "● NAT translated"),
            (internet_pos, "✕ packet lost in transit"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_DYNAMIC_POOL_EXHAUSTION:
        steps = [
            (source_pos, f'{source} • created'),
            ((source_pos[0] + 1.1, source_pos[1]), "→ NAT Router"),
            (nat_pos, "NAT • Dynamic NAT pool exhausted"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_PORT_EXHAUSTION:
        steps = [
            (source_pos, f'{source} • created'),
            ((source_pos[0] + 1.1, source_pos[1]), "→ NAT Router"),
            (nat_pos, "NAT • PAT allocation failed"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_LINK_FAILURE:
        steps = [
            (source_pos, f'{source} • created'),
            (nat_pos, "NAT • translated"),
            ((3.3, 1.5), "✕ link down"),
        ]
    elif packet.get("fault_type") == FaultDetector.FAULT_DESTINATION_UNREACHABLE:
        steps = [
            (source_pos, f'{source} • created'),
            (nat_pos, "NAT • translated"),
            (internet_pos, "Internet"),
            ((5.5, 1.5), "✕ destination unavailable"),
        ]
    else:
        steps = [
            (source_pos, f'{source} • created'),
            (nat_pos, "NAT processing"),
        ]

    for position, label in steps:
        placeholder.plotly_chart(
            topology_figure(position, label, status),
            width="stretch",
            config={"displayModeBar": False},
        )
        time.sleep(0.45)


def get_packet_analysis(packet):
    packet_id = packet.get("id")
    if packet_id not in st.session_state.analyzed_packets:
        st.session_state.analyzed_packets[packet_id] = packet_analyzer.analyze(packet)
    return st.session_state.analyzed_packets[packet_id]


def get_packet_statistics():
    packets = st.session_state.packet_history
    count = len(packets)
    if st.session_state.statistics_snapshot is None or st.session_state.statistics_packet_count != count:
        st.session_state.statistics_snapshot = packet_statistics.analyze(packets) if packets else packet_statistics.get_empty_summary()
        st.session_state.statistics_packet_count = count
    return st.session_state.statistics_snapshot


def render_live_trace(packet):
    st.markdown("### Live Packet Trace")
    events = [
        f'Packet #{packet["id"]} created at {packet["private"] or packet["source"]}.',
        f'Protocol: {packet["protocol"]} • NAT Type: {packet["nat_type"]}.',
    ]
    if packet["status"] == "TRANSLATED":
        events.extend([
            f'✓ Translation completed: {packet["private"]} → {packet["public"]}.',
            "✓ Packet forwarded through the public network.",
            "✓ Destination reached successfully.",
        ])
    else:
        events.extend([
            f'✕ {packet.get("drop_reason", "Packet dropped.")}',
            f'⚠ Automatic diagnosis: {packet.get("fault_type", "Unknown")}.',
            "✕ Packet stopped before successful delivery.",
        ])
    for event in events:
        st.markdown(f'<div class="trace-line">{event}</div>', unsafe_allow_html=True)


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("🌐 NATSim")
st.sidebar.caption("Interactive NAT & Packet Flow Simulator")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Network Topology", "Packet Simulator", "Packet Inspector", "NAT Table", "Analytics"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Simulation Status")
usage = get_pat_usage()
st.sidebar.metric("PAT Usage", f'{usage["active_mappings"]} / {usage["capacity"]}')
st.sidebar.metric("Packets", len(st.session_state.packet_history))

if st.sidebar.button("↻ Reset Simulation", width="stretch"):
    reset_simulation()
    st.rerun()

st.sidebar.caption("Tip: change the source port to create a new PAT flow. Reusing the same IP + port + protocol reuses the existing mapping.")


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":
    st.markdown(
        '<div class="hero"><h1>🌐 NATSim</h1><p>Understand Network Address Translation through an interactive simulation of Static NAT, Dynamic NAT and PAT.</p></div>',
        unsafe_allow_html=True,
    )

    st.markdown("### NAT Methods at a Glance")
    m1, m2, m3 = st.columns(3, gap="medium")
    with m1:
        st.markdown('<div class="method-card"><div class="method-name">Static NAT</div><span class="method-tag">One-to-One</span><p class="muted">A private address is permanently mapped to a specific public address.</p><b>192.168.1.10 → 203.0.113.20</b></div>', unsafe_allow_html=True)
    with m2:
        st.markdown('<div class="method-card"><div class="method-name">Dynamic NAT</div><span class="method-tag">Address Pool</span><p class="muted">Private hosts receive an available public address from a configured pool.</p><b>192.168.1.10 → 203.0.113.10</b></div>', unsafe_allow_html=True)
    with m3:
        st.markdown('<div class="method-card"><div class="method-name">PAT</div><span class="method-tag">Port Address Translation</span><p class="muted">Multiple private flows share one public IP by using different source ports.</p><b>192.168.1.10:52341 → 203.0.113.5:40000</b></div>', unsafe_allow_html=True)

    st.markdown("### How NATSim Demonstrates NAT")
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    for col, number, title, detail in [
        (s1, "01", "Create", "Configure a source device, protocol, port and NAT type."),
        (s2, "02", "Translate", "The NAT engine creates or reuses the required mapping."),
        (s3, "03", "Forward", "The packet moves through the NAT router and public network."),
        (s4, "04", "Diagnose", "Failures are detected and classified automatically."),
    ]:
        with col:
            st.markdown(f'<div class="card"><div class="journey-number">{number}</div><div class="card-title">{title}</div><p class="muted">{detail}</p></div>', unsafe_allow_html=True)

    st.markdown("### PAT Translation Example")
    f1, f2, f3 = st.columns([2, 1, 2])
    with f1: flow_box("Private Flow", "192.168.1.10:52341")
    with f2: st.markdown("<div style='text-align:center;font-size:2rem;margin-top:25px;'>→</div>", unsafe_allow_html=True)
    with f3: flow_box("Public Flow", "203.0.113.5:40000")
    st.caption("Change the source port in Packet Simulator to create another PAT flow while keeping the same public IP.")

    st.markdown("### Start the Simulation")
    q1, q2 = st.columns(2)
    with q1:
        st.markdown('<div class="card"><div class="card-title">🖧 Network Topology</div><p class="muted">View the simulated PCs, NAT router, Internet and Web Server. Control link and destination availability.</p></div>', unsafe_allow_html=True)
    with q2:
        st.markdown('<div class="card"><div class="card-title">📦 Packet Simulator</div><p class="muted">Create a packet and watch it travel through the network with live NAT translation and fault detection.</p></div>', unsafe_allow_html=True)

    st.markdown("### Current Simulation Resources")
    usage = get_pat_usage()
    r1, r2, r3 = st.columns(3)
    with r1: metric_card("Active PAT Mappings", usage["active_mappings"])
    with r2: metric_card("PAT Capacity", usage["capacity"])
    with r3: metric_card("Packets Generated", len(st.session_state.packet_history))


# =========================================================
# NETWORK TOPOLOGY
# =========================================================

elif page == "Network Topology":
    st.title("🖧 Network Topology")
    st.caption("The simulated path from private hosts to the public Internet.")

    # Read the current toggle values before drawing the topology. Streamlit
    # reruns the script from the top after a toggle changes, so rendering the
    # chart before these controls would show the previous network state.
    st.markdown("### Network State")
    c1, c2 = st.columns(2)
    with c1:
        st.session_state.network_state["internet_link_up"] = st.toggle(
            "NAT Router ↔ Internet link",
            value=st.session_state.network_state["internet_link_up"],
            key="topology_link_toggle",
        )
    with c2:
        st.session_state.network_state["web_server_up"] = st.toggle(
            "Web Server available",
            value=st.session_state.network_state["web_server_up"],
            key="topology_server_toggle",
        )

    st.plotly_chart(topology_figure(), width="stretch", config={"displayModeBar": False})

    if not st.session_state.network_state["internet_link_up"]:
        st.error("Link is DOWN. Automatic Detection will classify affected packets as Link Failure.")
    elif not st.session_state.network_state["web_server_up"]:
        st.warning("Web Server is unavailable. Automatic Detection will classify affected packets as Destination Unreachable.")
    else:
        st.success("All simulated network links and the destination are available.")

    st.markdown("### Private Network Devices")
    columns = st.columns(len(DEVICES))
    for index, (device_name, device) in enumerate(DEVICES.items()):
        with columns[index]:
            st.markdown(f'<div class="card"><div class="card-title">{device_name}</div><p class="muted">Private IP<br><b style="color:#f8fafc;">{device["ip"]}</b></p><p class="muted">Default source port<br><b style="color:#f8fafc;">{device["port"]}</b></p></div>', unsafe_allow_html=True)

    st.markdown("### Static NAT Demonstration Mappings")
    st.dataframe([
        {"Private IP": private_ip, "Public IP": public_ip, "Purpose": "One-to-one address translation"}
        for private_ip, public_ip in STATIC_MAPPINGS.items()
    ], width="stretch", hide_index=True)


# =========================================================
# PACKET SIMULATOR
# =========================================================

elif page == "Packet Simulator":
    st.title("📦 Packet Simulator")
    st.caption("Create traffic, watch the packet move, observe NAT translation and diagnose failures.")

    st.markdown("### 1. Configure the Packet")
    c1, c2 = st.columns(2)
    with c1:
        source_device = st.selectbox("Source Device", list(DEVICES.keys()))
        source_port = st.number_input(
            "Source Port",
            min_value=1024,
            max_value=65535,
            value=DEVICES[source_device]["port"],
            step=1,
            key="packet_source_port",
            help="Same private IP + source port + protocol reuses a PAT mapping. Change the port to create a new flow.",
        )
    with c2:
        nat_type = st.selectbox("NAT Type",
            ["PAT", "Static NAT", "Dynamic NAT"],
         )   
        protocol_options = (
            ["TCP", "UDP"]
            if nat_type == "PAT"
            else ["TCP", "UDP", "ICMP"]
        )

        protocol= st.selectbox("Protocol", protocol_options)

    if nat_type == "PAT":
        st.markdown('<div class="card"><div class="card-title">PAT flow concept</div><p class="muted">Same private IP + port + protocol → existing mapping is reused. Different source port → a new PAT mapping is created.</p></div>', unsafe_allow_html=True)
        render_pat_status(compact=True)
    elif nat_type == "Static NAT":
        st.info(f"Static mapping for {source_device}: {STATIC_MAPPINGS[DEVICES[source_device]['ip']]}")
    else:
        st.info("Dynamic NAT allocates a public IP from the configured pool.")

    st.markdown("### 2. Network State")
    n1, n2 = st.columns(2)
    with n1:
        st.session_state.network_state["internet_link_up"] = st.toggle(
            "NAT Router ↔ Internet link available",
            value=st.session_state.network_state["internet_link_up"],
            key="sim_link_toggle",
        )
    with n2:
        st.session_state.network_state["web_server_up"] = st.toggle(
            "Web Server available",
            value=st.session_state.network_state["web_server_up"],
            key="sim_server_toggle",
        )
    st.caption("These controls change the simulated environment. Automatic Detection observes the resulting failure; it does not invent one.")

    st.markdown("### 3. Fault Detection Mode")
    detection_mode = st.radio("Choose how faults should be handled", ["Automatic Detection", "Manual Simulation"], horizontal=True)

    if detection_mode == "Automatic Detection":
        st.success("Normal simulation mode. NATSim will diagnose only a genuine failure in the simulated network or NAT engine.")
        st.caption("Automatic diagnosis can classify: Port Exhaustion • Dynamic NAT Pool Exhaustion • NAT Mapping Failure • NAT Translation Error • Link Failure • Destination Unreachable • Invalid Source.")
        fault_type = NetworkFaultSimulator.FAULT_NONE
    else:
        fault_type = st.selectbox(
            "Manual Network Condition",
            [
                NetworkFaultSimulator.FAULT_NONE,
                NetworkFaultSimulator.FAULT_PACKET_LOSS,
                NetworkFaultSimulator.FAULT_NAT_MAPPING,
                NetworkFaultSimulator.FAULT_INVALID_SOURCE,
                NetworkFaultSimulator.FAULT_PORT_EXHAUSTION,
                NetworkFaultSimulator.FAULT_LINK_FAILURE,
                NetworkFaultSimulator.FAULT_DESTINATION_UNREACHABLE,
            ],
        )
        st.warning("Manual Simulation intentionally forces the selected condition for demonstration.")

    st.markdown("### 4. Live Simulation")

    control_col, visual_col = st.columns([0.82, 1.55], gap="large")

    with control_col:
        st.markdown(
            '<div class="card"><div class="card-title">Simulation Control</div>'
            '<p class="muted">Press Send Packet and watch the packet travel through the network on the right.</p></div>',
            unsafe_allow_html=True,
        )
        send_packet = st.button(
            "🚀 Send Packet",
            type="primary",
            width="stretch",
        )

    with visual_col:
        st.markdown("#### Live Network")
        live_placeholder = st.empty()
        live_placeholder.plotly_chart(
            topology_figure(),
            width="stretch",
            config={"displayModeBar": False},
        )
        st.caption("Packet path: Private Host → NAT Router → Internet → Web Server • Slower animation for visibility")

    if send_packet:
        packet = process_packet(
            source_device,
            int(source_port),
            protocol,
            nat_type,
            detection_mode,
            fault_type,
        )
        animate_packet(packet, live_placeholder)

        if packet["status"] == "TRANSLATED":
            st.success(f'Packet #{packet["id"]} delivered successfully.')
        else:
            st.error(packet.get("drop_reason", "Packet dropped."))

    if st.session_state.last_packet:
        packet = st.session_state.last_packet

        st.markdown("### Latest Packet")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Packet ID", packet["id"])
        with c2:
            st.metric("Source", packet["source"])
        with c3:
            st.metric("Protocol", packet["protocol"])
        with c4:
            st.metric("Status", packet["status"])

        st.markdown("### Translation Flow")
        f1, f2, f3 = st.columns([2, 1, 2])
        with f1:
            flow_box("Private Endpoint", packet["private"] or "N/A")
        with f2:
            st.markdown(
                "<div style='text-align:center;font-size:2rem;margin-top:25px;'>→</div>",
                unsafe_allow_html=True,
            )
        with f3:
            flow_box("Public Endpoint", packet["public"] or "N/A")

        if packet["status"] == "DROPPED":
            st.markdown("### Fault Diagnosis")
            c1, c2 = st.columns(2)
            with c1:
                st.metric("Fault Type", packet.get("fault_type", "Unknown"))
            with c2:
                st.metric("Detection Mode", packet.get("detection_mode", "Unknown"))
            st.warning(packet.get("drop_reason", "No drop reason available."))

        render_live_trace(packet)



# =========================================================
# PACKET INSPECTOR
# =========================================================

elif page == "Packet Inspector":
    st.title("🔍 Packet Inspector")
    st.caption("Investigate one recorded packet: see its original endpoint, NAT transformation, journey and final diagnosis.")
    packets = st.session_state.packet_history

    if not packets:
        st.info("No packets available yet. Send a packet from Packet Simulator.")
    else:
        # Filters make the inspector useful when the simulation contains many packets.
        f1, f2, f3 = st.columns(3)
        with f1:
            status_filter = st.selectbox("Status", ["All", "TRANSLATED", "DROPPED"], key="inspector_status")
        with f2:
            source_options = ["All"] + list(DEVICES.keys())
            source_filter = st.selectbox("Source Device", source_options, key="inspector_source")
        with f3:
            fault_options = ["All"] + sorted({p.get("fault_type", "Unknown") for p in packets if p.get("status") == "DROPPED"})
            fault_filter = st.selectbox("Fault", fault_options, key="inspector_fault")

        filtered_packets = [
            p for p in packets
            if (status_filter == "All" or p.get("status") == status_filter)
            and (source_filter == "All" or p.get("source") == source_filter)
            and (fault_filter == "All" or p.get("fault_type") == fault_filter)
        ]

        if not filtered_packets:
            st.warning("No packets match the selected filters.")
        else:
            packet_ids = [packet["id"] for packet in filtered_packets]
            selected_id = st.selectbox("Select Packet", packet_ids, index=len(packet_ids) - 1, key="inspector_packet")
            selected_packet = next(packet for packet in filtered_packets if packet["id"] == selected_id)
            analysis = get_packet_analysis(selected_packet)

            c1, c2, c3, c4 = st.columns(4)
            with c1: metric_card("Packet ID", analysis["packet_id"])
            with c2: metric_card("Source", analysis["source"])
            with c3: metric_card("Protocol", analysis["protocol"])
            with c4: metric_card("Status", analysis["status"])

            st.markdown("### Packet Transformation")
            private = analysis["private_ip"] + (f':{analysis["private_port"]}' if analysis["private_port"] else "")
            public = analysis["public_ip"] + (f':{analysis["public_port"]}' if analysis["public_port"] else "") if analysis["public_ip"] else "N/A"
            t1, t2, t3 = st.columns([2, 1, 2])
            with t1: flow_box("Original Private Packet", private or "N/A")
            with t2:
                st.markdown("<div style='text-align:center;font-size:2rem;margin-top:25px;'>NAT<br><span style='font-size:1.2rem;'>↓</span></div>", unsafe_allow_html=True)
            with t3: flow_box("Translated Public Packet", public)

            if selected_packet["status"] == "TRANSLATED":
                st.success(f'NAT translation successful • {selected_packet["nat_type"]}')
            else:
                st.error(f'Packet dropped • {selected_packet.get("fault_type", "Unknown")}')

            st.markdown("### NAT Processing Details")
            d1, d2, d3 = st.columns(3)
            with d1: metric_card("NAT Type", selected_packet.get("nat_type", "Unknown"))
            with d2: metric_card("Detection Mode", selected_packet.get("detection_mode", "Unknown"))
            with d3: metric_card("Protocol", selected_packet.get("protocol", "Unknown"))
            st.info(analysis["diagnostic"])

            if selected_packet["status"] == "DROPPED":
                st.markdown("### Fault Diagnosis")
                st.warning(selected_packet.get("drop_reason", "No fault information available."))

            replay_col, raw_col = st.columns([1, 3])
            with replay_col:
                replay = st.button("▶ Replay Packet Journey", type="primary", width="stretch", key="replay_packet")
            with raw_col:
                st.caption("Replay makes the selected packet's path visible: source → NAT → public network → destination, or the exact point where it stops.")

            render_packet_journey(selected_packet, replay=replay)

            with st.expander("View Raw Packet Data"):
                st.json(selected_packet)


# =========================================================
# NAT TABLE
# =========================================================

elif page == "NAT Table":
    st.title("🔄 NAT Translation Table")
    st.caption("Live mappings maintained by the NAT engine.")
    table = nat_engine.get_translation_table()
    if not table:
        st.info("No active NAT mappings.")
    else:
        st.dataframe(table, width="stretch", hide_index=True)
    st.markdown("### PAT Resource Usage")
    render_pat_status()


# =========================================================
# ANALYTICS
# =========================================================

elif page == "Analytics":
    st.title("📊 Packet Analytics")
    st.caption("Traffic, NAT usage and fault-diagnosis statistics from the current simulation.")
    statistics = get_packet_statistics()

    total = statistics["total_packets"]
    translated = statistics["translated_packets"]
    dropped = statistics["dropped_packets"]
    success_rate = statistics["success_rate"]

    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Total Packets", total)
    with c2: metric_card("Translated", translated)
    with c3: metric_card("Dropped", dropped)
    with c4: metric_card("Success Rate", f"{success_rate:.2f}%")

    if total:
        status_figure = go.Figure(data=[go.Pie(labels=["Translated", "Dropped"], values=[translated, dropped], hole=.55, textinfo="label+percent")])
        status_figure.update_layout(height=360, paper_bgcolor="#0b1120", plot_bgcolor="#0b1120", font=dict(color="#e5e7eb"), margin=dict(l=20,r=20,t=20,b=20))
        st.plotly_chart(status_figure, width="stretch")
    else:
        st.info("Send packets from Packet Simulator to generate analytics.")

    c1, c2 = st.columns(2)
    with c1:
        protocol_distribution = statistics["protocol_distribution"]
        if protocol_distribution:
            fig = go.Figure(data=[go.Bar(x=list(protocol_distribution), y=list(protocol_distribution.values()), text=list(protocol_distribution.values()), textposition="auto")])
            fig.update_layout(height=350, paper_bgcolor="#0b1120", plot_bgcolor="#0b1120", font=dict(color="#e5e7eb"), xaxis_title="Protocol", yaxis_title="Packets")
            st.markdown("### Protocol Distribution")
            st.plotly_chart(fig, width="stretch")
    with c2:
        nat_distribution = statistics["nat_distribution"]
        if nat_distribution:
            fig = go.Figure(data=[go.Bar(x=list(nat_distribution), y=list(nat_distribution.values()), text=list(nat_distribution.values()), textposition="auto")])
            fig.update_layout(height=350, paper_bgcolor="#0b1120", plot_bgcolor="#0b1120", font=dict(color="#e5e7eb"), xaxis_title="NAT Type", yaxis_title="Packets")
            st.markdown("### NAT Type Distribution")
            st.plotly_chart(fig, width="stretch")

    st.markdown("### Fault Distribution")
    fault_distribution = {}
    for packet in st.session_state.packet_history:
        if packet["status"] == "DROPPED":
            fault = packet.get("fault_type", "Unknown")
            fault_distribution[fault] = fault_distribution.get(fault, 0) + 1
    if fault_distribution:
        fig = go.Figure(data=[go.Bar(x=list(fault_distribution), y=list(fault_distribution.values()), text=list(fault_distribution.values()), textposition="auto")])
        fig.update_layout(height=350, paper_bgcolor="#0b1120", plot_bgcolor="#0b1120", font=dict(color="#e5e7eb"), xaxis_title="Fault", yaxis_title="Packets")
        st.plotly_chart(fig, width="stretch")
    else:
        st.success("No faults have been recorded in this simulation.")

    st.markdown("### Device Activity")
    device_distribution = statistics["device_distribution"]
    if device_distribution:
        fig = go.Figure(data=[go.Bar(x=list(device_distribution), y=list(device_distribution.values()), text=list(device_distribution.values()), textposition="auto")])
        fig.update_layout(height=350, paper_bgcolor="#0b1120", plot_bgcolor="#0b1120", font=dict(color="#e5e7eb"), xaxis_title="Device", yaxis_title="Packets")
        st.plotly_chart(fig, width="stretch")

    st.markdown("### Simulation Summary")
    st.dataframe({
        "Metric": ["Total Packets", "Translated Packets", "Dropped Packets", "Success Rate", "PAT Active Mappings", "PAT Capacity"],
        "Value": [total, translated, dropped, f"{success_rate:.2f}%", get_pat_usage()["active_mappings"], get_pat_usage()["capacity"]],
    }, width="stretch", hide_index=True)
