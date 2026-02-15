import json
import hashlib
import qrcode
import io
import base64
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.pdfgen import canvas


def load_json_file(filename):
    """Load data from JSON file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return [] if filename.endswith('.json') else {}
    except json.JSONDecodeError:
        return [] if filename.endswith('.json') else {}


def save_json_file(filename, data):
    """Save data to JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def search_property(properties, search_term, search_type):
    """Search for a property by various identifiers"""
    search_term = str(search_term).strip()
    
    for prop in properties:
        if search_type == 'gata' and str(prop.get('gata_number', '')).strip() == search_term:
            return prop
        elif search_type == 'khasra' and str(prop.get('khasra_number', '')).strip() == search_term:
            return prop
        elif search_type == 'khata' and str(prop.get('khata_number', '')).strip() == search_term:
            return prop
        elif search_type == 'khatauni' and str(prop.get('khatauni_number', '')).strip() == search_term:
            return prop
        elif search_type == 'registry' and str(prop.get('registry_id', '')).strip() == search_term:
            return prop
        elif search_type == 'id' and str(prop.get('id', '')).strip() == search_term:
            return prop
    
    return None


def generate_qr_code(data):
    """Generate QR code and return as base64 string"""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"


def generate_property_hash(property_data):
    """Generate SHA-256 hash of property data"""
    # Create a copy without certain fields that shouldn't affect the hash
    hash_data = {k: v for k, v in property_data.items() if k not in ['timestamp']}
    property_string = json.dumps(hash_data, sort_keys=True)
    return hashlib.sha256(property_string.encode()).hexdigest()


def log_audit(officer_id, action, property_id, details=""):
    """Log an audit entry"""
    audit_logs = load_json_file('data/audit_logs.json')
    
    log_entry = {
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'officer_id': officer_id,
        'action': action,
        'property_id': property_id,
        'details': details
    }
    
    audit_logs.append(log_entry)
    save_json_file('data/audit_logs.json', audit_logs)
    
    return log_entry


def get_verification_status(property_data, blockchain_result):
    """Determine overall verification status"""
    if blockchain_result['status'] == 'TAMPERED':
        return {
            'status': 'CRITICAL',
            'label': 'TAMPER ALERT',
            'color': '#d32f2f',
            'message': 'Data integrity compromised'
        }
    
    if property_data.get('dispute_flag'):
        return {
            'status': 'DISPUTED',
            'label': 'DISPUTED',
            'color': '#f44336',
            'message': 'Property is under dispute'
        }
    
    if property_data.get('approval_status') == 'Pending':
        return {
            'status': 'PENDING',
            'label': 'PENDING',
            'color': '#ff9800',
            'message': 'Approval pending'
        }
    
    if blockchain_result['verified']:
        return {
            'status': 'VERIFIED',
            'label': 'VERIFIED',
            'color': '#4caf50',
            'message': 'Property verified successfully'
        }
    
    return {
        'status': 'UNKNOWN',
        'label': 'UNKNOWN',
        'color': '#9e9e9e',
        'message': 'Status unknown'
    }


def generate_pdf_report(property_data, blockchain_result, ownership_history, filename):
    """Generate a comprehensive PDF report"""
    doc = SimpleDocTemplate(filename, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#7A1F1F'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#7A1F1F'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    # Title
    story.append(Paragraph("Land Verification Report", title_style))
    story.append(Paragraph("Kanpur Land Transparency & Verification System", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Verification Status
    story.append(Paragraph("Verification Status", heading_style))
    status = get_verification_status(property_data, blockchain_result)
    status_data = [
        ['Status:', status['label']],
        ['Verified On:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
        ['Blockchain Status:', blockchain_result['status']]
    ]
    status_table = Table(status_data, colWidths=[2*inch, 4*inch])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F4E9D8')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    story.append(status_table)
    story.append(Spacer(1, 20))
    
    # Property Details
    story.append(Paragraph("Property Details", heading_style))
    property_details = [
        ['Property ID:', property_data.get('id', 'N/A')],
        ['Property Type:', property_data.get('property_type', 'N/A')],
        ['Gata Number:', str(property_data.get('gata_number', 'N/A'))],
        ['Khasra Number:', str(property_data.get('khasra_number', 'N/A'))],
        ['Khata Number:', str(property_data.get('khata_number', 'N/A'))],
        ['Khatauni Number:', str(property_data.get('khatauni_number', 'N/A'))],
        ['Owner Name:', property_data.get('owner_name', 'N/A')],
        ['Area (sq.m):', str(property_data.get('area_sq_m', 'N/A'))],
        ['Land Use Type:', property_data.get('land_use_type', 'N/A')],
        ['Registry ID:', property_data.get('registry_id', 'N/A')],
        ['Approval Status:', property_data.get('approval_status', 'N/A')],
        ['Construction Status:', property_data.get('construction_status', 'N/A')],
        ['Dispute Flag:', 'Yes' if property_data.get('dispute_flag') else 'No']
    ]
    
    property_table = Table(property_details, colWidths=[2*inch, 4*inch])
    property_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F4E9D8')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    story.append(property_table)
    story.append(Spacer(1, 20))
    
    # Blockchain Information
    if blockchain_result.get('verified'):
        story.append(Paragraph("Blockchain Verification", heading_style))
        blockchain_data = [
            ['Transaction ID:', blockchain_result.get('transaction_id', 'N/A')],
            ['Block Index:', str(blockchain_result.get('block_index', 'N/A'))],
            ['Timestamp:', blockchain_result.get('timestamp', 'N/A')],
            ['Status:', blockchain_result.get('status', 'N/A')]
        ]
        blockchain_table = Table(blockchain_data, colWidths=[2*inch, 4*inch])
        blockchain_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F4E9D8')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(blockchain_table)
        story.append(Spacer(1, 20))
    
    # Ownership History
    if ownership_history:
        story.append(Paragraph("Ownership History", heading_style))
        history_data = [['Date', 'Owner', 'Transaction Type']]
        for entry in ownership_history[-5:]:  # Last 5 entries
            history_data.append([
                entry.get('date', 'N/A'),
                entry.get('owner_name', 'N/A'),
                entry.get('transaction_type', 'N/A')
            ])
        
        history_table = Table(history_data, colWidths=[2*inch, 2.5*inch, 1.5*inch])
        history_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7A1F1F')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(history_table)
    
    # Build PDF
    doc.build(story)
    return filename


def sanitize_input(input_string):
    """Sanitize user input to prevent injection"""
    if not input_string:
        return ""
    
    # Remove potentially harmful characters
    sanitized = str(input_string).strip()
    # Remove special characters except alphanumeric, dash, and underscore
    sanitized = ''.join(c for c in sanitized if c.isalnum() or c in ['-', '_', ' '])
    
    return sanitized
