import streamlit as st
import threading
import time
import uuid
import random
import pandas as pd
import json
from datetime import datetime, timedelta
from collections import deque, defaultdict
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import base64

@dataclass
class Transaction:
    timestamp: str
    uetr: str
    mur: str
    sender_bic: str
    receiver_bic: str
    amount: float
    currency: str
    message_type: str
    status: str
    raw_message: str
    pipeline: str
    processing_stage: str
    error_code: Optional[str] = None

@dataclass
class ProcessNode:
    name: str
    status: str
    health: float
    queue_depth: int
    throughput: float
    latency: float

@dataclass
class ErrorIncident:
    incident_id: str
    timestamp: str
    severity: str
    error_code: str
    error_title: str
    error_description: str
    root_cause_analysis: str
    affected_pipeline: str
    affected_process: str
    affected_uetr: str
    affected_mur: str
    checks_required: List[str]
    remediation_steps: List[str]
    technical_commands: List[str]
    raw_log: str
    acknowledged: bool = False

@dataclass
class Pipeline:
    name: str
    nodes: List[ProcessNode]
    total_initiated: int = 0
    total_received: int = 0
    active_transactions: int = 0

class AdvancedSWIFTSimulator:
    PIPES = {
        'MT103_Pipeline': ['Ingestion', 'Validation', 'Enrichment', 'HSM_Signing', 'SAG_Routing', 'SNL_Transmission', 'SWIFT_Network', 'Confirmation'],
        'pacs.008_Pipeline': ['Ingestion', 'XML_Parsing', 'Schema_Validation', 'CBPR+_Compliance', 'HSM_Signing', 'SAG_Routing', 'SNL_Transmission', 'SWIFT_Network', 'Confirmation'],
        'MT202_Pipeline': ['Ingestion', 'Validation', 'Risk_Check', 'HSM_Signing', 'SAG_Routing', 'SNL_Transmission', 'SWIFT_Network', 'Settlement']
    }

    ERROR_SCENARIOS = {
        'HSM_FAILURE': {
            'error_code': 'G03-HSM',
            'title': 'HSM Cluster Signing Timeout',
            'description': 'PKCS#11 signing operation failed - Token timeout after 5000ms on HSM Cluster Node B',
            'root_cause': 'Primary HSM node exhausted crypto resources due to high signing volume. PKI certificate approaching expiry causing degraded performance.',
            'checks': [
                'HSM Cluster Node B - Token status: TIMEOUT',
                'Active crypto sessions: 1247/1500 (83%)',
                'PKI Certificate expiry: 14 days',
                'HSM Firmware version: 3.2.1 (Patch 4 pending)'
            ],
            'remediation': [
                'Execute: `ssh hsm-node-b "service swift-hsm restart"`',
                'Check token health: `pkcs11-tool --module /usr/lib/libpkcs11.so --show-info`',
                'Monitor crypto session count for 5 minutes post-restart',
                'Schedule PKI certificate renewal immediately',
                'Review HSM load balancing configuration'
            ],
            'commands': [
                'ssh hsm-node-b "service swift-hsm restart"',
                'ssh hsm-node-b "tail -f /var/log/swift/hsm/hsm_cluster.log"',
                'ssh hsm-node-b "swlist -l product HSM"',
                'ssh hsm-node-b "pkcs11-tool --test --login --pin 1234"'
            ]
        },
        'SAG_TIMEOUT': {
            'error_code': 'SAG-TO-001',
            'title': 'Alliance Gateway Socket Timeout',
            'description': 'Socket read timeout on SNL-SAG bridge connection (Port 7788). Queue depth exceeded threshold.',
            'root_cause': 'Sudden surge in outbound messages causing queue backup. Network buffers on AIX LPAR saturated.',
            'checks': [
                'SAG Queue Depth: 847 messages (Threshold: 500)',
                'Active socket connections: 152/150',
                'Network buffer utilization: 94% on LPAR-07',
                'SNL Tunnel latency: 487ms (Normal: <100ms)'
            ],
            'remediation': [
                'Initiate failover to Backup SAG (IP: 10.45.67.89)',
                'Clear queue: `sagadmin queue flush --force`',
                'Check AIX network buffers: `netstat -an | grep 7788`',
                'Adjust TCP parameters: `no -o tcp_keepalive_time=30`',
                'Scale up SAG instances if volume persists'
            ],
            'commands': [
                'ssh sag-primary "sagadmin failover initiate --backup"',
                'ssh sag-primary "sagadmin queue status"',
                'ssh aix-lpar-07 "netstat -an | grep -E 7788|7789"',
                'ssh sag-primary "tail -f /opt/swift/sag/logs/connector.log"'
            ]
        },
        'XSD_VALIDATION': {
            'error_code': 'XSD-VAL-009',
            'title': 'ISO 20022 Schema Validation Failure',
            'description': 'pacs.008 message failed CBPR+ schema validation. Invalid element detected at line 47.',
            'root_cause': 'Upstream system sending non-compliant ISO 20022 messages. Schema version mismatch detected.',
            'checks': [
                'Schema version: CBPR+ v9.1.4 (Expected: v9.1.4)',
                'Invalid XPath: /Document/FIToFICstmrCdtTrf/CdtTrfTxInf/Cdtr/PstlAdr',
                'Message contains deprecated element: PstlAdr',
                'Upstream system version: FEP 2.3.1 (Upgrade to 2.3.5 pending)'
            ],
            'remediation': [
                'Contact upstream system team for FEP upgrade',
                'Enable schema validation bypass for this sender (Temporary)',
                'Implement message transformation middleware',
                'Update CBPR+ schema registry to latest version',
                'Review all pending messages from this sender'
            ],
            'commands': [
                'ssh saa-primary "saaadmin msg validate --uetr {uetr} --verbose"',
                'ssh saa-primary "saaadmin schema check --version 9.1.4"',
                'ssh transformation-engine "curl -X POST http://localhost:8080/transform/sanitize"',
                'ssh saa-primary "grep -A 10 {uetr} /var/log/swift/saa/validation.log"'
            ]
        },
        'SNL_CONNECTION': {
            'error_code': 'SNL-DROP-042',
            'title': 'SWIFTNet Link Connection Dropped',
            'description': 'SIPN-PROD-01 tunnel connection lost. Packet loss exceeded acceptable threshold.',
            'root_cause': 'Network path degradation between data center and SWIFT endpoint. ISP routing issue suspected.',
            'checks': [
                'Tunnel Status: DISCONNECTED (Session ID: 7F3A2C8B9D1E)',
                'Packet Loss: 2.3% (Threshold: 0.5%)',
                'Last successful ACK: 3 minutes ago',
                'Network hops showing: >500ms latency on hop 7-9'
            ],
            'remediation': [
                'Attempt tunnel reconnection: `snladmin tunnel reconnect --force`',
                'Verify ISP SLA - Contact Network Operations',
                'Route traffic through backup SIPN endpoint',
                'Monitor network path: `mtr swiftnet.swift.com`',
                'Engage SWIFT NOC if issue persists >5 minutes'
            ],
            'commands': [
                'ssh snl-gateway "snladmin tunnel status --session 7F3A2C8B9D1E"',
                'ssh snl-gateway "snladmin tunnel reconnect --force"',
                'mtr -c 100 swiftnet.swift.com',
                'ssh snl-gateway "tcpdump -i eth0 port 7788 -w snl_dump.pcap"',
                'ssh snl-gateway "tail -f /var/log/swift/snl/tunnel.log"'
            ]
        },
        'BIC_VALIDATION': {
            'error_code': 'BIC-ERR-T27',
            'title': 'BIC Format Validation Failure',
            'description': 'Receiver BIC failed SWIFTRef directory validation. Institution not found in active directory.',
            'root_cause': 'BIC lookup against SWIFTRef returned no match. Possible BIC change or deprecation.',
            'checks': [
                'Invalid BIC: {receiver_bic}',
                'SWIFTRef directory last updated: 2025-01-28 09:00 UTC',
                'BIC status: NOT FOUND in active directory',
                'Historical check: BIC was active in 2024 directory'
            ],
            'remediation': [
                'Verify BIC with receiver bank directly',
                'Update SWIFTRef directory: `swiftref update --force`',
                'Check for BIC change notifications in SWIFT announcements',
                'Contact SWIFT Customer Support for BIC verification',
                'Hold transaction until BIC is confirmed'
            ],
            'commands': [
                'ssh saa-primary "swiftref lookup --bic {receiver_bic} --verbose"',
                'ssh saa-primary "swiftref update --force"',
                'curl -s "https://swiftref.swift.com/v1/lookup/{receiver_bic}"',
                'ssh saa-primary "grep {receiver_bic} /var/log/swift/saa/swiftref.log"'
            ]
        },
        'SANCTIONS_HOLD': {
            'error_code': 'OFAC-HOLD-001',
            'title': 'Sanctions Screening Hold',
            'description': 'Transaction flagged by OFAC/UN sanctions screening. Counterparty requires manual review.',
            'root_cause': 'Receiver entity appears on sanctions watchlist or associated with restricted jurisdiction.',
            'checks': [
                'Screening Engine: Dow Jones Watchlist v2025.01',
                'Match Score: 92% (Threshold: 85%)',
                'Screening Category: Primary Sanctions',
                'Watchlist Source: OFAC SDN List',
                'Jurisdiction Risk: HIGH'
            ],
            'remediation': [
                'Immediately forward to Compliance Team for manual review',
                'Document screening results in ticketing system',
                'If false positive, update exclusion list',
                'Request additional KYC documentation from sender',
                'Await Compliance approval before release'
            ],
            'commands': [
                'ssh compliance-engine "screening report --uetr {uetr} --full"',
                'ssh compliance-engine "screening add-exclusion --entity {receiver_bic} --reason FP"',
                'ssh saa-primary "saaadmin hold release --uetr {uetr} --auth-code XXXXX"',
                'echo "Manual review required - Ticket: INC-{incident_id}"'
            ]
        }
    }

    def __init__(self):
        self.running = False
        self.simulation_speed = 1.0
        self.transactions: deque = deque(maxlen=500)
        self.incidents: deque = deque(maxlen=50)
        self.total_initiated = 0
        self.total_received = 0
        self.pipelines = self._init_pipelines()
        self.transaction_lock = threading.Lock()
        self.incident_lock = threading.Lock()
        self.inject_error_type: Optional[str] = None

    def _init_pipelines(self):
        pipelines = {}
        for pipe_name, stages in self.PIPES.items():
            nodes = []
            for stage in stages:
                nodes.append(ProcessNode(
                    name=stage,
                    status='Active',
                    health=100.0,
                    queue_depth=random.randint(0, 50),
                    throughput=random.uniform(10, 30),
                    latency=random.uniform(20, 100)
                ))
            pipelines[pipe_name] = Pipeline(name=pipe_name, nodes=nodes)
        return pipelines

    def generate_uetr(self) -> str:
        return str(uuid.uuid4()).upper()

    def generate_transaction(self, manual_error=False) -> Optional[Transaction]:
        if not self.running:
            return None

        pipeline_name = random.choice(list(self.PIPES.keys()))
        self.total_initiated += 1
        self.pipelines[pipeline_name].total_initiated += 1

        timestamp = datetime.now()
        uetr = self.generate_uetr()
        mur = f"TXN{timestamp.strftime('%Y%m%d%H%M%S')}{random.randint(1000, 9999)}"
        sender_bic = random.choice(['CHASUS33', 'HSBCGB2L', 'CITIUS33', 'BOFAUS3N'])
        receiver_bic = random.choice(['DEUTDEFF', 'BARCGB22', 'BNPAPPP', 'SOGEFRPP', 'ABNANL2A'])
        amount = random.uniform(1000, 1000000)
        currency = random.choice(['USD', 'EUR', 'GBP', 'CHF'])

        message_type = 'MT103' if 'MT103' in pipeline_name else 'pacs.008' if 'pacs.008' in pipeline_name else 'MT202'

        status = 'ACK'
        error_code = None
        processing_stage = random.choice(self.PIPES[pipeline_name])

        if self.inject_error_type:
            error_scenario = self.ERROR_SCENARIOS[self.inject_error_type]
            incident = ErrorIncident(
                incident_id=f"INC{timestamp.strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}",
                timestamp=timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                severity='CRITICAL' if 'HSM' in self.inject_error_type else 'HIGH',
                error_code=error_scenario['error_code'],
                error_title=error_scenario['title'],
                error_description=error_scenario['description'],
                root_cause_analysis=error_scenario['root_cause'],
                affected_pipeline=pipeline_name,
                affected_process=processing_stage,
                affected_uetr=uetr,
                affected_mur=mur,
                checks_required=error_scenario['checks'],
                remediation_steps=error_scenario['remediation'],
                technical_commands=[cmd.format(uetr=uetr, receiver_bic=receiver_bic, incident_id=timestamp.strftime('%Y%m%d%H%M%S')) for cmd in error_scenario['commands']],
                raw_log=self._generate_raw_log(error_scenario['error_code'], uetr, mur, timestamp)
            )
            with self.incident_lock:
                self.incidents.append(incident)
            status = 'NACK'
            error_code = error_scenario['error_code']
            self.inject_error_type = None

        if status == 'ACK':
            self.total_received += 1
            self.pipelines[pipeline_name].total_received += 1

        transaction = Transaction(
            timestamp=timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            uetr=uetr,
            mur=mur,
            sender_bic=sender_bic,
            receiver_bic=receiver_bic,
            amount=amount,
            currency=currency,
            message_type=message_type,
            status=status,
            raw_message=f"SWIFT {message_type} message content...",
            pipeline=pipeline_name,
            processing_stage=processing_stage,
            error_code=error_code
        )

        with self.transaction_lock:
            self.transactions.append(transaction)

        self._update_pipeline_health(pipeline_name)

        return transaction

    def _generate_raw_log(self, error_code, uetr, mur, timestamp):
        ts = timestamp.strftime('%Y%m%d%H%M%S')
        return f"""[ERROR][{ts}] SWIFT Sentinel Incident Log
===============================================================================
INCIDENT ID: INC{ts}{random.randint(100, 999)}
TIMESTAMP: {timestamp.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}
UETR: {uetr}
MUR: {mur}
ERROR CODE: {error_code}

SYSTEM CONTEXT:
----------------
Server: PROD-SWIFT-SAA-01
Environment: Production
Region: EU-FRANKFURT
Cluster: SWIFT-PRD-CL-01

PROCESSING CONTEXT:
-------------------
Message Type: MT103
Direction: Outbound
Priority: NORMAL
Queue Position: 127

ERROR DETAILS:
--------------
{error_code} detected at {timestamp.strftime('%H:%M:%S')}
Transaction halted at Validation stage

CALL STACK:
------------
at com.swift.saa.validator.BICValidator.validate(BICValidator.java:245)
at com.swift.saa.pipeline.MessageProcessor.process(MessageProcessor.java:89)
at com.swift.saa.queue.WorkerThread.run(WorkerThread.java:156)

SYSTEM METRICS:
---------------
CPU Usage: 67%
Memory Usage: 4.2GB / 8GB
Disk I/O: Normal
Network Latency: 124ms

NEXT STEPS:
-----------
Review incident details in Sentinel Dashboard
Execute remediation commands provided
Contact SWIFT Support if issue persists
"""

    def _update_pipeline_health(self, pipeline_name):
        pipeline = self.pipelines[pipeline_name]
        for node in pipeline.nodes:
            node.health = max(85, min(100, node.health + random.randint(-3, 3)))
            node.queue_depth = max(0, min(200, node.queue_depth + random.randint(-10, 15)))
            node.throughput = round(random.uniform(10, 30), 1)
            node.latency = round(random.uniform(20, 100), 1)

    def acknowledge_incident(self, incident_idx):
        with self.incident_lock:
            incidents_list = list(self.incidents)
            if 0 <= incident_idx < len(incidents_list):
                incidents_list[incident_idx].acknowledged = True

def background_generator():
    while True:
        with st.session_state.simulator.transaction_lock:
            sim = st.session_state.simulator
        if sim.running:
            sim.generate_transaction()
            time.sleep(0.5)
        else:
            time.sleep(1)

if 'simulator' not in st.session_state:
    st.session_state.simulator = AdvancedSWIFTSimulator()
    st.session_state.thread_started = False
    thread = threading.Thread(target=background_generator, daemon=True)
    thread.start()
    st.session_state.thread_started = True

simulator = st.session_state.simulator

def apply_advanced_css():
    st.markdown("""
        <style>
        .stApp { background-color: #0a0e17; }
        .header-gradient {
            background: linear-gradient(135deg, #1e3a5f 0%, #0d1b2a 100%);
            padding: 25px;
            border-radius: 15px;
            margin-bottom: 25px;
            box-shadow: 0 4px 20px rgba(0, 150, 255, 0.3);
        }
        .counter-card {
            background: linear-gradient(145deg, #162447 0%, #1f4068 100%);
            border: 2px solid #00d4ff;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0, 212, 255, 0.2);
        }
        .counter-value { font-size: 42px; font-weight: bold; color: #00d4ff; }
        .counter-label { font-size: 14px; color: #a0aec0; text-transform: uppercase; letter-spacing: 1px; }
        .pipeline-container {
            background: #1a1f2e;
            border: 1px solid #2d3748;
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
        }
        .process-node {
            display: inline-block;
            background: #0d1117;
            border: 2px solid #00d4ff;
            border-radius: 8px;
            padding: 8px 15px;
            margin: 3px;
            text-align: center;
            min-width: 100px;
        }
        .process-node.critical { border-color: #ff4444; }
        .process-node.warning { border-color: #ffaa00; }
        .process-name { font-size: 11px; color: #e2e8f0; font-weight: bold; }
        .process-health { font-size: 14px; }
        .health-high { color: #00ff88; }
        .health-med { color: #ffaa00; }
        .health-low { color: #ff4444; }
        .error-mailbox {
            background: linear-gradient(145deg, #2d1f1f 0%, #1a1515 100%);
            border: 2px solid #ff4444;
            border-radius: 12px;
            padding: 20px;
            margin: 10px 0;
        }
        .incident-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #ff4444;
            padding-bottom: 10px;
            margin-bottom: 15px;
        }
        .incident-title { font-size: 18px; color: #ff4444; font-weight: bold; }
        .incident-id { font-size: 12px; color: #888; }
        .section-title {
            font-size: 13px;
            color: #ffaa00;
            font-weight: bold;
            margin-top: 15px;
            margin-bottom: 8px;
            text-transform: uppercase;
        }
        .check-item {
            background: #1a1515;
            padding: 8px 12px;
            margin: 5px 0;
            border-left: 3px solid #ff4444;
            font-size: 12px;
            color: #e2e8f0;
        }
        .remediation-step {
            background: #151a1f;
            padding: 8px 12px;
            margin: 5px 0;
            border-left: 3px solid #00ff88;
            font-size: 12px;
            color: #e2e8f0;
        }
        .tech-command {
            background: #0d1117;
            padding: 8px 12px;
            margin: 5px 0;
            border: 1px solid #30363d;
            font-family: 'Courier New', monospace;
            font-size: 11px;
            color: #00d4ff;
            border-radius: 4px;
        }
        .pulse { animation: pulse 2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        </style>
    """, unsafe_allow_html=True)

def render_header_counters():
    col1, col2, col3, col4 = st.columns([1, 1, 1, 3])
    
    with col1:
        st.markdown(f"""
            <div class="counter-card">
                <div class="counter-value">{simulator.total_initiated}</div>
                <div class="counter-label">Payments Initiated</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
            <div class="counter-card">
                <div class="counter-value">{simulator.total_received}</div>
                <div class="counter-label">Payments Received</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        pending = simulator.total_initiated - simulator.total_received
        st.markdown(f"""
            <div class="counter-card">
                <div class="counter-value">{pending}</div>
                <div class="counter-label">In Transit</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col4:
        success_rate = (simulator.total_received / simulator.total_initiated * 100) if simulator.total_initiated > 0 else 100
        st.markdown(f"""
            <div class="counter-card">
                <div class="counter-value">{success_rate:.1f}%</div>
                <div class="counter-label">Success Rate</div>
            </div>
        """, unsafe_allow_html=True)

def render_pipeline_health():
    st.markdown('<div class="header-gradient"><h2 style="color: #00d4ff; margin: 0;">🔧 Real-Time Pipeline Health Matrix</h2></div>', unsafe_allow_html=True)
    
    for pipeline_name, pipeline in simulator.pipelines.items():
        st.markdown(f'<div class="pipeline-container"><h3 style="color: #00d4ff; margin-top: 0;">{pipeline_name}</h3>', unsafe_allow_html=True)
        
        cols = st.columns(len(pipeline.nodes))
        for idx, node in enumerate(pipeline.nodes):
            health_class = 'health-high' if node.health >= 90 else 'health-med' if node.health >= 70 else 'health-low'
            node_class = '' if node.health >= 70 else 'critical' if node.health < 50 else 'warning'
            
            with cols[idx]:
                st.markdown(f"""
                    <div class="process-node {node_class}">
                        <div class="process-name">{node.name}</div>
                        <div class="process-health {health_class}">{node.health}%</div>
                        <div style="font-size: 9px; color: #888;">Queue: {node.queue_depth}</div>
                        <div style="font-size: 9px; color: #888;">TPS: {node.throughput}</div>
                    </div>
                """, unsafe_allow_html=True)
        
        pipeline_health = sum(n.health for n in pipeline.nodes) / len(pipeline.nodes)
        health_color = '#00ff88' if pipeline_health >= 90 else '#ffaa00' if pipeline_health >= 70 else '#ff4444'
        st.markdown(f'<div style="margin-top: 10px; font-size: 12px; color: #888;">Pipeline Health: <span style="color: {health_color}; font-weight: bold;">{pipeline_health:.1f}%</span> | Active Transactions: <span style="color: #00d4ff;">{pipeline.active_transactions}</span></div></div>', unsafe_allow_html=True)

def render_error_mailbox():
    with simulator.incident_lock:
        unacknowledged = [i for i in simulator.incidents if not i.acknowledged]
    
    st.markdown('<div class="header-gradient"><h2 style="color: #ff4444; margin: 0;">📧 Error Command Center</h2></div>', unsafe_allow_html=True)
    
    if not unacknowledged:
        st.markdown('<div style="text-align: center; padding: 40px; color: #00ff88; font-size: 18px;">✓ All Systems Operational - No Active Incidents</div>', unsafe_allow_html=True)
    else:
        for idx, incident in enumerate(reversed(unacknowledged)):
            st.markdown(f'<div class="error-mailbox">', unsafe_allow_html=True)
            
            st.markdown(f"""
                <div class="incident-header">
                    <span class="incident-title pulse">🚨 {incident.error_title}</span>
                    <span class="incident-id">{incident.incident_id} | {incident.timestamp}</span>
                </div>
            """, unsafe_allow_html=True)
            
            col1, col2 = st.columns([2, 1])
            with col1:
                st.markdown(f'<div class="section-title">📋 What Went Wrong</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size: 12px; color: #e2e8f0; margin-bottom: 10px;">{incident.error_description}</div>', unsafe_allow_html=True)
                
                st.markdown(f'<div class="section-title">🔍 Root Cause Analysis</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size: 12px; color: #e2e8f0; margin-bottom: 10px;">{incident.root_cause_analysis}</div>', unsafe_allow_html=True)
                
                st.markdown(f'<div class="section-title">✅ Required Checks</div>', unsafe_allow_html=True)
                for check in incident.checks_required:
                    st.markdown(f'<div class="check-item">• {check}</div>', unsafe_allow_html=True)
                
                st.markdown(f'<div class="section-title">🛠️ Remediation Steps</div>', unsafe_allow_html=True)
                for step in incident.remediation_steps:
                    st.markdown(f'<div class="remediation-step">{step}</div>', unsafe_allow_html=True)
            
            with col2:
                st.markdown(f'<div class="section-title">💻 Technical Commands</div>', unsafe_allow_html=True)
                for cmd in incident.technical_commands:
                    st.markdown(f'<div class="tech-command">$ {cmd}</div>', unsafe_allow_html=True)
                
                st.markdown(f'<div class="section-title">📊 Impact</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size: 12px; color: #888;">Pipeline: {incident.affected_pipeline}</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size: 12px; color: #888;">Process: {incident.affected_process}</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size: 12px; color: #888;">UETR: {incident.affected_uetr[:20]}...</div>', unsafe_allow_html=True)
                
                st.markdown(f'<div class="section-title">📥 Download Logs</div>', unsafe_allow_html=True)
                
                log_data = incident.raw_log
                b64 = base64.b64encode(log_data.encode()).decode()
                
                st.markdown(f"""
                    <a href="data:text/plain;base64,{b64}" download="{incident.incident_id}_error_log.txt" 
                       style="display: block; background: #ff4444; color: white; padding: 10px; text-align: center; 
                              border-radius: 6px; text-decoration: none; font-weight: bold;">
                       📥 Download Error Log
                    </a>
                """, unsafe_allow_html=True)
            
            ack_col1, ack_col2, ack_col3 = st.columns([1, 1, 2])
            with ack_col1:
                if st.button(f"Acknowledge - {incident.incident_id}", key=f"ack_{incident.incident_id}"):
                    simulator.acknowledge_incident(list(simulator.incidents).index(incident))
                    st.rerun()
            
            st.markdown('</div>', unsafe_allow_html=True)

def render_control_panel():
    st.sidebar.markdown('<div class="header-gradient"><h3 style="color: #00d4ff; margin: 0;">Control Panel</h3></div>', unsafe_allow_html=True)
    
    st.sidebar.markdown('<div style="margin: 20px 0; padding: 15px; background: #1a1f2e; border-radius: 8px;">', unsafe_allow_html=True)
    st.sidebar.markdown('<div style="color: #00d4ff; font-weight: bold; margin-bottom: 10px;">⚠️ Error Injection</div>', unsafe_allow_html=True)
    
    if st.sidebar.button("💥 Inject HSM Failure", key="hsm"):
        simulator.inject_error_type = 'HSM_FAILURE'
        st.sidebar.toast("HSM Failure injected!", icon="🚨")
    
    if st.sidebar.button("💥 Inject SAG Timeout", key="sag"):
        simulator.inject_error_type = 'SAG_TIMEOUT'
        st.sidebar.toast("SAG Timeout injected!", icon="🚨")
    
    if st.sidebar.button("💥 Inject XSD Validation Error", key="xsd"):
        simulator.inject_error_type = 'XSD_VALIDATION'
        st.sidebar.toast("XSD Error injected!", icon="🚨")
    
    if st.sidebar.button("💥 Inject SNL Connection Drop", key="snl"):
        simulator.inject_error_type = 'SNL_CONNECTION'
        st.sidebar.toast("SNL Drop injected!", icon="🚨")
    
    if st.sidebar.button("💥 Inject BIC Validation Error", key="bic"):
        simulator.inject_error_type = 'BIC_VALIDATION'
        st.sidebar.toast("BIC Error injected!", icon="🚨")
    
    if st.sidebar.button("💥 Inject Sanctions Hold", key="sanctions"):
        simulator.inject_error_type = 'SANCTIONS_HOLD'
        st.sidebar.toast("Sanctions Hold injected!", icon="🚨")
    
    st.sidebar.markdown('</div>', unsafe_allow_html=True)

def main():
    st.set_page_config(page_title='SWIFT Sentinel Pro', page_icon='🔒', layout='wide', initial_sidebar_state='expanded')
    
    apply_advanced_css()
    
    st.markdown("""
        <div style="text-align: center; padding: 30px 0; background: linear-gradient(135deg, #1e3a5f 0%, #0d1b2a 100%); border-radius: 15px; margin-bottom: 30px; box-shadow: 0 4px 20px rgba(0, 150, 255, 0.3);">
            <div style="font-size: 48px; margin-bottom: 10px;">🔒</div>
            <div style="font-family: Courier New, monospace; font-size: 36px; color: #00d4ff; font-weight: bold; letter-spacing: 2px;">
                SWIFT SENTINEL PRO
            </div>
            <div style="font-size: 14px; color: #a0aec0; margin-top: 10px; text-transform: uppercase; letter-spacing: 1px;">
                Tier-1 Bank Real-Time Operations Dashboard • Enterprise Edition
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    render_control_panel()
    
    if not simulator.running:
        st.markdown('<div style="text-align: center; padding: 40px; color: #888; font-size: 18px;">▶ Click "START SIMULATION" to begin real-time monitoring</div>', unsafe_allow_html=True)
        if st.button("▶ START SIMULATION", type="primary", use_container_width=True):
            simulator.running = True
            st.rerun()
    else:
        render_header_counters()
        
        col_left, col_right = st.columns([0.6, 0.4])
        
        with col_left:
            render_pipeline_health()
        
        with col_right:
            render_error_mailbox()
        
        if st.button("⏸ STOP SIMULATION", type="secondary", use_container_width=True):
            simulator.running = False
            st.rerun()

if __name__ == "__main__":
    main()
