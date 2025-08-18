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
The starting point of the application.  

- **Page Overview:** Quick descriptions of all available pages.  
- **Import Function:** Upload data to analyze.  
- **Persistent Sidebar:** Navigation across pages without losing your place.  

---

## Visualization Page
Provides charts and insights after selecting:  

- **Data Type:** Production or Demo.  
- **Group:** The dataset group.  
- **Application:** Relevant application to display data.  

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
