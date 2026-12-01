# Data Collection using untiree l2 4d lidar



### system used :
ubuntu 24.04

ros2 jazzy 

unitree l2 ros drivers are build are sourced first seperately

---

## venv setup
    python -m venv venv
    pip install -r requirements.txt

---

### collecting data : 
    ./run_lidar.sh

---

### viewing stored csv files via open3d
    .venv/bin/python browse_captures.py



