from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
import os
import json
from datetime import datetime
from blockchain import Blockchain
from utils import (
    load_json_file, save_json_file, search_property, 
    generate_qr_code, generate_property_hash, log_audit,
    get_verification_status, generate_pdf_report, sanitize_input
)

app = Flask(__name__)
app.secret_key = 'kanpur_land_system_2026_demo_secret_key'

# Initialize Blockchain
blockchain = Blockchain('data/blockchain.json')

# Admin credentials (demo only)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'kanpur2026'


@app.route('/')
def index():
    """Home page with search functionality"""
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """Admin dashboard"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    # Load data
    properties = load_json_file('data/properties.json')
    audit_logs = load_json_file('data/audit_logs.json')
    
    # Calculate statistics
    total_properties = len(properties)
    verified_properties = len([p for p in properties if p.get('approval_status') == 'Approved'])
    disputed_properties = len([p for p in properties if p.get('dispute_flag')])
    pending_properties = len([p for p in properties if p.get('approval_status') == 'Pending'])
    
    # Property type breakdown
    property_types = {}
    for prop in properties:
        ptype = prop.get('property_type', 'Unknown')
        property_types[ptype] = property_types.get(ptype, 0) + 1
    
    # Blockchain stats
    chain_stats = blockchain.get_chain_stats()
    chain_validation = blockchain.validate_chain()
    
    # Recent audit logs
    recent_logs = sorted(audit_logs, key=lambda x: x.get('timestamp', ''), reverse=True)[:10]
    
    stats = {
        'total_properties': total_properties,
        'verified_properties': verified_properties,
        'disputed_properties': disputed_properties,
        'pending_properties': pending_properties,
        'property_types': property_types,
        'blockchain_stats': chain_stats,
        'chain_valid': chain_validation['valid'],
        'recent_logs': recent_logs
    }
    
    return render_template('dashboard.html', stats=stats, properties=properties)


@app.route('/verify', methods=['POST'])
def verify_property():
    """Verify a property by search criteria"""
    data = request.get_json()
    
    search_value = sanitize_input(data.get('search_value', ''))
    search_type = data.get('search_type', 'gata')
    
    if not search_value:
        return jsonify({'error': 'Search value is required'}), 400
    
    # Load properties
    properties = load_json_file('data/properties.json')
    
    # Search for property
    property_data = search_property(properties, search_value, search_type)
    
    if not property_data:
        return jsonify({'error': 'Property not found'}), 404
    
    # Verify blockchain integrity
    blockchain_result = blockchain.verify_property_integrity(
        property_data['id'], 
        property_data
    )
    
    # If property not in blockchain, add it
    if blockchain_result['status'] == 'NOT_FOUND':
        blockchain.add_block(property_data['id'], property_data, 'CREATED')
        blockchain_result = blockchain.verify_property_integrity(
            property_data['id'], 
            property_data
        )
    
    # Get ownership history
    ownership_history = load_json_file('data/ownership_history.json')
    property_history = [
        h for h in ownership_history 
        if h.get('property_id') == property_data['id']
    ]
    
    # Determine overall status
    verification_status = get_verification_status(property_data, blockchain_result)
    
    # Generate QR code
    qr_data = f"Property ID: {property_data['id']}\nRegistry: {property_data.get('registry_id')}\nOwner: {property_data.get('owner_name')}"
    qr_code = generate_qr_code(qr_data)
    
    # Log verification
    log_audit('SYSTEM', 'Property Verified', property_data['id'], f'Searched by {search_type}: {search_value}')
    
    return jsonify({
        'property': property_data,
        'blockchain': blockchain_result,
        'status': verification_status,
        'ownership_history': property_history,
        'qr_code': qr_code
    })


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username', '')
        password = data.get('password', '')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        else:
            return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
    
    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    return redirect(url_for('index'))


@app.route('/admin/add_property', methods=['POST'])
def add_property():
    """Add a new property"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    # Load existing properties
    properties = load_json_file('data/properties.json')
    
    # Generate new property ID
    max_id = max([int(p['id'][1:]) for p in properties] + [0])
    new_id = f'P{str(max_id + 1).zfill(3)}'
    
    # Create new property
    new_property = {
        'id': new_id,
        'property_type': data.get('property_type'),
        'gata_number': data.get('gata_number'),
        'khasra_number': data.get('khasra_number'),
        'khata_number': data.get('khata_number'),
        'khatauni_number': data.get('khatauni_number'),
        'owner_name': data.get('owner_name'),
        'area_sq_m': float(data.get('area_sq_m', 0)),
        'land_use_type': data.get('land_use_type'),
        'registry_id': data.get('registry_id'),
        'approval_status': data.get('approval_status', 'Pending'),
        'construction_status': data.get('construction_status', 'Not Started'),
        'dispute_flag': data.get('dispute_flag', False),
        'latitude': float(data.get('latitude', 26.4499)),
        'longitude': float(data.get('longitude', 80.3319))
    }
    
    # Add to properties
    properties.append(new_property)
    save_json_file('data/properties.json', properties)
    
    # Add to blockchain
    blockchain.add_block(new_id, new_property, 'CREATED')
    
    # Add ownership history
    ownership_history = load_json_file('data/ownership_history.json')
    ownership_history.append({
        'property_id': new_id,
        'owner_name': new_property['owner_name'],
        'transaction_type': 'New Registration',
        'date': datetime.now().strftime('%Y-%m-%d'),
        'registry_id': new_property['registry_id']
    })
    save_json_file('data/ownership_history.json', ownership_history)
    
    # Log action
    log_audit(
        session.get('admin_username', 'admin'),
        'Property Added',
        new_id,
        f'New property registered: {new_property["registry_id"]}'
    )
    
    return jsonify({'success': True, 'property_id': new_id})


@app.route('/admin/edit_property/<property_id>', methods=['POST'])
def edit_property(property_id):
    """Edit an existing property"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    # Load properties
    properties = load_json_file('data/properties.json')
    
    # Find and update property
    for i, prop in enumerate(properties):
        if prop['id'] == property_id:
            # Update fields
            properties[i].update({
                'property_type': data.get('property_type', prop['property_type']),
                'owner_name': data.get('owner_name', prop['owner_name']),
                'area_sq_m': float(data.get('area_sq_m', prop['area_sq_m'])),
                'approval_status': data.get('approval_status', prop['approval_status']),
                'construction_status': data.get('construction_status', prop['construction_status']),
                'dispute_flag': data.get('dispute_flag', prop['dispute_flag'])
            })
            
            # Save properties
            save_json_file('data/properties.json', properties)
            
            # Add to blockchain
            blockchain.add_block(property_id, properties[i], 'UPDATED')
            
            # Log action
            log_audit(
                session.get('admin_username', 'admin'),
                'Property Updated',
                property_id,
                f'Property details modified'
            )
            
            return jsonify({'success': True})
    
    return jsonify({'error': 'Property not found'}), 404


@app.route('/admin/transfer_ownership', methods=['POST'])
def transfer_ownership():
    """Transfer property ownership"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    property_id = data.get('property_id')
    new_owner = data.get('new_owner')
    transaction_type = data.get('transaction_type', 'Transfer')
    new_registry = data.get('registry_id')
    
    # Load properties
    properties = load_json_file('data/properties.json')
    
    # Find and update property
    for i, prop in enumerate(properties):
        if prop['id'] == property_id:
            old_owner = prop['owner_name']
            properties[i]['owner_name'] = new_owner
            properties[i]['registry_id'] = new_registry
            
            # Save properties
            save_json_file('data/properties.json', properties)
            
            # Add to blockchain
            blockchain.add_block(property_id, properties[i], 'OWNERSHIP_TRANSFERRED')
            
            # Add ownership history
            ownership_history = load_json_file('data/ownership_history.json')
            ownership_history.append({
                'property_id': property_id,
                'owner_name': new_owner,
                'transaction_type': transaction_type,
                'date': datetime.now().strftime('%Y-%m-%d'),
                'registry_id': new_registry
            })
            save_json_file('data/ownership_history.json', ownership_history)
            
            # Log action
            log_audit(
                session.get('admin_username', 'admin'),
                'Ownership Transferred',
                property_id,
                f'From {old_owner} to {new_owner}'
            )
            
            return jsonify({'success': True})
    
    return jsonify({'error': 'Property not found'}), 404


@app.route('/admin/flag_dispute', methods=['POST'])
def flag_dispute():
    """Flag or unflag a property dispute"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    property_id = data.get('property_id')
    dispute_status = data.get('dispute_flag', True)
    
    # Load properties
    properties = load_json_file('data/properties.json')
    
    # Find and update property
    for i, prop in enumerate(properties):
        if prop['id'] == property_id:
            properties[i]['dispute_flag'] = dispute_status
            
            # Save properties
            save_json_file('data/properties.json', properties)
            
            # Add to blockchain
            blockchain.add_block(property_id, properties[i], 'DISPUTE_FLAGGED' if dispute_status else 'DISPUTE_RESOLVED')
            
            # Log action
            log_audit(
                session.get('admin_username', 'admin'),
                'Dispute Flag Updated',
                property_id,
                f'Dispute flag set to {dispute_status}'
            )
            
            return jsonify({'success': True})
    
    return jsonify({'error': 'Property not found'}), 404


@app.route('/admin/validate_chain', methods=['GET'])
def validate_blockchain():
    """Validate blockchain integrity"""
    if 'admin_logged_in' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    validation_result = blockchain.validate_chain()
    
    # Log action
    log_audit(
        session.get('admin_username', 'admin'),
        'Blockchain Validated',
        'SYSTEM',
        f'Chain validity: {validation_result["valid"]}'
    )
    
    return jsonify(validation_result)


@app.route('/download_report/<property_id>')
def download_report(property_id):
    """Generate and download PDF report"""
    # Load property data
    properties = load_json_file('data/properties.json')
    property_data = next((p for p in properties if p['id'] == property_id), None)
    
    if not property_data:
        return "Property not found", 404
    
    # Get blockchain verification
    blockchain_result = blockchain.verify_property_integrity(property_id, property_data)
    
    # Get ownership history
    ownership_history = load_json_file('data/ownership_history.json')
    property_history = [
        h for h in ownership_history 
        if h.get('property_id') == property_id
    ]
    
    # Generate PDF
    filename = f'reports/property_report_{property_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    generate_pdf_report(property_data, blockchain_result, property_history, filename)
    
    # Log action
    log_audit('SYSTEM', 'Report Generated', property_id)
    
    return send_file(filename, as_attachment=True)


@app.route('/api/properties')
def api_properties():
    """API endpoint to get all properties"""
    properties = load_json_file('data/properties.json')
    return jsonify(properties)


@app.route('/api/property/<property_id>')
def api_property(property_id):
    """API endpoint to get a specific property"""
    properties = load_json_file('data/properties.json')
    property_data = next((p for p in properties if p['id'] == property_id), None)
    
    if property_data:
        return jsonify(property_data)
    else:
        return jsonify({'error': 'Property not found'}), 404


@app.route('/api/blockchain/stats')
def api_blockchain_stats():
    """API endpoint for blockchain statistics"""
    stats = blockchain.get_chain_stats()
    validation = blockchain.validate_chain()
    
    return jsonify({
        'stats': stats,
        'validation': validation
    })


@app.route('/ledger')
def ledger():
    """Digital Land Ledger Register - Main View"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    # Get all blocks
    blocks = blockchain.chain
    
    # Get statistics
    stats = blockchain.get_chain_stats()
    validation = blockchain.validate_chain()
    
    # Load properties for reference
    properties = load_json_file('data/properties.json')
    property_map = {p['id']: p for p in properties}
    
    # Enrich blocks with property info
    enriched_blocks = []
    for block in blocks:
        enriched_block = block.copy()
        if block['property_id'] != 'GENESIS' and block['property_id'] in property_map:
            prop = property_map[block['property_id']]
            enriched_block['owner_name'] = prop.get('owner_name', 'Unknown')
            enriched_block['property_type'] = prop.get('property_type', 'Unknown')
        else:
            enriched_block['owner_name'] = 'System'
            enriched_block['property_type'] = 'Genesis Block'
        enriched_blocks.append(enriched_block)
    
    return render_template('ledger.html', 
                         blocks=enriched_blocks, 
                         stats=stats, 
                         validation=validation)


@app.route('/ledger/property/<property_id>')
def property_ledger(property_id):
    """Property-specific blockchain history"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    # Load property
    properties = load_json_file('data/properties.json')
    property_data = next((p for p in properties if p['id'] == property_id), None)
    
    if not property_data:
        return "Property not found", 404
    
    # Get property blocks
    property_blocks = blockchain.get_property_blocks(property_id)
    
    # Validate property chain
    chain_validation = blockchain.verify_property_integrity(property_id, property_data)
    
    # Get ownership history
    ownership_history = load_json_file('data/ownership_history.json')
    property_history = [h for h in ownership_history if h.get('property_id') == property_id]
    
    return render_template('property_ledger.html',
                         property=property_data,
                         blocks=property_blocks,
                         validation=chain_validation,
                         ownership_history=property_history)


@app.route('/ledger/validate')
def chain_validation():
    """Full blockchain validation page"""
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    
    from datetime import datetime
    
    validation = blockchain.validate_chain()
    
    # Build detailed block validation info
    validated_blocks = []
    for i, block in enumerate(blockchain.chain):
        # Check hash validity
        calculated_hash = blockchain.calculate_hash(block)
        hash_valid = block['current_hash'] == calculated_hash
        
        # Check chain link validity
        chain_valid = True
        if i > 0:
            previous_block = blockchain.chain[i - 1]
            chain_valid = block['previous_hash'] == previous_block['current_hash']
        
        validated_blocks.append({
            'index': block['index'],
            'property_id': block['property_id'],
            'timestamp': block['timestamp'],
            'hash_valid': hash_valid,
            'chain_valid': chain_valid,
            'valid': hash_valid and chain_valid
        })
    
    # Build complete result object
    result = {
        'valid': validation['valid'],
        'issues': validation.get('issues', []),
        'total_blocks': validation['total_blocks'],
        'valid_blocks': sum(1 for b in validated_blocks if b['valid']),
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'blocks': validated_blocks
    }
    
    return render_template('chain_validation.html', result=result)


if __name__ == '__main__':
    # Ensure data directory exists
    os.makedirs('data', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    print("=" * 60)
    print("Kanpur Land Transparency & Verification System")
    print("=" * 60)
    print(f"Server starting at: http://localhost:5000")
    print(f"Admin Panel: http://localhost:5000/admin/login")
    print(f"Username: {ADMIN_USERNAME}")
    print(f"Password: {ADMIN_PASSWORD}")
    print("=" * 60)
    
    app.run(debug=True, port=5000)
