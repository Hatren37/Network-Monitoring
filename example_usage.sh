#!/bin/bash
# Example usage commands for the Network Monitoring Script

echo "=== Network Monitoring Script - Example Commands ==="
echo ""

echo "1. SNMP Mode - Basic Usage:"
echo "python network_monitor.py --mode snmp --host 192.168.1.1 --community public"
echo ""

echo "2. SNMP Mode - Custom Community and Port:"
echo "python network_monitor.py --mode snmp --host 10.0.0.1 --community private --port 161"
echo ""

echo "3. SNMP Mode - Custom Error Threshold:"
echo "python network_monitor.py --mode snmp --host 192.168.1.1 --threshold 20"
echo ""

echo "4. REST API Mode - Basic Usage:"
echo "python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces"
echo ""

echo "5. REST API Mode - With Authentication:"
echo "python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces --username admin --password secret"
echo ""

echo "6. REST API Mode - Custom Timeout:"
echo "python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces --timeout 30"
echo ""

echo "Note: Make sure to install dependencies first:"
echo "pip install -r requirements.txt"

