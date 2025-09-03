# EMTP Osapiens Outlier Detection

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
![Home Page](res/HomePage.png)

The Home Page is your starting point for working with the application. Here, you'll find:

<ol>
<li>Page Overview: A quick look at all available pages, each with a short description to help you decide where to go next.</li>
<li>Persistent Sidebar: On the left-hand side (visible across all pages), the sidebar provides easy navigation so you can switch between sides without losing your place.</li>
<li>Import Function: The place to upload the data you want to analyze. Simply click Import, choose your file, and you're on your way.</li>
</ol>

The Home Page is designed to give you both orientation and quick access — whether you're just starting fresh or jumping back into an ongoing analysis.

---


## Visualization Page
![Visualization Page](res/DataVisualization.png)
Before the page can display charts and insights, you'll first select the context for your analysis:

<ol start="4">
<li>Data Type: Choose between Production or Demo data, depending on which dataset you want to work with.
	<ul>
	<li>Group Selection: Pick the group where your data is stored — perfect for focusing on a specific set of files.</li>
	<li>Application Selection: Select the application relevant to the data you want to display.</li>
	</ul>
	Once these selections are made, the page will load with tailored information and visualizations based on your choices, giving you a clear and relevant starting point for deeper analysis.
	<br><br>
	On the sidebar, you can refine your analysis even further by selecting a specific date range or filtering for a particular customer. This makes it easy to zoom in on exactly the data you want to explore.
	<br><br>
	In addition to the date range and customer filters, you can further refine your view by:
	<ul>
	<li>Selecting the Action: Choose the type of event or operation you want to focus on.</li>
	<li>Selecting the Metric: Decide which measurement to display, such as call count or object count.</li>
	<li>Choosing a Grouping Method: Group your results either by Time (to spot patterns across dates) or by Customer (to compare individual customers).</li>
	<li>Sorting the Results: Order your data in descending, ascending, or time-wise order to match your analysis style.</li>
	</ul>
</li>

<li>Highlight Options: Buttons to highlight the Top 10 or Bottom 10 data points directly in the chart.</li>
<li>After selecting your data type, group, and application, the Visualization Page displays your chart:
	- Time Range on the X-Axis and Call Count on the Y-Axis for an immediate time-based view of your data.</li>
<li>Below the chart, you'll also see a list of these highlighted entries, complete with their exact values. The list is automatically ordered according to the values, making it easy to identify the highest or lowest points at a glance. 
	When you choose the Highlight Top 10 or Highlight Bottom 10 option, the corresponding data points are marked in red directly on the diagram.</li>
</ol>

At the bottom of the page, you also have the option to switch from the summarized, visualized view to the raw data files.
This lets you examine the original, unprocessed data directly — useful if you want to double-check values or perform your own external analysis.

---


## Outlier Detection Page
![Outlier Detection Page 1](res/OutlierDetection.png)
![Outlier Detection Page 2](res/OutlierDetection2.png)
The Outlier Detection Page helps you quickly identify unusual patterns in your data — specifically, which customers have outliers in a given application and which feature–metric combinations are affected.
To make the page easier to use, we've also added a Help button that gives you more information about the options and features directly on the page itself.
You can customize your analysis by:
• Choosing the Detection Method: Select from multiple outlier detection approaches, including both supervised and unsupervised methods.
• Adjusting Thresholds: For each detection method, you can set the threshold to fine-tune sensitivity and control what's flagged as an outlier.
This flexibility allows you to compare results from different techniques and focus on the patterns most relevant to your case.
The project provides several statistical and machine learning methods to detect outliers in the osapiens HUB usage data. Outlier detection can be performed via the Streamlit app, allowing you to select the method and tune its parameters interactively.

<ol start="8">
<li>Available Methods
	<ul>
	<li>Z-Score: Flags data points that are a specified number of standard deviations away from the mean. Best for normally distributed data.</li>
	<li>IQR (Interquartile Range): Identifies outliers outside the typical range between the 25th and 75th percentiles. Robust to non-normal data.</li>
	<li>Centroid Distance: Uses KMeans clustering to flag points farthest from their cluster centroid.</li>
	<li>Isolation Forest: An ensemble method that isolates anomalies by random partitioning.</li>
	<li>SVM (Support Vector Machine): Uses a one-class SVM to separate outliers from normal data.</li>
	<li>Autoencoder: Trains a neural network to reconstruct normal data; high reconstruction error indicates outliers (multivariate).</li>
	<li>Mahalanobis Distance: Measures distance from the mean, accounting for correlations between variables (multivariate).</li>
	<li>Intersection: Flags only those data points identified as outliers by all selected methods, increasing robustness.</li>
	</ul>
	This approach allows you to combine both univariate and multivariate methods, leveraging the strengths of each: you get the traceability of univariate methods (knowing which metric-action pair is responsible) and the holistic view of multivariate methods (capturing complex relationships). By requiring consensus across methods, intersection provides a more reliable and interpretable set of outliers—offering the best of both worlds.

	<h4>Modes</h4>
	<ul>
	<li>Univariate Methods: Analyze each metric-action pair independently (e.g., Z-Score, IQR, Centroid, Isolation Forest, SVM). These methods are fast and allow you to trace which metric-action pair (such as CallCount for BO Create) is responsible for an outlier.</li>
	<li>Multivariate Methods: Consider all metrics together for a given data point type (e.g., Autoencoder, Mahalanobis). These can capture complex relationships between metrics like ObjectSize, ExecutionTime, etc., but are less traceable to individual metrics.</li>
	<li>Intersection: Combines results from multiple methods, showing only data points flagged by all.</li>
	</ul>
	This enables you to harness both the detailed traceability of univariate methods and the comprehensive detection power of multivariate methods, resulting in a robust and interpretable outlier set.
</li>

<li>Once you filter for customers that are identified as outliers, the page displays the specific feature–metric combinations where those anomalies occur — all tied to the selected customer and application. This makes it easy to drill down from a high-level outlier alert to the exact factors driving it.</li>
<li>When you click on one of the listed outliers, you'll be taken directly to the Data Visualization page.
There, the selected outlier is highlighted in the chart, allowing you to see exactly where it appears in the dataset and how it compares to the rest of the data.</li>

<li>When using a multivariate method (like the Autoencoder), the outlier visualization works a little differently from the other approaches.</li>

<li>It shows each customer via a 2D-PCA representation of all of its Metric-Action pairs. The customers that were detected to be outliers by the selected method are marked red, the remaining ones are marked blue.</li>

<li>For each customer, the page displays how much the actual value exceeds the specified threshold. When using the autoencoder method, the actual value refers to the reconstruction error.</li>
</ol>

---


## Data Description Page

![Data Description](res/DataDescription.png)

The Data Description Page provides a detailed reference for understanding the data used throughout the application.

Here you'll find:
<ol start="14">
<li>Metric Descriptions: An explanation of each metric used, tailored to the specific action it belongs to.</li>
<li>Action Descriptions: A clear breakdown of every available action, including what it represents and what insights it's intended to show.</li>
</ol>

This page is especially useful when you're unsure about the meaning of a metric or action in your analysis, ensuring that you interpret results correctly and consistently.

---


## Deep Analysis Page
![Deep Analysis](res/DeepAnalysis.png)

The Deep Analysis Page is designed for in-depth examination of your data.
Before any results are displayed, you'll first need to select an application — this ensures the analysis is focused on the specific dataset you want to explore.

Before any results appear, choose the application you want to analyze. This ensures the output is relevant to the dataset you're focused on.
Once selected, a diagram appears showing a graph of the data distribution. This gives you a quick visual overview of how the values are spread.
On the sidebar, you can further filter by:
- Date Range
- Customer
- Action
- Metric

By default, the page uses Basic Mode, displaying a histogram alongside a distribution curve. The distribution method is automatically chosen based on your metric:
- Poisson for CallCount and ObjectCount
- Log-Normal for Execution Time and Object Size

<ol start="16">
<li>If you want to dive deeper into the data distribution, switch from Basic Mode to Advanced Mode.</li>

<li>You can also adjust:
- Figure Width & Height to fit your display or report needs
- Sample Size to control the amount of data shown in the analysis</li>

<li>By default, all advanced options are enabled, but you can toggle them on or off as needed. In Advanced Mode, you can:
	<ul>
	<li>Exclude Zero Values to remove non-representative points from the dataset.</li>
	<li>Use KDE (Kernel Density Estimation) for a smoother, more detailed visualization of the distribution.</li>
	<li>Switch to a Logarithmic Scale so the diagram adapts to a wide data range, making patterns easier to spot.</li>
	<li>Select a Different Distribution Method from: Normal, Binomial, Exponential, Log-Normal, or Poisson.</li>
	<li>Turn Off Sample Size Limitation to display the complete dataset (note: this may take significantly longer to calculate).</li>
	</ul>
	Advanced Mode gives you the flexibility to fine-tune the diagram for your specific analytical needs, offering more control over both the calculation and the presentation of your results.
</li>
</ol>



---

## Group Management Page
![Group Management Page](res/GroupManagement.png)

<ol start="19">
<li>Manage and organize data groups:  
	<ul>
	<li>Select dataset via sidebar.</li>  
	<li>View group distribution.</li>  
	</ul>
</li>

<li>Reassign entries to groups. 
	Raw data table with assignment options.</li>
</ol>

---


## Live Demo Page
![Live Demo Page](res/LiveDemo.png)
The Live Demo Page lets you simulate how the system works with streaming data in real time.
• Selecting an Application: Start by choosing the application you want to scan.
Configuring the Demo: Adjust the settings to define how the simulation should run:
	o How much baseline data should be used
	o How much new data should be added during the demo
	o The number of seconds the system should simulate as runtime
• Filtering Options: You can also apply filters for Customer, Metric, or Action to focus the outlier detection on specific aspects.
• Simulation Results: Once you start the demo, the page will display a running count of how many days of data have been added to the existing dataset.
This page is a safe way to explore the system's functionality, test outlier detection under different conditions, and get an impression of how it performs in a live setting.
 
<ol start="21">
<li>Outlier Detection Settings
	When you click on the Show Outlier button, you can configure how the detection should run during the simulation.
	<ul>
	<li>It is recommended to use a minimum of 10 seconds per day. With less, the system may constantly reload due to the processing time required for detecting outliers.</li>
	<li>You can also adjust which data the detection is based on:
		<ul>
		<li>Sliding Window: Uses only the most recent days for detection. A window of more than 5 days is generally useful.</li>
		<li>Entire Dataset (Historical): Uses all past data up to the current day, excluding the live additions.</li>
		<li>Entire Dataset (Complete): Uses all available data, including both historical and newly simulated entries.</li>
		</ul>
	</li>
	<li>The page also provides contextual information based on your filter settings, showing which ranges might be most insightful and what the data requirements are.</li>
	</ul>
</li>
 
<li>Outlier Results</li>
<li>Below the simulation chart, you'll also find a table listing the detected outliers.
	This table shows the exact values for the selected metric, making it easy to connect the visual spikes in the chart with the precise underlying data.</li>
</ol>
