# EMTP Osapiens Outlier Detection Documentation

## Table of Contents
1. [Home Page](#home-page)  
2. [Visualization Page](#visualization-page)  
3. [Outlier Detection Page](#outlier-detection-page)  
4. [Data Description Page](#data-description-page)  
5. [Deep Analysis Page](#deep-analysis-page)  
6. [Group Management Page](#group-management-page)  
7. [Live Demo Page](#live-demo-page)  

---

## Home Page
The Home Page is your starting point for working with the application. Here, you’ll find:


- **1. Persistent Sidebar:** On the left-hand side (visible across all pages), the sidebar provides easy navigation so you can switch between sides without losing your place.
- **2. Page Overview:** A quick look at all available pages, each with a short description to help you decide where to go next.
- **3. Import Function:** The place to upload the data you want to analyze. Simply click Import, choose your file, and you’re on your way. 

The Home Page is designed to give you both orientation and quick access — whether you’re just starting fresh or jumping back into an ongoing analysis.

---

## Visualization Page
Before the page can display charts and insights, you’ll first select the context for your analysis:

- **Data Type:** Choose between Production or Demo data, depending on which dataset you want to work with.  
- **Group:** Pick the group where your data is stored — perfect for focusing on a specific set of files. 
- **Application:** Select the application relevant to the data you want to display.

Once these selections are made, the page will load with tailored information and visualizations based on your choices, giving you a clear and relevant starting point for deeper analysis.
 

Features:  
- Default chart: *Time Range (X-axis) vs. Call Count (Y-axis)*.  
- **Highlight Options:** Top 10 / Bottom 10 points in red.  
- **Detailed List:** Values shown below the chart.  
- **Filters:** Date range, customer, action, metric, grouping, sorting.  
- **Raw Data View:** Option to switch from visualization to raw data.  

---

## Outlier Detection Page
Identifies unusual patterns across customers, applications, and metrics.  

### Customization
- **Detection Method:** Z-Score, IQR, Centroid Distance, Isolation Forest, SVM, Autoencoder, Mahalanobis, Intersection.  
- **Thresholds:** Fine-tune sensitivity.  

### Modes
- **Univariate:** Fast, traceable (e.g., CallCount for BO Create).  
- **Multivariate:** Holistic, captures metric relationships.  
- **Intersection:** Robust — only flags points detected by all chosen methods.  

### Outlier Views
- **Customer Outliers:** Unusual customers.  
- **Time Outliers:** Unusual dates.  

Results link back to **Visualization Page** for contextual analysis.  

---

## Data Description Page
Reference for metrics and actions.  

- **Metric Descriptions:** Detailed explanations by action.  
- **Action Descriptions:** What each represents and its intended insights.  

---

## Deep Analysis Page
Designed for in-depth examination.  

**Steps:**  
1. Select an application.  
2. View distribution graph.  
3. Refine by date range, customer, action, metric.  
4. Adjust diagram (histogram, distribution curve, figure size, sample size).  
5. Switch to **Advanced Mode**: zero-value exclusion, KDE smoothing, log scale, different distribution methods, or full dataset.  

---

## Group Management Page
Manage and organize data groups.  

- Select dataset via sidebar.  
- View group distribution.  
- Reassign entries to groups.  
- Raw data table with assignment options.  

---

## Live Demo Page
Simulates streaming data in real time.  

- **Setup:** Choose application, baseline data, new data, runtime seconds.  
- **Filters:** Customer, metric, action.  
- **Simulation Results:** Days added shown dynamically.  
- **Outlier Detection Settings:** Sliding window / historical / complete dataset.  
- **Results Table:** Exact metric values for detected outliers.  
- **Alert Function:** Notifications when new outliers appear.  
