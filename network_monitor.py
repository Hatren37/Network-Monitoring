#!/usr/bin/env python3
"""
Network Monitoring Script
Monitors network device interfaces using SNMP or REST API.
Supports interface statistics collection, table display, alerts, and CSV logging.
"""

import argparse
import sys
import csv
import time
from datetime import datetime
from typing import List, Dict, Optional

try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False
    print("Warning: tabulate library not found. Using basic table formatting.")

try:
    from pysnmp.hlapi import *
    HAS_PYSNMP = True
except ImportError:
    HAS_PYSNMP = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


# Configuration
ERROR_THRESHOLD = 10  # Default threshold for error alerts (editable)
CSV_LOG_FILE = "monitor_log.csv"


class NetworkMonitor:
    """Main class for network monitoring operations."""
    
    def __init__(self, mode: str, error_threshold: int = ERROR_THRESHOLD):
        """
        Initialize the network monitor.
        
        Args:
            mode: 'snmp' or 'rest'
            error_threshold: Threshold for error alerts
        """
        self.mode = mode.lower()
        self.error_threshold = error_threshold
        self.interfaces = []
        
    def snmp_poll(self, host: str, community: str = 'public', port: int = 161) -> List[Dict]:
        """
        Poll device using SNMP to collect interface statistics.
        
        Args:
            host: Device IP address or hostname
            community: SNMP community string (default: 'public')
            port: SNMP port (default: 161)
            
        Returns:
            List of dictionaries containing interface statistics
        """
        if not HAS_PYSNMP:
            raise ImportError("pysnmp library is required for SNMP mode. Install with: pip install pysnmp")
        
        interfaces = []
        
        # SNMP OIDs for interface statistics
        # IF-MIB OIDs
        OID_IF_NAME = '1.3.6.1.2.1.2.2.1.2'  # ifDescr
        OID_IF_STATUS = '1.3.6.1.2.1.2.2.1.8'  # ifOperStatus (1=up, 2=down)
        OID_IF_IN_OCTETS = '1.3.6.1.2.1.2.2.1.10'  # ifInOctets
        OID_IF_OUT_OCTETS = '1.3.6.1.2.1.2.2.1.16'  # ifOutOctets
        OID_IF_IN_ERRORS = '1.3.6.1.2.1.2.2.1.14'  # ifInErrors
        OID_IF_OUT_ERRORS = '1.3.6.1.2.1.2.2.1.20'  # ifOutErrors
        
        try:
            print(f"Polling device {host} via SNMP...")
            
            # Get interface indices first
            if_indices = []
            for (errorIndication, errorStatus, errorIndex, varBinds) in nextCmd(
                SnmpEngine(),
                CommunityData(community),
                UdpTransportTarget((host, port)),
                ContextData(),
                ObjectType(ObjectIdentity(OID_IF_NAME)),
                lexicographicMode=False,
                maxRows=100
            ):
                if errorIndication:
                    raise Exception(f"SNMP Error: {errorIndication}")
                elif errorStatus:
                    raise Exception(f"SNMP Error: {errorStatus.prettyPrint()}")
                else:
                    for varBind in varBinds:
                        oid, value = varBind
                        if_index = int(str(oid).split('.')[-1])
                        if_indices.append(if_index)
            
            if not if_indices:
                print("Warning: No interfaces found on device.")
                return []
            
            # Collect statistics for each interface
            for if_index in if_indices:
                interface_data = {'index': if_index}
                
                # Get interface name
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_NAME, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            interface_data['name'] = str(value)
                
                # Get interface status
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_STATUS, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            status = int(value)
                            interface_data['status'] = 'up' if status == 1 else 'down'
                
                # Get input packets (using octets as approximation)
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_IN_OCTETS, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            interface_data['input_packets'] = int(value)
                
                # Get output packets
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_OUT_OCTETS, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            interface_data['output_packets'] = int(value)
                
                # Get input errors
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_IN_ERRORS, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            interface_data['input_errors'] = int(value)
                
                # Get output errors
                for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                    SnmpEngine(),
                    CommunityData(community),
                    UdpTransportTarget((host, port)),
                    ContextData(),
                    ObjectType(ObjectIdentity(OID_IF_OUT_ERRORS, if_index))
                ):
                    if not errorIndication and not errorStatus:
                        for varBind in varBinds:
                            oid, value = varBind
                            interface_data['output_errors'] = int(value)
                
                # Only add interfaces with valid data
                if 'name' in interface_data:
                    interfaces.append({
                        'interface': interface_data.get('name', f'Interface-{if_index}'),
                        'status': interface_data.get('status', 'unknown'),
                        'input_packets': interface_data.get('input_packets', 0),
                        'output_packets': interface_data.get('output_packets', 0),
                        'input_errors': interface_data.get('input_errors', 0),
                        'output_errors': interface_data.get('output_errors', 0)
                    })
            
            return interfaces
            
        except Exception as e:
            raise Exception(f"SNMP polling failed: {str(e)}")
    
    def rest_poll(self, api_url: str, username: str = None, password: str = None, 
                  timeout: int = 10) -> List[Dict]:
        """
        Poll device using REST API to collect interface statistics.
        
        Args:
            api_url: Base URL of the REST API endpoint
            username: Optional username for authentication
            password: Optional password for authentication
            timeout: Request timeout in seconds (default: 10)
            
        Returns:
            List of dictionaries containing interface statistics
        """
        if not HAS_REQUESTS:
            raise ImportError("requests library is required for REST API mode. Install with: pip install requests")
        
        interfaces = []
        
        try:
            print(f"Polling device via REST API: {api_url}...")
            
            # Prepare authentication if provided
            auth = None
            if username and password:
                try:
                    from requests.auth import HTTPBasicAuth
                    auth = HTTPBasicAuth(username, password)
                except ImportError:
                    # Fallback: use tuple for basic auth
                    auth = (username, password)
            
            # Common REST API endpoints (adjust based on your device)
            # Try common paths for interface statistics
            endpoints = [
                '/api/interfaces',
                '/restconf/data/ietf-interfaces:interfaces',
                '/api/v1/interfaces',
                '/interfaces'
            ]
            
            response = None
            for endpoint in endpoints:
                try:
                    full_url = api_url.rstrip('/') + endpoint
                    response = requests.get(full_url, auth=auth, timeout=timeout)
                    if response.status_code == 200:
                        break
                except requests.exceptions.RequestException:
                    continue
            
            if not response or response.status_code != 200:
                # If standard endpoints don't work, try the base URL
                try:
                    response = requests.get(api_url, auth=auth, timeout=timeout)
                except requests.exceptions.RequestException as e:
                    raise Exception(f"REST API request failed: {str(e)}")
            
            if response.status_code == 401:
                raise Exception("REST API authentication failed. Please check credentials.")
            elif response.status_code == 404:
                raise Exception("REST API endpoint not found. Please check the API URL.")
            elif response.status_code != 200:
                raise Exception(f"REST API returned status code: {response.status_code}")
            
            # Parse JSON response
            try:
                data = response.json()
            except ValueError:
                raise Exception("REST API did not return valid JSON data.")
            
            # Parse different possible JSON structures
            # Structure 1: Direct list of interfaces
            if isinstance(data, list):
                interface_list = data
            # Structure 2: Nested structure with 'interfaces' key
            elif isinstance(data, dict) and 'interfaces' in data:
                interface_list = data['interfaces']
            # Structure 3: Nested structure with 'ietf-interfaces:interfaces' key
            elif isinstance(data, dict) and 'ietf-interfaces:interfaces' in data:
                interface_list = data['ietf-interfaces:interfaces'].get('interface', [])
            # Structure 4: Single interface object
            elif isinstance(data, dict) and 'name' in data:
                interface_list = [data]
            else:
                # Try to find any list in the response
                interface_list = []
                for key, value in data.items():
                    if isinstance(value, list):
                        interface_list = value
                        break
            
            # Extract interface statistics
            for if_data in interface_list:
                # Handle different possible field names
                name = if_data.get('name') or if_data.get('interface') or if_data.get('ifName', 'Unknown')
                status = if_data.get('status') or if_data.get('operStatus') or if_data.get('adminStatus', 'unknown')
                
                # Normalize status
                if isinstance(status, str):
                    status = status.lower()
                    if 'up' in status:
                        status = 'up'
                    elif 'down' in status:
                        status = 'down'
                elif isinstance(status, int):
                    status = 'up' if status == 1 else 'down'
                
                # Get statistics (handle different field names)
                stats = if_data.get('statistics') or if_data.get('stats') or if_data
                
                input_packets = (stats.get('inPackets') or stats.get('inputPackets') or 
                               stats.get('ifInUcastPkts') or stats.get('inOctets') or 0)
                output_packets = (stats.get('outPackets') or stats.get('outputPackets') or 
                                stats.get('ifOutUcastPkts') or stats.get('outOctets') or 0)
                input_errors = (stats.get('inErrors') or stats.get('inputErrors') or 
                              stats.get('ifInErrors') or 0)
                output_errors = (stats.get('outErrors') or stats.get('outputErrors') or 
                               stats.get('ifOutErrors') or 0)
                
                interfaces.append({
                    'interface': str(name),
                    'status': str(status),
                    'input_packets': int(input_packets),
                    'output_packets': int(output_packets),
                    'input_errors': int(input_errors),
                    'output_errors': int(output_errors)
                })
            
            if not interfaces:
                print("Warning: No interface data found in REST API response.")
                print(f"Response structure: {list(data.keys()) if isinstance(data, dict) else 'List'}")
            
            return interfaces
            
        except requests.exceptions.Timeout:
            raise Exception(f"REST API request timed out after {timeout} seconds.")
        except requests.exceptions.ConnectionError:
            raise Exception("Failed to connect to REST API. Device may be unreachable.")
        except Exception as e:
            raise Exception(f"REST API polling failed: {str(e)}")
    
    def display_table(self, interfaces: List[Dict]) -> None:
        """
        Display interface statistics in a formatted table.
        
        Args:
            interfaces: List of interface dictionaries
        """
        if not interfaces:
            print("No interface data to display.")
            return
        
        # Prepare table data
        table_data = []
        for iface in interfaces:
            table_data.append([
                iface['interface'],
                iface['status'],
                iface['input_packets'],
                iface['output_packets'],
                iface['input_errors'],
                iface['output_errors']
            ])
        
        headers = ['Interface', 'Status', 'Input Packets', 'Output Packets', 
                  'Input Errors', 'Output Errors']
        
        if HAS_TABULATE:
            print("\n" + "="*80)
            print("INTERFACE STATISTICS")
            print("="*80)
            print(tabulate(table_data, headers=headers, tablefmt='grid'))
            print("="*80 + "\n")
        else:
            # Fallback to manual formatting
            print("\n" + "="*100)
            print("INTERFACE STATISTICS")
            print("="*100)
            
            # Print header
            header_format = "{:<20} {:<10} {:<15} {:<15} {:<15} {:<15}"
            print(header_format.format(*headers))
            print("-" * 100)
            
            # Print data
            for row in table_data:
                print(header_format.format(*[str(x) for x in row]))
            
            print("="*100 + "\n")
    
    def check_alerts(self, interfaces: List[Dict]) -> List[str]:
        """
        Check interfaces for alert conditions.
        
        Args:
            interfaces: List of interface dictionaries
            
        Returns:
            List of alert messages
        """
        alerts = []
        
        for iface in interfaces:
            # Check if interface is down
            if iface['status'].lower() == 'down':
                alerts.append(f"⚠️  WARNING ALERT: Interface '{iface['interface']}' is DOWN!")
            
            # Check for input errors above threshold
            if iface['input_errors'] > self.error_threshold:
                alerts.append(
                    f"⚠️  WARNING ALERT: Interface '{iface['interface']}' has "
                    f"{iface['input_errors']} input errors (threshold: {self.error_threshold})!"
                )
            
            # Check for output errors above threshold
            if iface['output_errors'] > self.error_threshold:
                alerts.append(
                    f"⚠️  WARNING ALERT: Interface '{iface['interface']}' has "
                    f"{iface['output_errors']} output errors (threshold: {self.error_threshold})!"
                )
        
        return alerts
    
    def save_csv(self, interfaces: List[Dict]) -> None:
        """
        Append interface statistics to CSV log file.
        
        Args:
            interfaces: List of interface dictionaries
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Check if file exists to determine if we need to write headers
        file_exists = False
        try:
            with open(CSV_LOG_FILE, 'r'):
                file_exists = True
        except FileNotFoundError:
            file_exists = False
        
        try:
            with open(CSV_LOG_FILE, 'a', newline='') as csvfile:
                fieldnames = ['timestamp', 'interface', 'status', 'input_packets', 
                            'output_packets', 'input_errors', 'output_errors']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Write header if file is new
                if not file_exists:
                    writer.writeheader()
                
                # Write interface data
                for iface in interfaces:
                    writer.writerow({
                        'timestamp': timestamp,
                        'interface': iface['interface'],
                        'status': iface['status'],
                        'input_packets': iface['input_packets'],
                        'output_packets': iface['output_packets'],
                        'input_errors': iface['input_errors'],
                        'output_errors': iface['output_errors']
                    })
            
            print(f"✓ Data logged to {CSV_LOG_FILE}")
            
        except Exception as e:
            print(f"Warning: Failed to save CSV log: {str(e)}")
    
    def run(self, **kwargs) -> None:
        """
        Run the monitoring cycle.
        
        Args:
            **kwargs: Mode-specific arguments (host, community for SNMP; api_url, username, password for REST)
        """
        try:
            # Collect data based on mode
            if self.mode == 'snmp':
                host = kwargs.get('host')
                community = kwargs.get('community', 'public')
                port = kwargs.get('port', 161)
                self.interfaces = self.snmp_poll(host, community, port)
            elif self.mode == 'rest':
                api_url = kwargs.get('api_url')
                username = kwargs.get('username')
                password = kwargs.get('password')
                timeout = kwargs.get('timeout', 10)
                self.interfaces = self.rest_poll(api_url, username, password, timeout)
            else:
                raise ValueError(f"Invalid mode: {self.mode}. Must be 'snmp' or 'rest'")
            
            # Display table
            self.display_table(self.interfaces)
            
            # Check alerts
            alerts = self.check_alerts(self.interfaces)
            if alerts:
                print("\n" + "="*80)
                print("ALERTS")
                print("="*80)
                for alert in alerts:
                    print(alert)
                print("="*80 + "\n")
            else:
                print("✓ No alerts - all interfaces are healthy.\n")
            
            # Save to CSV
            if self.interfaces:
                self.save_csv(self.interfaces)
            
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")
            sys.exit(1)


def interactive_mode():
    """Interactive mode that prompts user for input when no arguments provided."""
    print("="*80)
    print("Network Monitoring Script - Interactive Mode")
    print("="*80)
    print()
    
    # Select mode
    while True:
        mode_input = input("Select monitoring mode (snmp/rest): ").strip().lower()
        if mode_input in ['snmp', 'rest']:
            mode = mode_input
            break
        print("Invalid choice. Please enter 'snmp' or 'rest'.")
    
    # Get threshold
    threshold_input = input(f"Error threshold (default: {ERROR_THRESHOLD}): ").strip()
    threshold = int(threshold_input) if threshold_input else ERROR_THRESHOLD
    
    # Mode-specific prompts
    if mode == 'snmp':
        host = input("Device IP address or hostname: ").strip()
        if not host:
            print("Error: Host is required for SNMP mode.")
            sys.exit(1)
        
        community = input("SNMP community string (default: public): ").strip() or 'public'
        port_input = input("SNMP port (default: 161): ").strip()
        port = int(port_input) if port_input else 161
        
        return mode, threshold, {
            'host': host,
            'community': community,
            'port': port
        }
    else:  # REST mode
        api_url = input("REST API base URL: ").strip()
        if not api_url:
            print("Error: API URL is required for REST mode.")
            sys.exit(1)
        
        username = input("Username (optional, press Enter to skip): ").strip() or None
        password = None
        if username:
            import getpass
            password = getpass.getpass("Password: ").strip() or None
        
        timeout_input = input("Request timeout in seconds (default: 10): ").strip()
        timeout = int(timeout_input) if timeout_input else 10
        
        return mode, threshold, {
            'api_url': api_url,
            'username': username,
            'password': password,
            'timeout': timeout
        }


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Network Monitoring Script - Monitor device interfaces via SNMP or REST API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # SNMP mode
  python network_monitor.py --mode snmp --host 192.168.1.1 --community public
  
  # REST API mode
  python network_monitor.py --mode rest --api-url http://192.168.1.1/api/interfaces --username admin --password secret
  
  # Custom error threshold
  python network_monitor.py --mode snmp --host 192.168.1.1 --threshold 20
  
  # Interactive mode (run without arguments)
  python network_monitor.py
        """
    )
    
    parser.add_argument('--mode', choices=['snmp', 'rest'],
                       help='Monitoring mode: snmp or rest (required unless using interactive mode)')
    parser.add_argument('--threshold', type=int, default=ERROR_THRESHOLD,
                       help=f'Error threshold for alerts (default: {ERROR_THRESHOLD})')
    
    # SNMP arguments
    parser.add_argument('--host', type=str,
                       help='Device IP address or hostname (required for SNMP mode)')
    parser.add_argument('--community', type=str, default='public',
                       help='SNMP community string (default: public)')
    parser.add_argument('--port', type=int, default=161,
                       help='SNMP port (default: 161)')
    
    # REST API arguments
    parser.add_argument('--api-url', type=str,
                       help='REST API base URL (required for REST mode)')
    parser.add_argument('--username', type=str,
                       help='Username for REST API authentication (optional)')
    parser.add_argument('--password', type=str,
                       help='Password for REST API authentication (optional)')
    parser.add_argument('--timeout', type=int, default=10,
                       help='REST API request timeout in seconds (default: 10)')
    
    args = parser.parse_args()
    
    # If no mode specified, enter interactive mode
    if not args.mode:
        mode, threshold, kwargs = interactive_mode()
        monitor = NetworkMonitor(mode, threshold)
        monitor.run(**kwargs)
        return
    
    # Validate mode-specific arguments
    if args.mode == 'snmp' and not args.host:
        parser.error("--host is required for SNMP mode")
    if args.mode == 'rest' and not args.api_url:
        parser.error("--api-url is required for REST mode")
    
    # Create monitor instance
    monitor = NetworkMonitor(args.mode, args.threshold)
    
    # Prepare kwargs based on mode
    if args.mode == 'snmp':
        monitor.run(host=args.host, community=args.community, port=args.port)
    else:
        monitor.run(api_url=args.api_url, username=args.username, 
                   password=args.password, timeout=args.timeout)


if __name__ == '__main__':
    main()

