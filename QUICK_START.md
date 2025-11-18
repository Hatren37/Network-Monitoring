# Quick Start Guide

## Installation (One-Time Setup)

```bash
pip install -r requirements.txt
```

## Basic Usage

### SNMP Mode
```bash
python network_monitor.py --mode snmp --host 192.168.1.1
```

### REST API Mode
```bash
python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces
```

## Sample Output

When you run the script, you'll see:

1. **Polling Status**: Shows which device is being polled
2. **Interface Table**: Formatted table with all interface statistics
3. **Alerts**: Warnings for any issues (down interfaces, high errors)
4. **CSV Log**: Confirmation that data was saved to `monitor_log.csv`

## What Gets Monitored

- Interface name
- Interface status (up/down)
- Input packet count
- Output packet count
- Input error count
- Output error count

## Alert Conditions

The script alerts you when:
- Any interface is DOWN
- Any interface has errors above the threshold (default: 10)

## CSV Log File

All monitoring data is automatically saved to `monitor_log.csv` with timestamps. Each row contains:
- Timestamp
- Interface name
- Status
- Packet counts
- Error counts

## Need Help?

Run with `--help` to see all options:
```bash
python network_monitor.py --help
```

## Common Issues

**"Library not found" errors**: Install dependencies with `pip install -r requirements.txt`

**"Device unreachable"**: Check IP address and network connectivity

**"SNMP timeout"**: Verify SNMP is enabled on the device and community string is correct

**"REST API 401"**: Provide correct username and password

