import hashlib
import time
import json

class SmartContract:
    def __init__(self, creator, code, initial_balance=0):
        self.address = self._generate_address(creator, code)
        self.creator = creator
        self.code = code  # Simple string-based "code"
        self.balance = initial_balance
        self.state = {}  # Contract storage
        self.created_at = time.time()
        self.executions = []
    
    def _generate_address(self, creator, code):
        data = f"{creator}{code}{time.time()}"
        return "0x" + hashlib.sha256(data.encode()).hexdigest()[:40]
    
    def execute(self, caller, function_name, params=None, value=0):
        # Simplified execution engine
        execution = {
            "caller": caller,
            "function": function_name,
            "params": params or {},
            "value": value,
            "timestamp": time.time()
        }
        
        result = self._run_function(function_name, params, caller, value)
        execution["result"] = result
        self.executions.append(execution)
        
        return result
    
    def _run_function(self, func_name, params, caller, value):
        # Demo functions
        if func_name == "store":
            key = params.get("key")
            val = params.get("value")
            self.state[key] = val
            return {"status": "stored", "key": key, "value": val}
        
        elif func_name == "transfer":
            to = params.get("to")
            amount = params.get("amount", 0)
            if self.balance >= amount:
                self.balance -= amount
                return {"status": "transferred", "to": to, "amount": amount}
            return {"status": "failed", "reason": "insufficient balance"}
        
        elif func_name == "deposit":
            self.balance += value
            return {"status": "deposited", "new_balance": self.balance}
        
        elif func_name == "get_state":
            return {"state": self.state, "balance": self.balance}
        
        return {"status": "unknown_function"}


class ContractPlatform:
    def __init__(self):
        self.contracts = {}
    
    def deploy(self, creator, code, initial_balance=0):
        contract = SmartContract(creator, code, initial_balance)
        self.contracts[contract.address] = contract
        print(f"Contract deployed at: {contract.address}")
        return contract.address
    
    def call_contract(self, contract_address, caller, function, params=None, value=0):
        contract = self.contracts.get(contract_address)
        if not contract:
            raise Exception("Contract not found")
        return contract.execute(caller, function, params, value)


if __name__ == '__main__':
    platform = ContractPlatform()
    
    # Deploy a simple storage contract
    code = """
    function store(key, value) { storage[key] = value; }
    function get(key) { return storage[key]; }
    """
    
    contract_addr = platform.deploy("Abhishek", code, initial_balance=1000)
    
    print("\n=== Interacting with Contract ===")
    
    # Deposit more funds
    result = platform.call_contract(contract_addr, "Zohaib", "deposit", value=500)
    print(f"Deposit: {result}")
    
    # Store data
    result = platform.call_contract(
        contract_addr, "Abhishek", "store", 
        {"key": "message", "value": "Hello Blockchain!"}
    )
    print(f"Store: {result}")
    
    # Check state
    result = platform.call_contract(contract_addr, "Anyone", "get_state")
    print(f"State: {result}")
    
    # Transfer from contract
    result = platform.call_contract(
        contract_addr, "Abhishek", "transfer", 
        {"to": "Zohaib", "amount": 200}
    )
    print(f"Transfer: {result}")
    
    print(f"\n=== Execution History ===")
    contract = platform.contracts[contract_addr]
    for ex in contract.executions:
        print(f"{ex['caller']} called {ex['function']} at {time.ctime(ex['timestamp'])}")
