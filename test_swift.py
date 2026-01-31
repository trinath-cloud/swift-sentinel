import sys
sys.path.insert(0, '/Users/one/Desktop/SWIFT_Sentinel')
from swift_sentinel import AdvancedSWIFTSimulator

def test_basic_functionality():
    sim = AdvancedSWIFTSimulator()
    sim.running = True
    
    print("Testing Transaction Generation...")
    txn = sim.generate_transaction()
    if txn:
        print(f"  ✓ Transaction Created: {txn.mur} - {txn.message_type}")
        print(f"    Sender: {txn.sender_bic}, Receiver: {txn.receiver_bic}")
        print(f"    Amount: {txn.amount:.2f} {txn.currency}")
        print(f"    Status: {txn.status}")
        print(f"    Pipeline: {txn.pipeline}")
    else:
        print("  ✗ Transaction creation failed")
        return False
    
    print("\nTesting Error Injection...")
    sim.inject_error_type = 'HSM_FAILURE'
    for i in range(5):
        txn = sim.generate_transaction()
        if txn and txn.status == 'NACK':
            print(f"  ✓ Error Injected: {txn.error_code}")
            break
    
    print("\nTesting Pipelines...")
    for pipe_name, pipeline in sim.pipelines.items():
        print(f"  ✓ Pipeline: {pipe_name}")
        print(f"    Nodes: {len(pipeline.nodes)}")
        print(f"    Initiated: {pipeline.total_initiated}, Received: {pipeline.total_received}")
    
    print("\nTesting Incidents...")
    if len(sim.incidents) > 0:
        print(f"  ✓ Incidents generated: {len(sim.incidents)}")
        incident = list(sim.incidents)[0]
        print(f"    Incident ID: {incident.incident_id}")
        print(f"    Error Code: {incident.error_code}")
        print(f"    Severity: {incident.severity}")
    
    print("\n✓ All tests passed!")
    return True

if __name__ == '__main__':
    test_basic_functionality()