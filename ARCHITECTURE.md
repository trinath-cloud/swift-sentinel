# SWIFT Sentinel - System Architecture

## Overview

SWIFT Sentinel is a multi-threaded Python application that simulates a Tier-1 Bank's SWIFT payment infrastructure. It uses Streamlit for the web-based dashboard interface.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Streamlit UI Layer                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ KPI Strip   │  │ Trans. Stream│  │Incident Ctr │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │         Infrastructure Health Matrix (4 Cards)             │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              Sidebar Control Panel                        │  │
│  └────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Application Core (swift_sentinel.py)         │
│                                                                   │
│  ┌──────────────────────┐  ┌─────────────────────────────────┐  │
│  │  SWIFTSimulator      │  │  Thread Manager                 │  │
│  │  - Transaction Queue │  │  - tx_generator_thread         │  │
│  │  - Incident Queue    │  │  - health_monitor_thread       │  │
│  │  - Health Metrics    │  │  - Lock-based Synchronization   │  │
│  └──────────────────────┘  └─────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────┐ │
│  │ Transaction Gen. │  │  Error Injector │  │ Health Monitor │ │
│  │ - MT103         │  │  - T27/T28       │  │ - HSM Cluster  │ │
│  │ - pacs.008      │  │  - G03           │  │ - SAG Gateway  │ │
│  │ - MT202         │  │  - H_TIMEOUT     │  │ - SAA Access   │ │
│  │                  │  │  - XSD_001       │  │ - SNL Link     │ │
│  └──────────────────┘  └──────────────────┘  └────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### Transaction Flow
```
Background Thread → Generate Transaction → Simulate Processing Steps
                                                        ↓
                                  Inject Error? (Rate-based)
                                   ↓                ↓
                                  Yes              No
                                   ↓                ↓
                             Create NACK        Create ACK
                                   ↓                ↓
                             Add to Queue      Add to Queue
                                   ↘                ↙
                                    UI Update (1s refresh)
```

### Health Monitoring Flow
```
Health Monitor Thread (1s interval)
            ↓
Update 4 Health Components
            ↓
Calculate System Health Score
            ↓
Update Historical Data (deque maxlen=60)
            ↓
UI Update (1s refresh)
```

### Incident Management Flow
```
NACK Transaction Created
            ↓
Create ErrorIncident Object
            ↓
Add to Incident Queue
            ↓
Display in Incident Command Center
            ↓
User Acknowledges
            ↓
Update Resolution Time
            ↓
Remove from Active Alerts Count
```

## Thread Architecture

### Thread 1: Transaction Generator
```python
def background_transaction_generator():
    while True:
        if simulator.running:
            simulator.create_transaction()
            interval = 60.0 / (120.0 * simulator.simulation_speed)
            time.sleep(interval)
```
- **Purpose**: Generates transactions at configurable rate
- **Base Rate**: 120 transactions/minute (2 TPS)
- **Adjustable**: 0.5x, 1x, 2x speed multipliers

### Thread 2: Health Monitor
```python
def background_health_monitor():
    while True:
        if simulator.running:
            simulator.update_health_metrics()
            time.sleep(1)
```
- **Purpose**: Updates health metrics every second
- **Components**: HSM, SAG, SAA, SNL
- **History**: Maintains 60 data points for sparkline graphs

## Data Structures

### Transaction Data Class
```python
@dataclass
class Transaction:
    timestamp: str           # ISO 8601
    uetr: str               # UUID
    mur: str                # TXN_YYYYMMDD_XXXXX
    sender_bic: str
    receiver_bic: str
    amount: float
    currency: str
    message_type: str       # MT103, pacs.008, MT202
    status: str             # ACK, NACK, SANCTIONS_HOLD, Pending
    raw_message: str        # Actual SWIFT message format
    processing_steps: List  # Validation → HSM → Network
    error_code: Optional[str]
    sanctions_hold: bool
```

### Error Incident Data Class
```python
@dataclass
class ErrorIncident:
    error_code: str
    error_description: str
    remediation_action: str
    raw_log: str
    affected_uetr: str
    affected_mur: str
    timestamp: str
    acknowledged: bool
    resolution_time: Optional[float]
```

### Health Metric Data Class
```python
@dataclass
class HealthMetric:
    name: str
    health_percent: float
    latency_ms: float
    additional_metrics: Dict
    historical_data: deque  # maxlen=60
```

## Storage Strategy

### In-Memory Storage
- **Transactions**: `deque(maxlen=500)` - Last 500 transactions
- **Incidents**: `deque(maxlen=100)` - Last 100 error incidents
- **Health History**: `deque(maxlen=60)` - 60 seconds per component

### Thread Synchronization
- **Transaction Lock**: Protects transaction queue and counters
- **Incident Lock**: Protects incident queue and error stats

### Session Persistence
- All data stored in `st.session_state`
- Lost on browser refresh (as designed for demo purposes)
- Exportable via Incident Report JSON

## Error Injection System

### Error Rates
| Mode | Errors/Minute | Probability |
|------|---------------|-------------|
| Low  | 1/min         | 0.83% per txn |
| Normal | 2/min       | 1.67% per txn |
| High | 5/min         | 4.17% per txn |

### Error Selection Algorithm
```python
error_roll = random.random()
error_threshold = (error_rate / 60.0) / 2.0
if error_roll < error_threshold:
    error_code = random.choice(list(ERROR_TYPES.keys()))
```

## SWIFT Message Generation

### MT103 Format
```
{1:f01}MT103{2:I103}BANKBEBBXXX{3:N}{4:
:20:TXN_20260130_12345
:23B:CRED
:32A:250131USD50000.00
:50K:/1234567890
SENDER NAME
:59:/GB82WEST12345698765432
RECEIVER NAME
-}
```

### pacs.008 Format (ISO 20022 XML)
```xml
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.07">
    <FIToFICstmrCdtTrf>
        <GrpHdr>
            <MsgId>MSG20260130120000</MsgId>
            <CreDtTm>2026-01-30T12:00:00</CreDtTm>
            <NbOfTxs>1</NbOfTxs>
        </GrpHdr>
        <CdtTrfTxInf>
            <PmtId>
                <EndToEndId>550E8400-E29B-41D4-A716-446655440000</EndToEndId>
            </PmtId>
            <Amt>
                <InstdAmt Ccy="USD">50000.00</InstdAmt>
            </Amt>
        </CdtTrfTxInf>
    </FIToFICstmrCdtTrf>
</Document>
```

## Performance Considerations

### Throughput Targets
- **Normal Mode**: 2 TPS (120 transactions/minute)
- **Fast Mode**: 4 TPS (240 transactions/minute)
- **Slow Mode**: 1 TPS (60 transactions/minute)

### Latency Simulation
- **Validation**: 50-200ms (configurable by system mode)
- **HSM Signing**: 30-150ms
- **Network**: 20-120ms
- **Total Processing**: 100-470ms per transaction

### UI Refresh Rate
- **KPI Metrics**: 1 second
- **Transaction Table**: 1 second
- **Health Cards**: 1 second
- **Sparkline Graphs**: 1 second

## Security Considerations

- No actual SWIFT network connections (simulation only)
- No real financial data (randomly generated)
- HSM operations are simulated (no actual cryptographic signing)
- BIC validation is mocked (no SWIFTRef directory queries)

## Extension Points

### Adding New Message Types
1. Add to `MESSAGE_TYPES` tuple
2. Implement `_generate_[type]()` method
3. Add to `generate_message_type()` random selection

### Adding New Error Types
1. Add to `ERROR_TYPES` dictionary
2. Add to `REMEDIATION_ACTIONS` dictionary
3. Implement log format in `_generate_error_log()`

### Adding New Health Components
1. Create new `HealthMetric` instance
2. Add to `update_health_metrics()` method
3. Add to `render_infrastructure_health()` display
4. Update `get_system_health_score()` calculation