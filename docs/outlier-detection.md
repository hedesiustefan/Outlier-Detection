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


## Home Page:
![Home Page](../res/HomePage.png)

The Home Page is your starting point for working with the application. Here, you’ll find:

Page Overview: A quick look at all available pages, each with a short description to help you decide where to go next.
Import Function: The place to upload the data you want to analyze. Simply click Import, choose your file, and you’re on your way.
Persistent Sidebar: On the left-hand side (visible across all pages), the sidebar provides easy navigation so you can switch between sides without losing your place.

The Home Page is designed to give you both orientation and quick access — whether you’re just starting fresh or jumping back into an ongoing analysis.

---


## Visualization Page
![Visualization Page](../res/DataVisualization.png)
Before the page can display charts and insights, you’ll first select the context for your analysis:

Data Type: Choose between Production or Demo data, depending on which dataset you want to work with.
Group Selection: Pick the group where your data is stored — perfect for focusing on a specific set of files.
Application Selection: Select the application relevant to the data you want to display.
Once these selections are made, the page will load with tailored information and visualizations based on your choices, giving you a clear and relevant starting point for deeper analysis.

After selecting your data type, group, and application, the Visualization Page displays your chart by default with:

Time Range on the X-Axis and Call Count on the Y-Axis for an immediate time-based view of your data.

Highlight Options: Buttons to highlight the Top 10 or Bottom 10 data points directly in the chart.
Detailed List: Just below the chart, you’ll find a list of those highlighted data points along with their exact values.

On the sidebar, you can refine your analysis even further by selecting a specific date range or filtering for a particular customer. This makes it easy to zoom in on exactly the data you want to explore.

In addition to the date range and customer filters, you can further refine your view by:

Selecting the Action: Choose the type of event or operation you want to focus on.
Selecting the Metric: Decide which measurement to display, such as call count or object count.
Choosing a Grouping Method: Group your results either by Time (to spot patterns across dates) or by Customer (to compare individual customers).
Sorting the Results: Order your data in descending, ascending, or time-wise order to match your analysis style.

The picture below shows the default filter settings applied when you first load the Visualization Page.

When you choose the Highlight Top 10 or Highlight Bottom 10 option, the corresponding data points are marked in reddirectly on the diagram.
Below the chart, you’ll also see a list of these highlighted entries, complete with their exact values. The list is automatically ordered according to the values, making it easy to identify the highest or lowest points at a glance.

At the bottom of the page, you also have the option to switch from the summarized, visualized view to the raw data files.
This lets you examine the original, unprocessed data directly — useful if you want to double-check values or perform your own external analysis.

---


## Outlier Detection Page
![Outlier Detection Page 1](../res/OutlierDetection.png)
![Outlier Detection Page 2](../res/OutlierDetection2.png)
The Outlier Detection Page helps you quickly identify unusual patterns in your data — specifically, which customers have outliers in a given application and which feature–metric combinations are affected.
To make the page easier to use, we’ve also added a Help button that gives you more information about the options and features directly on the page itself.
You can customize your analysis by:
• Choosing the Detection Method: Select from multiple outlier detection approaches, including both supervisedand unsupervised methods.
• Adjusting Thresholds: For each detection method, you can set the threshold to fine-tune sensitivity and control what’s flagged as an outlier.
This flexibility allows you to compare results from different techniques and focus on the patterns most relevant to your case.
The project provides several statistical and machine learning methods to detect outliers in the osapiens HUB usage data. Outlier detection can be performed via the Streamlit app, allowing you to select the method and tune its parameters interactively.

Available Methods
• Z-Score: Flags data points that are a specified number of standard deviations away from the mean. Best for normally distributed data.
• IQR (Interquartile Range): Identifies outliers outside the typical range between the 25th and 75th percentiles. Robust to non-normal data.
• Centroid Distance: Uses KMeans clustering to flag points farthest from their cluster centroid.
• Isolation Forest: An ensemble method that isolates anomalies by random partitioning.
• SVM (Support Vector Machine): Uses a one-class SVM to separate outliers from normal data.
• Autoencoder: Trains a neural network to reconstruct normal data; high reconstruction error indicates outliers (multivariate).
• Mahalanobis Distance: Measures distance from the mean, accounting for correlations between variables (multivariate).
• Intersection: Flags only those data points identified as outliers by all selected methods, increasing robustness.
This approach allows you to combine both univariate and multivariate methods, leveraging the strengths of each: you get the traceability of univariate methods (knowing which metric-action pair is responsible) and the holistic view of multivariate methods (capturing complex relationships). By requiring consensus across methods, intersection provides a more reliable and interpretable set of outliers—offering the best of both worlds.

Modes
• Univariate Methods: Analyze each metric-action pair independently (e.g., Z-Score, IQR, Centroid, Isolation Forest, SVM). These methods are fast and allow you to trace which metric-action pair (such as CallCount for BO Create) is responsible for an outlier.
• Multivariate Methods: Consider all metrics together for a given data point type (e.g., Autoencoder, Mahalanobis). These can capture complex relationships between metrics like ObjectSize, ExecutionTime, etc., but are less traceable to individual metrics.
• Intersection: Combines results from multiple methods, showing only data points flagged by all.
This enables you to harness both the detailed traceability of univariate methods and the comprehensive detection power of multivariate methods, resulting in a robust and interpretable outlier set.

Once you filter for customers that are identified as outliers, the page displays the specific feature–metric combinations where those anomalies occur — all tied to the selected customer and application.
This makes it easy to drill down from a high-level outlier alert to the exact factors driving it. 

When using the Autoencoder method, the outlier visualization works a little differently from the other approaches.

Instead of feature–metric combinations, you’ll see a list of customers flagged as outliers, along with:
- The reconstruction error for each customer
- The threshold you set for detection
- The difference between the error and the threshold
- No feature–metric breakdown is shown here, and there’s no option to visualize the individual data points — the focus is entirely on the reconstruction error results.

When you click on one of the listed outliers, you’ll be taken directly to the Data Visualization page.
There, the selected outlier is highlighted in the chart, allowing you to see exactly where it appears in the dataset and how it compares to the rest of the data.

---


## Data Description Page

![Data Description](../res/DataDescription.png)

The Data Description Page provides a detailed reference for understanding the data used throughout the application.

Here you’ll find:
Metric Descriptions: An explanation of each metric used, tailored to the specific action it belongs to.
Action Descriptions: A clear breakdown of every available action, including what it represents and what insights it’s intended to show.

This page is especially useful when you’re unsure about the meaning of a metric or action in your analysis, ensuring that you interpret results correctly and consistently.

---


## Deep Analysis Page

The Deep Analysis Page is designed for in-depth examination of your data.
Before any results are displayed, you’ll first need to select an application — this ensures the analysis is focused on the specific dataset you want to explore.

Step 1 — Select an Application
Before any results appear, choose the application you want to analyze. This ensures the output is relevant to the dataset you’re focused on.

Step 2 — Viewing the Distribution
Once selected, a diagram appears showing a graph of the data distribution. This gives you a quick visual overview of how the values are spread.

Step 3 — Refining Your View
On the sidebar, you can further filter by:
- Date Range
- Customer
- Action
- Metric

Step 4 — Adjusting the Diagram
By default, the page uses Basic Mode, displaying a histogram alongside a distribution curve. The distribution method is automatically chosen based on your metric:
- Poisson for CallCount and ObjectCount
- Log-Normal for Execution Time and Object Size

You can also adjust:
- Figure Width & Height to fit your display or report needs
- Sample Size to control the amount of data shown in the analysis

Step 5 — Switching to Advanced Mode
If you want to dive deeper into the data distribution, switch from Basic Mode to Advanced Mode.

By default, all advanced options are enabled, but you can toggle them on or off as needed. In Advanced Mode, you can:
Exclude Zero Values to remove non-representative points from the dataset.
Use KDE (Kernel Density Estimation) for a smoother, more detailed visualization of the distribution.
Switch to a Logarithmic Scale so the diagram adapts to a wide data range, making patterns easier to spot.
Select a Different Distribution Method from: Normal, Binomial, Exponential, Log-Normal, or Poisson.
Turn Off Sample Size Limitation to display the complete dataset (note: this may take significantly longer to calculate).
Advanced Mode gives you the flexibility to fine-tune the diagram for your specific analytical needs, offering more control over both the calculation and the presentation of your results.

---

## Group Management Page
![Group Management Page](../res/GroupManagement.png)

Manage and organize data groups.  

- Select dataset via sidebar.  
- View group distribution.  
- Reassign entries to groups.  
- Raw data table with assignment options.  

---


## Live Demo Page
![Live Demo Page](../res/LiveDemo.png)
The Live Demo Page lets you simulate how the system works with streaming data in real time.
• Selecting an Application: Start by choosing the application you want to scan.
• Configuring the Demo: Adjust the settings to define how the simulation should run:
	o How much baseline data should be used
	o How much new data should be added during the demo
	o The number of seconds the system should simulate as runtime
• Filtering Options: You can also apply filters for Customer, Metric, or Action to focus the outlier detection on specific aspects.
• Simulation Results: Once you start the demo, the page will display a running count of how many days of data have been added to the existing dataset.
This page is a safe way to explore the system’s functionality, test outlier detection under different conditions, and get an impression of how it performs in a live setting.
 
Outlier Detection Settings
When you click on the Show Outlier button, you can configure how the detection should run during the simulation.
• It is recommended to use a minimum of 10 seconds per day. With less, the system may constantly reload due to the processing time required for detecting outliers.
• You can also adjust which data the detection is based on:
	o Sliding Window: Uses only the most recent days for detection. A window of more than 5 days is generally useful.
	o Entire Dataset (Historical): Uses all past data up to the current day, excluding the live additions.
	o Entire Dataset (Complete): Uses all available data, including both historical and newly simulated entries.
• The page also provides contextual information based on your filter settings, showing which ranges might be most insightful and what the data requirements are.
 
Outlier Results
Below the simulation chart, you’ll also find a table listing the detected outliers.
This table shows the exact values for the selected metric, making it easy to connect the visual spikes in the chart with the precise underlying data.
