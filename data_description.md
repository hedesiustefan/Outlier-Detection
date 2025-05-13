# MTP25 osapiens Project – Data Description

All data points provide the following metrics:
- **ObjectSize**
- **ExecutionTime**
- **CallCount**
- **ObjectCount**

Exceptions are specified in the corresponding data point, e.g., for **Script**, **Application Edit**, **Customer Edit**, **Portal Execution**, and **User Session**.

---

## General Data Points

### Script (Execute)
**Description:** Dynamic scripts specify the behavior of workers, incoming and outgoing integrations.

**Metrics:**
- **ObjectSize**: Code string length
- **ExecutionTime**: Script execution time
- **CallCount**: Script execute calls
- **ObjectCount**

---

### Worker / Custom Worker (Execute)
**Description:** Workers can execute code asynchronously, useful for bulk operations or scheduled tasks. Custom workers run their corresponding scripts.

**Metrics:**
- **ObjectSize**
- **ExecutionTime**: Worker execution time
- **CallCount**: Worker execution call count
- **ObjectCount**: Amount of batch entries

---

## Data-Related Points

### BO Create
**Description:** A BO (Business Object) is an item in its corresponding BO Pool, similar to a table in an SQL database.

**Metrics:**
- **ObjectSize**: BO items total size
- **ExecutionTime**: Time taken to create BOs
- **CallCount**: Calls to the BO create function
- **ObjectCount**: Number of BOs created in this function call

---

### BO Delete
**Metrics:**
- **ObjectSize**
- **ExecutionTime**
- **CallCount**
- **ObjectCount**

---

### Blob Create
**Description:** A “Blob” is an entry in the Blob Storage, used to store and read files of any size.

**Metrics:**
- **ObjectSize**: Blob's total file size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Number of blobs affected

---

### Blob Delete
**Metrics:**
- **ObjectSize**
- **ExecutionTime**
- **CallCount**
- **ObjectCount**

---

## Traffic-Related Points

### IntegrationIn
**Description:** Incoming integrations allow the osapiens HUB to receive requests from external systems.

**Metrics:**
- **ObjectSize**: Incoming configs size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Incoming configs count

---

### IntegrationOut
**Metrics:**
- **ObjectSize**: Outgoing buckets size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Outgoing configs count

---

### Queue Create
**Description:** Queues can be filled with data using scripts and linked to Workers or Outgoing Integrations.

**Metrics:**
- **ObjectSize**: Queue size
- **ExecutionTime**: Time taken to create queue entries
- **CallCount**
- **ObjectCount**: Queue configs count

---

### Queue Load
**Metrics:**
- **ObjectSize**: Queue size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Queue configs count

---

## Miscellaneous Data Points

### Email Create
**Metrics:**
- **ObjectSize**
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Email count

---

### Application Edit
**Description:** The osapiens HUB runs several applications for different company areas, such as EU Taxonomy and Carbon Footprint reporting.

**Metrics:**
- **CallCount**: Updates to the application (e.g., releases)

---

### Customer Edit
**Description:** Customers can subscribe to individual applications.

**Metrics:**
- **CallCount**: Counts when the customer was edited

---

### Mobile Sync
**Description:** The osapiens mobile app synchronizes with the HUB periodically.

**Metrics:**
- **ObjectSize**: In/out streams size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Number of up/download commands

---

### Monitoring
**Metrics:**
- **ObjectSize**: Monitoring messages size
- **ExecutionTime**
- **CallCount**
- **ObjectCount**: Monitoring messages created

---

### Portal Execution (PortalClient)
**Description:** Tracks logon errors.

**Metrics:**
- **CallCount**: Number of failed logons
- **ExecutionTime**

---

### User (Session)
**Description:** A customer can have multiple users assigned.

**Metrics:**
- **CallCount**: User login counter