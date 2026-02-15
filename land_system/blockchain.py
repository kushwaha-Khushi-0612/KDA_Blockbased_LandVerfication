import hashlib
import json
from datetime import datetime


class Blockchain:
    def __init__(self, blockchain_file='data/blockchain.json'):
        self.blockchain_file = blockchain_file
        self.chain = self.load_chain()
        
        # Create genesis block if chain is empty
        if len(self.chain) == 0:
            self.create_genesis_block()
    
    def load_chain(self):
        """Load blockchain from JSON file"""
        try:
            with open(self.blockchain_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []
    
    def save_chain(self):
        """Save blockchain to JSON file"""
        with open(self.blockchain_file, 'w') as f:
            json.dump(self.chain, f, indent=2)
    
    def create_genesis_block(self):
        """Create the first block in the blockchain"""
        genesis_block = {
            'index': 0,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'property_id': 'GENESIS',
            'data_hash': '0',
            'previous_hash': '0',
            'current_hash': '0'
        }
        genesis_block['current_hash'] = self.calculate_hash(genesis_block)
        self.chain.append(genesis_block)
        self.save_chain()
    
    def calculate_hash(self, block):
        """Calculate SHA-256 hash of a block"""
        # Create a copy without current_hash for calculation
        block_copy = {k: v for k, v in block.items() if k != 'current_hash'}
        block_string = json.dumps(block_copy, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def get_last_block(self):
        """Get the last block in the chain"""
        return self.chain[-1] if self.chain else None
    
    def add_block(self, property_id, property_data, action='CREATED'):
        """Add a new block to the blockchain"""
        last_block = self.get_last_block()
        
        # Calculate hash of property data
        data_hash = hashlib.sha256(
            json.dumps(property_data, sort_keys=True).encode()
        ).hexdigest()
        
        new_block = {
            'index': last_block['index'] + 1 if last_block else 0,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'property_id': property_id,
            'action': action,
            'data_hash': data_hash,
            'previous_hash': last_block['current_hash'] if last_block else '0',
            'current_hash': ''
        }
        
        # Calculate hash for this block
        new_block['current_hash'] = self.calculate_hash(new_block)
        
        self.chain.append(new_block)
        self.save_chain()
        
        return new_block
    
    def get_property_blocks(self, property_id):
        """Get all blocks for a specific property"""
        return [block for block in self.chain if block['property_id'] == property_id]
    
    def validate_chain(self):
        """Validate the entire blockchain"""
        issues = []
        
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if current hash is correct
            calculated_hash = self.calculate_hash(current_block)
            if current_block['current_hash'] != calculated_hash:
                issues.append({
                    'block_index': i,
                    'issue': 'Block hash mismatch',
                    'property_id': current_block['property_id']
                })
            
            # Check if previous hash matches
            if current_block['previous_hash'] != previous_block['current_hash']:
                issues.append({
                    'block_index': i,
                    'issue': 'Previous hash mismatch',
                    'property_id': current_block['property_id']
                })
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'total_blocks': len(self.chain)
        }
    
    def verify_property_integrity(self, property_id, current_property_data):
        """Verify if property data matches the latest blockchain record"""
        property_blocks = self.get_property_blocks(property_id)
        
        if not property_blocks:
            return {
                'verified': False,
                'status': 'NOT_FOUND',
                'message': 'No blockchain record found for this property'
            }
        
        latest_block = property_blocks[-1]
        
        # Calculate hash of current property data
        current_hash = hashlib.sha256(
            json.dumps(current_property_data, sort_keys=True).encode()
        ).hexdigest()
        
        if current_hash == latest_block['data_hash']:
            return {
                'verified': True,
                'status': 'VERIFIED',
                'message': 'Property data integrity verified',
                'block_index': latest_block['index'],
                'timestamp': latest_block['timestamp'],
                'transaction_id': latest_block['current_hash'][:16]
            }
        else:
            return {
                'verified': False,
                'status': 'TAMPERED',
                'message': 'Property data has been modified without blockchain update',
                'block_index': latest_block['index'],
                'timestamp': latest_block['timestamp']
            }
    
    def get_chain_stats(self):
        """Get blockchain statistics"""
        property_ids = set()
        for block in self.chain:
            if block['property_id'] != 'GENESIS':
                property_ids.add(block['property_id'])
        
        return {
            'total_blocks': len(self.chain),
            'unique_properties': len(property_ids),
            'genesis_timestamp': self.chain[0]['timestamp'] if self.chain else None,
            'latest_timestamp': self.chain[-1]['timestamp'] if self.chain else None
        }
