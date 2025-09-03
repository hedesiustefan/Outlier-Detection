# EMTP Personas

---

## 🎯 Persona Profiles

### 👔 Meet Bob - Product Owner / Head of Department
> *"I need quick insights to make business decisions"*

**Role:** Product Owner / Head of Department  
**Technical Level:** 📊 Non-technical, business-focused  
**Time Constraint:** ⏱️ ~30 seconds to understand key insights  

**🎯 Goal:** Get immediate business value overview - which applications/customers show critical outliers that require attention?  

**🔑 Key Actions:** 
- ✅ Quick visual scan of Data Visualization charts and Outlier Detection page
- 🚨 Identify outlier indicators across applications  
- 📈 Make rapid business decisions on escalation needs
- 👁️ Focus on visual patterns rather than technical details

---

### 🖥️ Meet Alice - Server Infrastructure Expert
> *"I monitor system performance and optimize infrastructure"*

**Role:** Server Infrastructure Expert  
**Technical Level:** 🔧 High technical expertise in system performance  

**🎯 Goal:** Identify **infrastructure-related outliers** — unusual system performance patterns, server load anomalies, and infrastructure bottlenecks that could impact service quality.  

**🔑 Key Actions:**
- ⚡ Deep dive into ExecutionTime metrics for latency analysis
- 📊 Monitor CallCount patterns for load distribution issues
- 💾 Analyze ObjectSize trends for memory/bandwidth problems  
- 📈 Compare statistical distributions across time periods
- 🔍 Use multiple outlier detection methods for comprehensive analysis

---

### 🎧 Meet Tim - Customer Support Representative
> *"I help customers resolve issues proactively"*

**Role:** Customer Support Team Member  
**Technical Level:** 🔧 Moderate technical knowledge, customer-focused  

**🎯 Goal:** Identify **customer behavior outliers** — unusual customer activity patterns to provide better support and resolve issues quickly.  

**🔑 Key Actions:**
- 🔍 Filter and investigate specific customer behavior patterns
- 🔔 Monitor real-time customer activity for proactive support opportunities

---

## 🎬 Live Demonstrations by Persona

### 👔 **BOB'S DEMONSTRATIONS**

#### 🔎 Bob's Customer Outlier Investigation Demo
**💼 Task:** Check for customer outliers in the "eu-deforestation-regulation" application.

**📋 Steps:**
1. Navigate to 🔎 Outlier Detection page
2. Select "eu-deforestation-regulation" application and Outlier Detection Type "Customer"
3. Choose "Intersection" method with Z-Score + Autoencoder
4. Review outlier customers and report for escalation

![Bob's Customer Outlier Investigation](images/Bob_1.png)

**✅ Result:** High-confidence customer outliers identified for business action.

---

#### 📊 Bob's Top Usage Report Demo
**💼 Task:** Create a report of the top 5 customers with highest CallCounts for "BO Create" action in "supplier-os-client" application during second half of 2024.

**📋 Steps:**
1. Navigate to 📊 Data Visualization page
2. Select filters: "supplier-os-client" app, "BO Create" action, July-December 2024 date range, Group by "Customer"
3. Set "Number of items to show" to 5
4. Click "Highlight Top/Bottom Chart"
5. Read top 5 customers from the table below the chart
6. Navigate to 📖 Data Description page to look up what "BO Create" action means exactly

![Bob's Top Usage Report](images/Bob_2.png)

**✅ Result:** Report data extracted for top CallCount customers and peak usage days, with clear understanding of the action type.

---

### 🎧 **TIM'S DEMONSTRATIONS**

#### 🔔 Tim's Daily Customer Monitoring Demo
**🎯 Task:** Monitor customer "alba" daily usage patterns and detect outlier days for proactive support.

**📋 Steps:**
1. Navigate to 🟢 Live Simulation page
2. Set "Days to remove from end" to 317 to simulate historical monitoring
3. Configure monitoring: Customer "alba", CallCount metric, "BO Create" action
4. Set detection parameters: 7-day sliding window, Z-Score method, threshold of 2
5. Start simulation
6. Monitor for outlier day notifications

![Tim's Daily Customer Monitoring](images/Tim_1.png)

**✅ Result:** Real-time detection of unusual usage patterns for proactive customer support intervention.

---

#### 📈 Tim's Performance Analysis Demo
**🎯 Task:** Help customer "alba" identify days with highest ExecutionTime for supplier-os-client app performance troubleshooting.

**📋 Steps:**
1. Navigate to 📊 Data Visualization page
2. Set filters: Customer "alba", Date Range "2024/01/01 – 2024/12/30", App "supplier-os-client", Metric "ExecutionTime", Group by "Date"
3. Set items to show to 10
4. Click "Highlight Top/Bottom in Chart" to identify peak days
5. Read highest ExecutionTime values from the data table

![Tim's Performance Analysis](images/Tim_2.png)

**✅ Result:** Identified specific dates with highest ExecutionTime for alba's supplier-os-client usage to address performance concerns.

---

### 🖥️ **ALICE'S DEMONSTRATIONS**

#### 🔍 Alice's Date Outlier Analysis Demo
**⚙️ Task:** Identify dates showing infrastructure-related anomalies in supplier-os-client app using advanced outlier detection.

**📋 Steps:**
1. Navigate to 🔎 Outlier Detection page
2. Set filters: App "supplier-os-client", Method "Autoencoder" and Outlier Detection Type "Time"
3. Review outlier dates in the results table

![Alice's Date Outlier Analysis](images/Alice_1.png)

**✅ Result:** Infrastructure expert identifies dates with anomalous usage patterns requiring investigation.

---

#### 📊 Alice's Statistical Distribution Analysis Demo
**⚙️ Task:** Analyze the time around 2024-07-17 using statistical distribution fitting to understand system behavior.

**📋 Steps:**
1. Navigate to 📈 Deep Analysis page
2. Set filters: Date Range "2024/07/10 - 2024/07/24", App "supplier-os-client", Metric "Execution Time", Action "Blob Create"
3. Fit different statistical distributions to the data
4. Observe that log-normal distribution provides the best fit to the data

![Alice's Statistical Distribution Analysis](images/Alice_2.png)

**✅ Result:** Statistical analysis reveals log-normal distribution pattern for one action-metric combination for that Time Range, so it is likely that this is part of the reason that 2024/07/17 was detected as an outlier.

