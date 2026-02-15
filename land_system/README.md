# 🏛️ Kanpur Land Transparency & Verification System

A blockchain-powered land registry and property verification system developed for the Kanpur Development Authority (KDA). This system provides transparent, tamper-proof land records management with cryptographic integrity guarantees.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Flask](https://img.shields.io/badge/Flask-3.0.0-green)
![Blockchain](https://img.shields.io/badge/Blockchain-SHA--256-orange)

---

## 📋 Table of Contents

- [Features](#features)
- [How the Blockchain Works](#how-the-blockchain-works)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Security Features](#security-features)
- [Project Structure](#project-structure)

---

## ✨ Features

### 🔍 Public Features
- **Multi-Search Property Verification**: Search by Gata Number, Registry Number, Owner Name, Aadhaar, or Address
- **Real-time Verification Status**: Instant property ownership and status verification
- **QR Code Generation**: Generate verifiable QR codes for property records
- **PDF Report Generation**: Download official property verification certificates
- **Ownership Timeline**: View complete ownership transfer history
- **Dispute Status Tracking**: Monitor property dispute status and resolution

### 👨‍💼 Admin Features
- **Comprehensive Dashboard**: Real-time statistics and system health monitoring
- **Property Management**: Add, update, and delete property records
- **Digital Land Ledger Register**: Government-style blockchain explorer with chronological entries
- **Blockchain Validation**: Full-chain cryptographic integrity verification
- **Audit Trail**: Complete activity logging with officer tracking
- **Blockchain Explorer**: Visual representation of the entire property chain
- **Ownership Transfer Management**: Record and verify property transfers
- **Dispute Resolution Tools**: Flag and resolve property disputes

### 🔐 Blockchain Features
- **Immutable Records**: SHA-256 cryptographic hashing for tamper-proof records
- **Chain Validation**: Automatic integrity verification for all transactions
- **Genesis Block**: Secure foundation block for the entire chain
- **Property-Specific Chains**: Track individual property history across blocks
- **Hash Linking**: Each block cryptographically linked to previous block
- **Data Integrity Verification**: Detect any unauthorized modifications

---

## 🔗 How the Blockchain Works

### Blockchain Fundamentals

This system implements a **private, permissioned blockchain** specifically designed for land registry management. Unlike public cryptocurrencies, this blockchain focuses on **data integrity** and **audit transparency** rather than decentralized consensus.

### Core Components

#### 1. **Block Structure**
Each block in the chain contains:
```json
{
  "index": 1,
  "timestamp": "2026-02-15 10:30:45",
  "property_id": "P001",
  "action": "CREATED",
  "data_hash": "SHA-256 hash of property data",
  "previous_hash": "Hash of previous block",
  "current_hash": "SHA-256 hash of this block"
}
```

#### 2. **Genesis Block**
- The **first block** in the chain
- Property ID: `GENESIS`
- Previous hash: `0` (no predecessor)
- Establishes the foundation for all subsequent blocks
- Created automatically when the system initializes

#### 3. **Hash Chain Mechanism**

**Hash Calculation Formula:**
```
current_hash = SHA256(
    index + 
    timestamp + 
    property_id + 
    action + 
    data_hash + 
    previous_hash
)
```

**Chain Linking:**
```
Block 0 (Genesis)
    ↓ current_hash
Block 1 (P001)
    ↓ current_hash  
Block 2 (P002)
    ↓ current_hash
Block 3 (P001 - Transfer)
    ...
```

Each block's `previous_hash` **must match** the `current_hash` of the previous block, creating an unbreakable cryptographic chain.

#### 4. **Data Integrity Verification**

The system uses **two levels of hashing**:

1. **Data Hash**: Hash of the actual property data (owner, area, address, etc.)
2. **Block Hash**: Hash of the entire block structure

**Verification Process:**
```python
# Step 1: Hash the property data
data_hash = SHA256(property_json_string)

# Step 2: Store data hash in block
block['data_hash'] = data_hash

# Step 3: Hash the entire block
block['current_hash'] = SHA256(block_content)

# Step 4: Link to previous block
block['previous_hash'] = previous_block['current_hash']
```

### How Tampering is Detected

**Scenario 1: Property Data Modified**
- When property data changes, its `data_hash` changes
- The stored `data_hash` in the blockchain won't match
- System flags: **"Property data tampered"**

**Scenario 2: Block Modified**
- Changing any block field changes its `current_hash`
- The next block's `previous_hash` won't match
- System flags: **"Chain integrity broken"**

**Scenario 3: Hash Recalculation Attempted**
- Recalculating all hashes forward would require:
  - Access to the blockchain storage (secured)
  - Modifying JSON files (audit logged)
  - Updating all subsequent blocks
- Digital signatures and timestamps make this traceable

### Blockchain Operations

#### **Adding a Property (New Block)**
```
1. Create property record in properties.json
2. Calculate data hash: SHA256(property_data)
3. Get previous block's current_hash
4. Create new block with:
   - index = last_block.index + 1
   - timestamp = current_time
   - property_id = new_property_id
   - action = "CREATED"
   - data_hash = SHA256(property_data)
   - previous_hash = last_block.current_hash
5. Calculate current_hash = SHA256(new_block)
6. Append block to blockchain.json
7. Log audit entry
```

#### **Ownership Transfer (New Block)**
```
1. Update property ownership in properties.json
2. Add ownership record to ownership_history.json
3. Calculate new data hash
4. Create transfer block with action = "OWNERSHIP_TRANSFERRED"
5. Link to previous block
6. Append to chain
```

#### **Chain Validation**
```
1. Start from Genesis block (index 0)
2. For each subsequent block:
   a. Recalculate current_hash
   b. Compare with stored current_hash
   c. Check if previous_hash matches previous block's current_hash
   d. Verify data_hash against actual property data
3. Report any mismatches as integrity violations
```

### Why This Design?

**Advantages:**
- ✅ **Tamper Detection**: Any modification is immediately detectable
- ✅ **Complete Audit Trail**: Every change is permanently recorded
- ✅ **Cryptographic Security**: SHA-256 provides strong integrity guarantees
- ✅ **Ownership History**: Complete timeline of property transfers
- ✅ **Dispute Resolution**: Immutable evidence for legal proceedings
- ✅ **Government Compliance**: Meets transparency and accountability standards

**Design Choices:**
- **Private Blockchain**: Only authorized KDA officers can add blocks
- **No Mining**: Eliminates energy waste and complexity
- **JSON Storage**: Simple, human-readable, and backup-friendly
- **SHA-256 Hashing**: Industry-standard cryptographic algorithm
- **Sequential Indexing**: Easy to verify chronological order

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Flask Web Application                   │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │   Public     │  │    Admin     │  │   Blockchain    │  │
│  │  Verification│  │   Dashboard  │  │     Ledger      │  │
│  └──────────────┘  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                    Backend Modules                          │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ blockchain.py│  │   utils.py   │  │    app.py       │  │
│  │ (SHA-256)    │  │  (PDF/QR)    │  │   (Routes)      │  │
│  └──────────────┘  └──────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                   Data Storage (JSON)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ properties   │  │ blockchain   │  │ ownership_      │  │
│  │   .json      │  │   .json      │  │  history.json   │  │
│  └──────────────┘  └──────────────┘  └─────────────────┘  │
│  ┌─────────────────────────────────────────────────────┐  │
│  │              audit_logs.json                         │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---
