# SWIFT Sentinel - User Guide

## Quick Start

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the dashboard:
```bash
streamlit run swift_sentinel.py
```

3. Open the browser at `http://localhost:8501`

## Dashboard Layout

### Top KPI Strip
- **Live Volume**: Current Transactions Per Second (TPS)
- **Error Rate**: Percentage of failed transactions
- **System Health**: Overall infrastructure health score (0-100%)
- **Active Alerts**: Count of unacknowledged critical errors

### Main Content

**Left Column - Live Payment Stream:**
- Real-time table showing the last 50 transactions
- Color-coded status indicators:
  - 🟢 Green: ACK (Acknowledged - Success)
  - 🟡 Yellow: Pending
  - 🔴 Red: NACK (Negative Acknowledgment - Failed)
  - 🟠 Orange: SANCTIONS_HOLD
- Processing flow visualization: Core Banking → SAA → SAG → SNL → SWIFT Network
- Throughput chart showing last 60 seconds

**Right Column - Incident Command Center:**
- Expandable error cards for each NACK transaction
- Contains:
  - Error Code (red badge)
  - Affected UETR/MUR
  - Timestamp
  - What Went Wrong explanation
  - Immediate Action (step-by-step remediation)
  - Raw Log Snippet (collapsible)
  - Acknowledge button to dismiss

### Bottom Panel - Infrastructure Health Matrix
Four cards showing real-time health of:
- HSM Cluster (Health %, latency, active node, cert expiry)
- Alliance Gateway SAG (Version, status, queue depth, patch level)
- Alliance Access SAA (Connection pool, queue lag, last backup)
- SWIFTNet Link SNL (Tunnel status, packet loss, throughput, node health)

Each card includes:
- Animated pulsing status dot
- Mini sparkline graph (last 60 seconds)
- Current metrics and versions

## Sidebar Controls

### Simulation Speed
- 0.5x: 60 transactions/minute (1 TPS)
- 1x: 120 transactions/minute (2 TPS) - Default
- 2x: 240 transactions/minute (4 TPS)

### Error Rate
- Low: 1 error/minute
- Normal: 2 errors/minute - Default
- High: 5 errors/minute

### System Mode
- Normal: Standard operation (default)
- Degraded: Simulates higher latency and degraded components
- Maintenance: Simulates patching with elevated latency

### Manual Triggers
- **INITIATE PAYMENT**: Manually inject a single transaction
- **Inject HSM Failure**: Force a G03 HSM signing error
- **Inject BIC Error**: Force a T27/T28 BIC validation error
- **Clear All Alerts**: Acknowledge and dismiss all open incidents

### Reporting
- **Generate Incident Report**: Exports current session statistics to JSON file

## Error Remediation Reference

| Error Code | Description | Immediate Action |
|------------|-------------|------------------|
| T27/T28 | Invalid BIC Format | Verify SWIFTRef Directory. Check BIC11 format |
| G03 | HSM Signing Failure | Restart HSM service on Node B. Check PKI cert expiry |
| H_TIMEOUT | SAG Socket Timeout | Check AIX LPAR network buffers. Failover to Backup SAG |
| XSD_001 | ISO 20022 Schema Violation | Validate pacs.008 against CBPR+ schema v9.1.4 |
| SNL_DROP | Connection Dropped | Check SIPN tunnel status. Contact Network Ops if latency >500ms |

## Transaction Message Types

### MT103 (Single Customer Credit Transfer - Legacy)
Traditional fixed-length SWIFT message format used for customer credit transfers.

### pacs.008 (ISO 20022 Customer Credit Transfer)
Modern XML-based message format with richer data fields.

### MT202 (Financial Institution Transfer)
Used for bank-to-bank transfers and treasury operations.

## Technical Details

- **Architecture**: Multi-threaded with background simulation and health monitoring
- **Storage**: In-memory (last 500 transactions, 100 incidents)
- **Update Rate**: 1-second refresh for UI, continuous background processing
- **Concurrency**: Thread-safe operations with lock-based synchronization

## Incident Report Format

The JSON incident report includes:
- Session summary (transactions processed, errors, health score)
- Error statistics (count and average resolution time by type)
- Recent incidents (last 10 incidents with details)
- Infrastructure status (current health of all 4 components)

## SWIFT Glossary

- **UETR**: Unique End-to-End Transaction Reference (UUID format)
- **MUR**: Message User Reference (Field 20 format: TXN_YYYYMMDD_XXXXX)
- **BIC**: Bank Identifier Code (8 or 11 characters)
- **SAA**: SWIFT Alliance Access
- **SAG**: SWIFT Alliance Gateway
- **SNL**: SWIFTNet Link
- **HSM**: Hardware Security Module
- **ACK**: Acknowledgment (Success)
- **NACK**: Negative Acknowledgment (Failure)
- **SANCTIONS_HOLD**: Transaction flagged for manual compliance review