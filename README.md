# Network Monitoring Script

A comprehensive Python script for monitoring network device interfaces using either SNMP or REST API. The script collects interface statistics, displays them in a formatted table, generates alerts for issues, and logs data to CSV files.

## Features

- **Dual Mode Support**: Monitor devices via SNMP or REST API
- **Interface Statistics**: Collects interface name, status, packet counts, and error counters
- **Table Display**: Clean, formatted table output using the `tabulate` library
- **Alert System**: Automatic warnings for down interfaces and high error rates
- **CSV Logging**: Automatic logging of all monitoring cycles to `monitor_log.csv`
- **Error Handling**: Graceful handling of device unreachable, timeouts, and authentication errors
- **Modular Design**: Well-structured code with separate functions for each operation

## Installation

1. **Install Python 3.7+** (if not already installed)

2. **Install required dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

   Or install individually:
   ```bash
   pip install pysnmp requests tabulate
   ```

## Usage

### SNMP Mode

Monitor a device using SNMP:

```bash
python network_monitor.py --mode snmp --host 192.168.1.1 --community public
```

**SNMP Arguments:**
- `--mode snmp`: Select SNMP monitoring mode
- `--host <IP>`: Device IP address or hostname (required)
- `--community <string>`: SNMP community string (default: `public`)
- `--port <number>`: SNMP port (default: `161`)
- `--threshold <number>`: Error threshold for alerts (default: `10`)

**Example with custom settings:**
```bash
python network_monitor.py --mode snmp --host 10.0.0.1 --community private --port 161 --threshold 20
```

### REST API Mode

Monitor a device using REST API:

```bash
python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces
```

**REST API Arguments:**
- `--mode rest`: Select REST API monitoring mode
- `--api-url <URL>`: Base URL of the REST API endpoint (required)
- `--username <string>`: Username for authentication (optional)
- `--password <string>`: Password for authentication (optional)
- `--timeout <seconds>`: Request timeout in seconds (default: `10`)
- `--threshold <number>`: Error threshold for alerts (default: `10`)

**Example with authentication:**
```bash
python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces --username admin --password secret
```

## Output

### Table Display

The script displays interface statistics in a formatted table:

```
================================================================================
INTERFACE STATISTICS
================================================================================
| Interface      | Status   | Input Packets | Output Packets | Input Errors | Output Errors |
|----------------|----------|---------------|----------------|--------------|---------------|
| GigabitEthernet0/0 | up   | 1234567       | 987654         | 0            | 0             |
| GigabitEthernet0/1 | up   | 2345678       | 876543         | 2            | 1             |
| FastEthernet0/2    | down | 3456789       | 765432         | 15           | 5             |
================================================================================
```

### Alerts

The script automatically generates warnings for:
- **Down Interfaces**: Any interface with status "down"
- **High Error Rates**: Interfaces with errors exceeding the threshold

Example alert output:
```
================================================================================
ALERTS
================================================================================
⚠️  WARNING ALERT: Interface 'FastEthernet0/2' is DOWN!
⚠️  WARNING ALERT: Interface 'GigabitEthernet0/1' has 15 input errors (threshold: 10)!
================================================================================
```

### CSV Logging

All monitoring cycles are automatically appended to `monitor_log.csv` with timestamps:

```csv
timestamp,interface,status,input_packets,output_packets,input_errors,output_errors
2024-01-15 10:30:45,GigabitEthernet0/0,up,1234567,987654,0,0
2024-01-15 10:30:45,GigabitEthernet0/1,up,2345678,876543,2,1
```

## Configuration

### Error Threshold

The error threshold can be modified in two ways:

1. **Command-line argument** (recommended):
   ```bash
   python network_monitor.py --mode snmp --host 192.168.1.1 --threshold 20
   ```

2. **Edit the script**: Change the `ERROR_THRESHOLD` constant at the top of `network_monitor.py`:
   ```python
   ERROR_THRESHOLD = 20  # Change default threshold
   ```

## Error Handling

The script handles various error scenarios gracefully:

- **Device Unreachable**: Clear error message when device cannot be reached
- **SNMP Timeout**: Handles SNMP request timeouts
- **REST Authentication Errors**: Detects and reports authentication failures (401 errors)
- **Missing Libraries**: Provides helpful messages if required libraries are not installed
- **Invalid Responses**: Handles malformed JSON or unexpected API responses

## REST API Compatibility

The script attempts to auto-detect common REST API endpoint patterns:
- `/api/interfaces`
- `/restconf/data/ietf-interfaces:interfaces`
- `/api/v1/interfaces`
- `/interfaces`

If your device uses a different endpoint structure, you can specify the full URL with `--api-url`.

The script also handles various JSON response formats:
- Direct list of interfaces
- Nested structures with `interfaces` key
- IETF-interfaces format
- Single interface objects

## Requirements

- Python 3.7 or higher
- pysnmp (for SNMP mode)
- requests (for REST API mode)
- tabulate (for table formatting, optional - falls back to basic formatting)

## Troubleshooting

### SNMP Issues

**Problem**: "SNMP polling failed" or timeout errors
- **Solution**: Verify the device IP address, SNMP community string, and that SNMP is enabled on the device
- Check firewall rules allow UDP port 161
- Try increasing timeout or checking network connectivity

### REST API Issues

**Problem**: "REST API endpoint not found" (404 error)
- **Solution**: Verify the API URL is correct. Try accessing it in a browser or with curl
- Check if authentication is required

**Problem**: "REST API authentication failed" (401 error)
- **Solution**: Provide correct username and password with `--username` and `--password` flags

**Problem**: "No interface data found in REST API response"
- **Solution**: The script may not recognize your API's JSON structure. Check the response format and modify the `rest_poll()` function if needed

### Missing Libraries

**Problem**: Import errors for pysnmp, requests, or tabulate
- **Solution**: Install missing libraries: `pip install pysnmp requests tabulate`

## Code Structure

The script is organized into a `NetworkMonitor` class with the following methods:

- `snmp_poll()`: Collects interface data via SNMP
- `rest_poll()`: Collects interface data via REST API
- `display_table()`: Formats and displays interface statistics
- `check_alerts()`: Checks for alert conditions (down interfaces, high errors)
- `save_csv()`: Logs data to CSV file
- `run()`: Main execution method that orchestrates the monitoring cycle

## Example Output

```
Polling device 192.168.1.1 via SNMP...

================================================================================
INTERFACE STATISTICS
================================================================================
| Interface           | Status   | Input Packets | Output Packets | Input Errors | Output Errors |
|---------------------|----------|---------------|----------------|--------------|---------------|
| GigabitEthernet0/0  | up       | 1234567       | 987654         | 0            | 0             |
| GigabitEthernet0/1  | up       | 2345678       | 876543         | 2            | 1             |
| FastEthernet0/2     | down     | 3456789       | 765432         | 15           | 5             |
================================================================================

================================================================================
ALERTS
================================================================================
⚠️  WARNING ALERT: Interface 'FastEthernet0/2' is DOWN!
⚠️  WARNING ALERT: Interface 'FastEthernet0/2' has 15 input errors (threshold: 10)!
================================================================================

✓ Data logged to monitor_log.csv
```

## License

This script is provided as-is for educational and network monitoring purposes.

## Support

For issues or questions, please check:
1. Error messages for specific guidance
2. Device documentation for SNMP/REST API configuration
3. Network connectivity and firewall settings

