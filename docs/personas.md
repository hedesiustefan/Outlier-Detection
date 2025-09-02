
# EMTP Personas

## Meet Bob
**Goal:** Have an overview of all uploaded data (multiple files grouped).

### Bob’s Journey in the App

**Step 1 — Getting Started**
- Bob opens the app and lands on the homepage.
- He clicks the **Import** function to upload the data file he wants to analyze.
- The file must be in JSON format and smaller than 200 MB per file.

**Step 2 — Assigning a Group**
- After uploading, Bob gets a notification that the file is ready for import.
- He chooses which group the file should belong to, helping keep datasets organized.
- Bob can always manage or change these groups later.
- The app provides a brief overview of the imported data so he knows what’s inside.

**Step 3 — Confirmation and Visualization**
- The app confirms everything uploaded successfully and shows how many new rows were added to the backlog.
- It confirms the grouping worked and tells Bob where to find his new data.
- To finalize, Bob clicks the **Process and Import** button.
- Bob can then select **Show Visualization** to explore his dataset, turning raw numbers into clear insights.

---

## Meet Alice
**Goal:** Find time-based outliers — the specific dates when something unusual happened, comparing each customer’s activity against their own historical trends.

### Alice’s Journey in the App

**Step 1 — Starting with an Overview**
- Alice goes to the **Data Visualization** page to get a clear picture of her dataset and its distribution over time.

**Step 2 — Applying Filters**
- She sets up her view with these filters:
   - Application: `Supplier-os-client`
   - Time Range: March to September
   - Customers: All customers
   - Action: `BO Create`
   - Metric: Object count
- To pinpoint outlier dates, she selects **Grouped by TimeRange** in timewise order.

**Step 3 — Spotting the Peaks**
- Alice clicks the **Highlight Top 10** button to quickly find the most significant values.
- She instantly sees when the biggest spikes occurred, providing a starting point for deeper analysis.

**Step 4 — Checking Outlier Detection Page**
- Filters for:
   - App: `supplier-os-client`
   - Outlier Detection Type: Time
   - Outlier Detection Type: Intersection (z-Score & SVM)

**Step 5 — Go through Outliers**
- Alice can now see the dates which are outliers for both methods.
- On these days, different feature–metric combinations can be outliers for the methods.

---

## Meet Tim
**Goal:** Identify customer outliers — unusual behavior by customers and when it occurred.

### Tim’s Journey in the App

**Step 1 — Starting with an Overview**
- Tim navigates to the **Data Visualization** page to get a broad view of his dataset and its distribution over time.

**Step 2 — Applying Filters**
- He sets up his analysis by choosing:
   - Application: `field-service-os`
   - Time Range: December to December
   - Customers: All customers
   - Action: `BO Create`
   - Metric: Call count
- Since Tim’s focus is on identifying outlier customers, he selects **Grouped by CustomerName**.

**Step 3 — First Insights**
- With these filters, Tim can already see which customers stand out from the rest.
- This gives him a clear starting point for further investigation.
