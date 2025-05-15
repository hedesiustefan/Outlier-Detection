import streamlit as st

st.set_page_config(page_title="📖 Data Description", layout="wide")
st.title("📖 Data Description")

st.markdown("""
All data points provide the following metrics:
- **ObjectSize**
- **ExecutionTime**
- **CallCount**
- **ObjectCount**

Exceptions are specified in the corresponding data point, e.g., for **Script**, **Application Edit**, **Customer Edit**, **Portal Execution**, and **User Session**.
""")

st.markdown("---")

st.header("General Data Points")

with st.expander("Script (Execute)"):
    st.markdown("""
    **Description:** Dynamic scripts specify the behavior of workers, incoming and outgoing integrations.

    **Metrics:**
    - **ObjectSize**: Code string length
    - **ExecutionTime**: Script execution time
    - **CallCount**: Script execute calls
    - **ObjectCount**
    """)

with st.expander("Worker / Custom Worker (Execute)"):
    st.markdown("""
    **Description:** Workers can execute code asynchronously, useful for bulk operations or scheduled tasks. Custom workers run their corresponding scripts.

    **Metrics:**
    - **ObjectSize**
    - **ExecutionTime**: Worker execution time
    - **CallCount**: Worker execution call count
    - **ObjectCount**: Amount of batch entries
    """)

st.header("Data-Related Points")

with st.expander("BO Create"):
    st.markdown("""
    **Description:** A BO (Business Object) is an item in its corresponding BO Pool, similar to a table in an SQL database.

    **Metrics:**
    - **ObjectSize**: BO items total size
    - **ExecutionTime**: Time taken to create BOs
    - **CallCount**: Calls to the BO create function
    - **ObjectCount**: Number of BOs created in this function call
    """)

with st.expander("BO Delete"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**
    """)

with st.expander("Blob Create"):
    st.markdown("""
    **Description:** A “Blob” is an entry in the Blob Storage, used to store and read files of any size.

    **Metrics:**
    - **ObjectSize**: Blob's total file size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Number of blobs affected
    """)

with st.expander("Blob Delete"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**
    """)

st.header("Traffic-Related Points")

with st.expander("IntegrationIn"):
    st.markdown("""
    **Description:** Incoming integrations allow the osapiens HUB to receive requests from external systems.

    **Metrics:**
    - **ObjectSize**: Incoming configs size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Incoming configs count
    """)

with st.expander("IntegrationOut"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**: Outgoing buckets size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Outgoing configs count
    """)

with st.expander("Queue Create"):
    st.markdown("""
    **Description:** Queues can be filled with data using scripts and linked to Workers or Outgoing Integrations.

    **Metrics:**
    - **ObjectSize**: Queue size
    - **ExecutionTime**: Time taken to create queue entries
    - **CallCount**
    - **ObjectCount**: Queue configs count
    """)

with st.expander("Queue Load"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**: Queue size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Queue configs count
    """)

st.header("Miscellaneous Data Points")

with st.expander("Email Create"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Email count
    """)

with st.expander("Application Edit"):
    st.markdown("""
    **Description:** The osapiens HUB runs several applications for different company areas, such as EU Taxonomy and Carbon Footprint reporting.

    **Metrics:**
    - **CallCount**: Updates to the application (e.g., releases)
    """)

with st.expander("Customer Edit"):
    st.markdown("""
    **Description:** Customers can subscribe to individual applications.

    **Metrics:**
    - **CallCount**: Counts when the customer was edited
    """)

with st.expander("Mobile Sync"):
    st.markdown("""
    **Description:** The osapiens mobile app synchronizes with the HUB periodically.

    **Metrics:**
    - **ObjectSize**: In/out streams size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Number of up/download commands
    """)

with st.expander("Monitoring"):
    st.markdown("""
    **Metrics:**
    - **ObjectSize**: Monitoring messages size
    - **ExecutionTime**
    - **CallCount**
    - **ObjectCount**: Monitoring messages created
    """)

with st.expander("Portal Execution (PortalClient)"):
    st.markdown("""
    **Description:** Tracks logon errors.

    **Metrics:**
    - **CallCount**: Number of failed logons
    - **ExecutionTime**
    """)

with st.expander("User (Session)"):
    st.markdown("""
    **Description:** A customer can have multiple users assigned.

    **Metrics:**
    - **CallCount**: User login counter
    """)
