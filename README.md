**Locker Subsystem**

### 1. Client Management
**Trigger**: Client registration request, update request, or admin action.  
**Inputs**: Personal/company data (CNP/CUI, name, address, contact), documents.  
**Outputs**: Created/updated Client record, confirmation notification.  
**RACI**: Responsible: Client / Client Portal | Accountable: Operations Admin | Consulted: Finance | Informed: System / Marketing

**Subprocesses**:
- **1.1 Register / Update Client**
  - **Work Items**:
    - Create client registration form in web/mobile app (individual & legal entity flows)
    - Implement CNP/CUI uniqueness validation + duplicate check service
    - Build client profile CRUD API endpoints with audit logging
    - Add document upload for legal entity verification (KYC)
    - Implement client deactivation/reactivation workflow
    - Create admin dashboard for bulk client import/export

  - **Data Mappings**:
    - **Inputs**: `client_type`, `cnp_cui`, `name`, `address`, `phone_number`, `email` (from user form)
    - **Outputs**:
      - Creates/Updates **CLIENT**: `client_code` (generated), `client_type`, `cnp_cui`, `name`, `address`, `phone_number`, `email`, `active`, `created_at`
      - Creates **NOTIFICATION** (confirmation)

- **1.2 Manage Client Preferences**
  - **Work Items**:
    - Develop notification preference settings UI
    - Store and retrieve client communication preferences
    - Add saved recipient templates feature

  - **Data Mappings**:
    - **Inputs**: Client preferences, notification settings
    - **Outputs**: Updates **CLIENT** (extended preferences if added); Creates **NOTIFICATION** records


### 2. Contract & Locker Management
**Trigger**: New locker installation, contract signing request, or contract renewal.  
**Inputs**: Contract details, client information, locker specifications.  
**Outputs**: Signed contract, linked Locker record, configured compartments & payment methods.  
**RACI**: Responsible: Operations Admin | Accountable: Business Owner / Legal | Consulted: Finance, Client | Informed: Maintenance Team

**Subprocesses**:
- **2.1 Create / Manage Contract**
  - **Work Items**:
    - Build contract creation wizard (Purchase vs Lease branching)
    - Implement sub-detail tables logic (PurchaseContractDetail / LeaseContractDetail)
    - Develop contract status workflow engine (Draft → Active → Terminated)
    - Create digital signing integration (e.g., DocuSign or internal e-signature)
    - Add contract termination and penalty calculation logic

  - **Data Mappings**:
    - **Inputs**: `client_code`, `contract_type`, `signing_date`
    - **Outputs**:
      - Creates **CONTRACT**: `contract_number` (generated), `contract_type`, `signing_date`, `client_code`, `status`, `created_at`
      - Creates **PURCHASE_CONTRACT_DETAIL** (if purchase): `cadastral_number`, `purchase_value`, `ownership_transfer_date`
      - Creates **LEASE_CONTRACT_DETAIL** (if lease): `rental_start_date`, `rental_end_date`, `monthly_rental_value`, `notice_period_days`
      - Creates **PAYMENT** records for initial fees

- **2.2 Manage Locker**
  - **Work Items**:
    - Develop locker registration UI with GPS coordinates
    - Implement placement_start_date / placement_end_date validation
    - Build locker-contract linkage and status management
    - Create operational status transition rules and alerts

  - **Data Mappings**:
    - **Inputs**: `contract_number`, location data, dates
    - **Outputs**:
      - Creates/Updates **LOCKER**: `locker_code`, `address`, `latitude`, `longitude`, `placement_start_date`, `placement_end_date`, `contract_number`, `operational_status`, `created_at`
      - Creates **LOCKER_PAYMENT_METHOD** entries

- **2.3 Manage Compartment**
  - **Work Items**:
    - Design compartment configuration interface (type, max weight/volume)
    - Implement composite key handling (locker_code + compartment_number)
    - Build compartment status monitoring service

  - **Data Mappings**:
    - **Inputs**: `locker_code`, compartment specs
    - **Outputs**:
      - Creates **COMPARTMENT**: `locker_code`, `compartment_number`, `compartment_type`, `status`, `max_weight_kg`, `max_volume_liters`


### 3. Parcel Lifecycle Management (Core)
**Trigger**: Client creates shipment request.  
**Inputs**: Parcel details (weight, dimensions, refundable value), sender & recipient info.  
**Outputs**: AWB code, reserved compartment, notifications, updated Parcel record.  
**RACI**: Responsible: Parcel Service / Client App | Accountable: Operations Admin | Consulted: Pricing Engine, Locker Service | Informed: Sender, Recipient, Courier

**Subprocesses**:
- **3.1 Create Parcel**
  - **Work Items**:
    - Build parcel creation API and UI with real-time validation
    - Implement AWB code generation (unique, traceable format)
    - Integrate weight/size compatibility rules
    - Add photo upload for parcel evidence

  - **Data Mappings**:
    - **Inputs**: `sender_client_code`, recipient details, `weight_kg`, `refundable_value`, `shipping_fee`
    - **Outputs**:
      - Creates **RECIPIENT** (if new): `recipient_id`, `full_name`, `phone_number`, `email`, `pickup_code_hash`
      - Creates **PARCEL**: `awb_code` (generated), `refundable_value`, `shipping_fee`, `sender_client_code`, `recipient_id`, `status` (CREATED), `weight_kg`, `created_at`

- **3.2 Assign Locker & Compartment**
  - **Work Items**:
    - Develop intelligent locker/compartment matching algorithm (by address, type, availability)
    - Implement real-time availability query with locking mechanism
    - Create reservation timeout logic

  - **Data Mappings**:
    - **Inputs**: Parcel size/weight, location
    - **Outputs**:
      - Updates **PARCEL**: `locker_code`, `compartment_number`, `locker_placement_datetime`
      - Updates **COMPARTMENT**: `status` (RESERVED)

- **3.3 Courier Placement**
  - **Work Items**:
    - Build courier mobile app scan functionality
    - Implement temporary access code generation and expiration
    - Create placement confirmation endpoint with photo capture
    - Update parcel and compartment statuses atomically

  - **Data Mappings**:
    - **Inputs**: `awb_code`, `courier_employee_id`
    - **Outputs**:
      - Updates **PARCEL**: `status` (PLACED_IN_LOCKER), `locker_placement_datetime`, `courier_employee_id`
      - Updates **COMPARTMENT**: `status` (OCCUPIED)
      - Creates **ACCESS_LOG**: `log_id`, `compartment_id`, `user_code` (courier), `access_time`, `action` (PLACE), `awb_code`

- **3.4 Notify Stakeholders**
  - **Work Items**:
    - Integrate multi-channel notification service
    - Design notification templates for each status

  - **Data Mappings**:
    - **Inputs**: Parcel status change
    - **Outputs**: Creates **NOTIFICATION**: `notification_id`, `client_code`/`recipient_id`, `parcel_awb`, `sent_time`, `type`, `channel`


### 4. Pickup & Return Management
**Trigger**: Recipient arrives at locker or pickup window expires.  
**Inputs**: Pickup code / AWB, payment info.  
**Outputs**: Updated parcel status, compartment released, notifications, payment/refund record.  
**RACI**: Responsible: Recipient / Locker IoT | Accountable: Operations Admin | Consulted: Payment Service, Courier | Informed: Sender, Finance

**Subprocesses**:
- **4.1 Recipient Pickup**
  - **Work Items**:
    - Implement pickup code validation at locker terminal / mobile
    - Build payment/refund processing flow during pickup
    - Integrate IoT unlock command with fallback manual override
    - Create pickup confirmation and evidence logging

  - **Data Mappings**:
    - **Inputs**: `awb_code`, pickup code
    - **Outputs**:
      - Updates **PARCEL**: `status` (PICKED_UP), `recipient_pickup_datetime`
      - Updates **COMPARTMENT**: `status` (AVAILABLE)
      - Creates **ACCESS_LOG**: `action` (PICKUP)
      - Creates/Updates **PAYMENT** (refund or fee)
      - Creates **NOTIFICATION** (pickup confirmation)

- **4.2 Handle Expired / Unclaimed Parcels**
  - **Work Items**:
    - Develop scheduled job for expired parcel detection
    - Build automated return task creation for couriers
    - Implement multi-stage expiration notifications

  - **Data Mappings**:
    - **Inputs**: Scheduler query on `recipient_pickup_datetime`
    - **Outputs**:
      - Updates **PARCEL**: `status` (EXPIRED/RETURNED), `return_datetime`
      - Creates **ACCESS_LOG** and **NOTIFICATION** for sender

- **4.3 Exception Handling**
  - **Work Items**:
    - Create workflows for Lost/Damaged/Cancelled statuses
    - Implement refund processing for exceptions

  - **Data Mappings**:
    - **Outputs**: Updates **PARCEL** status (LOST, DAMAGED, CANCELLED) + related **PAYMENT**


### 5. Courier & Fleet Management
**Trigger**: New parcel needs delivery, vehicle assignment request, or end-of-shift.  
**Inputs**: Parcel list, vehicle availability, usage logs.  
**Outputs**: Assigned tasks, completed VehicleUsage records, maintenance alerts.  
**RACI**: Responsible: Courier | Accountable: Fleet/Operations Manager | Consulted: Maintenance Team | Informed: Finance

**Subprocesses**:
- **5.1 Manage Couriers**
  - **Work Items**:
    - Build courier onboarding and profile management
    - Implement parcel assignment dashboard

  - **Data Mappings**:
    - **Outputs**: Creates/Updates **COURIER**: `employee_id`, `first_name`, `last_name`, `hire_date`, `salary`, `employment_status`

- **5.2 Manage Vehicles**
  - **Work Items**:
    - Develop vehicle registration and maintenance scheduling
    - Create service reminder notifications based on last_service_date

  - **Data Mappings**:
    - **Outputs**: Creates/Updates **VEHICLE**: `chassis_number`, `registration_number`, `make`, `model`, `last_service_date`, `fuel_type`, `average_consumption`, `vehicle_status`

- **5.3 Record Vehicle Usage**
  - **Work Items**:
    - Build start/end usage logging in courier app
    - Implement distance/fuel consumption calculations and validation
    - Add GPS route capture (optional)

  - **Data Mappings**:
    - **Inputs**: `employee_id`, `chassis_number`, timestamps
    - **Outputs**:
      - Creates **VEHICLE_USAGE**: `vehicle_usage_id`, `employee_id`, `chassis_number`, `pickup_datetime`, `dropoff_datetime`, `distance_travelled_km`, `fuel_consumed_liters`, `notes`


### 6. Payment & Financial Management
**Trigger**: Parcel creation, contract activation, pickup event, or monthly billing cycle.  
**Inputs**: Fee calculations, payment method, contract/parcel reference.  
**Outputs**: Payment records, invoices, refunds, financial reports.  
**RACI**: Responsible: Payment Service / Finance Officer | Accountable: Finance Manager | Consulted: Operations | Informed: Client / Sender

**Subprocesses**:
- **6.1 Process Payments & Refunds**
  - **Work Items**:
    - Integrate payment gateway for contactless/card
    - Build refundable_value handling logic
    - Create payment status reconciliation job

  - **Data Mappings**:
    - **Outputs**: Creates **PAYMENT**: `payment_id`, `contract_number`/`parcel_awb`, `amount`, `payment_date`, `method`, `status`

- **6.2 Contract Billing**
  - **Work Items**:
    - Develop monthly lease invoice generation
    - Implement late payment penalties and reminders

  - **Data Mappings**:
    - **Outputs**: Updates **PAYMENT** linked to **CONTRACT** / **LEASE_CONTRACT_DETAIL**


### 7. Access Control & Security
**Trigger**: Any compartment access attempt.  
**Inputs**: Access code, user credentials, AWB.  
**Outputs**: AccessLog entry, door unlock command.  
**RACI**: Responsible: Locker IoT / Access Service | Accountable: Security / Operations Admin | Informed: All stakeholders

**Subprocesses**:
- **7.1 Manage Access**
  - **Work Items**:
    - Implement secure access code generation and validation
    - Build IoT integration layer for door control

  - **Data Mappings**:
    - **Outputs**: Creates **ACCESS_LOG** (all fields)

- **7.2 Audit & Logging**
  - **Work Items**:
    - Create comprehensive AccessLog and event logging service
    - Build audit report dashboard with filters

  - **Data Mappings**:
    - **Outputs**: Creates **ACCESS_LOG** (all fields)

### 8. Notification Management
**Trigger**: Status change in Parcel, Contract, or Locker.  
**Inputs**: Event data, recipient preferences.  
**Outputs**: Sent notifications, delivery status.  
**RACI**: Responsible: Notification Service | Accountable: Operations Admin | Consulted: Client/Recipient

**Subprocesses**:
- **8.1 Send Notifications**
  - **Work Items**:
    - Implement event-driven notification engine
    - Support multiple channels (SMS, Email, Push, In-app)

  - **Data Mappings**:
    - **Outputs**: Creates **NOTIFICATION** (all fields)
    
- **8.2 Manage Notification Channels**
  - **Work Items**:
    - Build preference-based channel routing

  - **Data Mappings**:
    - **Outputs**: Creates **NOTIFICATION** (all fields)
    

### 9. Monitoring, Reporting & Maintenance
**Trigger**: Scheduled jobs, threshold alerts, or manual request.  
**Inputs**: System logs, parcel data, vehicle usage, locker status.  
**Outputs**: Reports, alerts, maintenance schedules.  
**RACI**: Responsible: Operations Admin / BI System | Accountable: Management

**Subprocesses**:
- **9.1 Operational Monitoring**
  - **Work Items**:
    - Develop real-time dashboard (occupancy, alerts)

  - **Data Mappings**: Reads across **PARCEL**, **LOCKER**, **COMPARTMENT**, **VEHICLE_USAGE**, **ACCESS_LOG**, etc.

- **9.2 Generate Reports**
  - **Work Items**:
    - Build financial, operational, and utilization reports

  - **Data Mappings**: Reads across **PARCEL**, **LOCKER**, **COMPARTMENT**, **VEHICLE_USAGE**, **ACCESS_LOG**, etc.

- **9.3 Maintenance Management**
  - **Work Items**:
    - Create maintenance scheduling and logging module

  - **Data Mappings**: Reads across **PARCEL**, **LOCKER**, **COMPARTMENT**, **VEHICLE_USAGE**, **ACCESS_LOG**, etc.


### 10. System Administration & Configuration
**Trigger**: System setup or configuration change.  
**Inputs**: Configuration parameters, user roles.  
**Outputs**: Updated system settings.  
**RACI**: Responsible: System Administrator | Accountable: IT Manager

**Subprocesses**:
- **10.1 User & Role Management**
  - **Work Items**: RBAC implementation, user management UI
  - **Data Mappings**: Manages configuration metadata (not core entities)
  
- **10.2 System Configuration**
  - **Work Items**: Global settings (pickup windows, fees, etc.)
  - **Data Mappings**: Manages configuration metadata (not core entities)

- **10.3 Integration Management**
  - **Work Items**: Payment gateway, IoT, external courier API integrations
  - **Data Mappings**: Manages configuration metadata (not core entities)