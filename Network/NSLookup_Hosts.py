import socket

def extract_region(host_name):
    # Extract the region part from the host name
    parts = host_name.split('.')
    for part in parts:
        if 'us-' in part or 'eu-' in part or 'ap-' in part:
            return part
    return "unknown-region"

def nslookup(ip_addresses):
    resolved = []
    for ip in ip_addresses:
        try:
            # Perform the nslookup
            host_name = socket.gethostbyaddr(ip)[0]
            resolved.append((ip, host_name))
        except socket.herror:
            # If no host is found, use a placeholder
            resolved.append((ip, "Unknown host"))

    # Sort the list by the region part of the host name
    sorted_resolved = sorted(resolved, key=lambda x: extract_region(x[1]))
    
    return sorted_resolved

# Provided IP addresses
ip_addresses = [
    "54.208.14.206", "54.208.84.215", "52.1.62.94", "52.1.215.211",
    "34.233.253.88", "34.234.26.211", "3.20.128.255", "13.59.243.28",
    "3.136.211.17", "34.210.123.67", "52.34.235.199", "44.233.235.210",
    "3.143.53.82", "3.143.197.217", "3.138.59.62", "44.241.188.201",
    "35.80.208.227", "44.242.64.192", "3.23.255.131", "3.143.15.105",
    "3.130.63.29", "52.89.86.60", "44.234.217.245", "52.34.212.159",
    "18.190.65.175", "18.119.47.164", "18.224.13.181", "54.212.14.92",
    "100.21.184.193", "35.85.106.172", "52.206.29.216", "3.217.130.68",
    "54.157.190.170", "18.224.191.224", "3.130.178.215", "3.133.177.81",
    "52.39.2.203", "52.39.4.253", "35.167.31.30", "35.167.51.36",
    "44.226.175.32", "52.10.63.255", "35.162.10.117"
]

sorted_results = nslookup(ip_addresses)

for ip, host_name in sorted_results:
    print(f"IP: {ip}, Host Name: {host_name}")
