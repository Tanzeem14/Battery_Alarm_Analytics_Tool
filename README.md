# 🔋 Battery Alarm & Analytics

A desktop application for real-time laptop battery monitoring, smart alarms, and detailed analytics.

## 📌 Overview

Battery Alarm & Analytics is a Python-based desktop application built with PyQt5.  
It helps users monitor laptop battery health, set custom alarms, and analyze historical performance data.

This tool solves a common issue: users unknowingly overcharge or deep-discharge batteries, reducing lifespan.

This application provides:

- ⚡ Real-time monitoring  
- 🔔 Smart notifications  
- 📉 Battery degradation analytics  
- 📄 Exportable reports  

## ✨ Features

### 🔔 Battery Alarm System
- Set custom alarms for low or high battery percentage  
- Background monitoring with popup + sound alerts  
- Prevents overcharging and deep discharging  

### 📊 Battery Analytics Dashboard
Displays analytics including:

- 📈 Battery percentage trends  
- 🌡️ Voltage and temperature logs  
- 🔁 Cycle count history  
- ⏳ Estimated runtime  

Charts are generated using **Matplotlib** and **Seaborn**.

### 🗄️ Local Data Storage
- Logs battery data automatically  
- Stores information in an **SQLite** database  

### 📄 PDF Report Generation
- Create detailed PDF reports using **ReportLab**  

## 🧰 Tech Stack

### 🛠️ Technologies Used

| Component | Technology |
|----------|------------|
| GUI Framework | PyQt5, Qt Designer |
| Backend | Python |
| Database | SQLite |
| Data Processing | Pandas |
| Visualization | Matplotlib, Seaborn |
| Packaging | PyInstaller |
| Reporting | ReportLab |

## 📦 Installation

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/yourusername/battery-analytics.git
cd battery-analytics
```

### 2️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 3️⃣ Run the Application
```bash
python -m core.main2
```

## 🚀 Usage

### ▶️ Starting the Application
The dashboard displays:

- Battery percentage  
- Charging/discharging status  
- Health indicators  

### 🔔 Setting Alarms
- Choose high/low threshold  
- App alerts you via popup + sound  

### 📊 Viewing Analytics
- See battery history graphs  
- Analyze voltage, temperature & cycles  

## 📁 Project Structure

```
Battery-Analytics/
│── core/
│── assets/
│── database/
│── reports/
│── main.py
│── requirements.txt
│── README.md
```

