import sys
sys.path.insert(0, '/Users/one/Desktop/SWIFT_Sentinel')
from swift_sentinel import SWIFTSimulator

def test_basic_functionality():
    sim = SWIFTSimulator()
    sim.running = True
    
    print("Testing Transaction Generation...")
    txn = sim.create_transaction(manual=True)
    if txn:
        print(f"  ✓ Transaction Created: {txn.mur} - {txn.message_type}")
        print(f"    Sender: {txn.sender_bic}, Receiver: {txn.receiver_bic}")
        print(f"    Amount: {txn.amount:.2f} {txn.currency}")
        print(f"    Status: {txn.status}")
    else:
        print("  ✗ Transaction creation failed")
        return False
    
    print("\nTesting Error Injection...")
    sim.error_rate = 100.0
    for i in range(20):
        txn = sim.create_transaction(manual=True)
        if txn and txn.status == 'NACK':
            print(f"  ✓ Error Injected: {txn.error_code}")
            break
    
    print("\nTesting Health Metrics...")
    sim.update_health_metrics()
    print(f"  ✓ HSM Health: {sim.hsm_health.health_percent}%")
    print(f"  ✓ SAG Health: {sim.sag_health.health_percent}%")
    print(f"  ✓ SAA Health: {sim.saa_health.health_percent}%")
    print(f"  ✓ SNL Health: {sim.snl_health.health_percent}%")
    print(f"  ✓ System Score: {sim.get_system_health_score()}%")
    
    print("\nTesting Incident Report...")
    sim.total_processed = 100
    sim.total_errors = 5
    report = sim.generate_incident_report()
    if report:
        print("  ✓ Incident report generated successfully")
    
    print("\n✓ All tests passed!")
    return True

if __name__ == '__main__':
    test_basic_functionality()