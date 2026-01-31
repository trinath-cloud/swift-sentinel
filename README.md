# SWIFT Sentinel - Real-Time Operations Dashboard

## Overview

SWIFT Sentinel is a production-grade real-time SWIFT operations dashboard simulating a Tier-1 Bank's live payment infrastructure (Alliance Access/Gateway). It processes transactions at scale with intelligent error detection and remediation guidance.

## Features

### Real-Time Simulation Engine
- **Throughput**: 120 transactions per minute (2 TPS) with configurable speed
- **Message Types**: MT103, pacs.008 (ISO 20022), MT202
- **Fields**: Timestamp, UETR (UUID), MUR, Sender/Receiver BIC, Amount, Currency, Status
- **Manual Trigger**: "INITIATE PAYMENT" button for manual transaction injection

### Error Injection System
- **Rate**: 2 errors per minute (configurable)
- **Error Types with Smart Remediation**:
  - T27/T28: Invalid BIC Format → SWIFTRef Directory verification
  - G03: HSM Signing Failure → HSM service restart procedures
  - H_TIMEOUT: SAG Socket Timeout → Network buffer checks and failover
  - XSD_001: ISO 20022 Schema Violation → CBPR+ schema validation
  - SNL_DROP: Connection Dropped → SIPN tunnel diagnostics

### System Health Monitor
Continuous monitoring of 4 critical infrastructure components:
- HSM Cluster: Health %, latency, active node, certificate expiry
- Alliance Gateway (SAG): Version, status, queue depth, patch level
- Alliance Access (SAA): Connection pool, queue lag, backup timestamp
- SWIFTNet Link (SNL): Tunnel status, packet loss, throughput, node health

### Dashboard UI
- **Dark Banking Professional Theme**: Professional Bloomberg/Reuters terminal aesthetic
- **KPI Strip**: Live TPS, Error Rate, System Health, Active Alerts
- **Live Payment Stream**: Auto-scrolling table with color-coded status
- **Incident Command Center**: Expandable error cards with remediation guidance
- **Infrastructure Health Matrix**: Animated health cards with sparkline graphs

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
streamlit run swift_sentinel.py
```

## Controls

### Simulation Speed
- 0.5x: 60 transactions/minute
- 1x: 120 transactions/minute (default)
- 2x: 240 transactions/minute

### Error Rate
- Low: 1 error/minute
- Normal: 2 errors/minute (default)
- High: 5 errors/minute

### System Mode
- Normal: Standard operation
- Degraded: Higher latency simulation
- Maintenance: Patching simulation

### Manual Triggers
- **INITIATE PAYMENT**: Inject a single real transaction
- **Inject HSM Failure**: Trigger a G03 HSM error
- **Inject BIC Error**: Trigger a T27/T28 BIC validation error
- **Clear All Alerts**: Acknowledge and dismiss all incidents

## Data Persistence

- Last 500 transactions stored in memory
- Error statistics tracked by type and resolution time
- Incident Report export available as JSON

## Architecture

- **Background Threads**: Separate threads for transaction generation and health monitoring
- **Thread-Safe**: Lock-based synchronization for shared data structures
- **Non-Blocking UI**: Streamlit's st.empty() containers for smooth real-time updates
- **Session State**: Maintains UI state across reruns

## SWIFT Realism

- Actual SWIFT field formats displayed
- Realistic processing delays (Validation → HSM → Network → ACK)
- SANCTIONS_HOLD status requiring manual review
- MT/MX coexistence with XML and Fixed-Length formats

## Requirements

- Python 3.8+
- Streamlit 1.29.0+
- pandas 2.1.4+
- plotly 5.18.0+
- altair 5.2.0+