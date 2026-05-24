import socket
import threading
import csv
import platform
import subprocess
import ipaddress
from queue import Queue
from colorama import Fore, init
import nmap

init(autoreset=True)

queue = Queue()
lock = threading.Lock()

results = []

nm = nmap.PortScanner()


def banner():
    print(Fore.CYAN + r"""
=================================================
        ELITESGURU ADVANCED NETWORK SCANNER
=================================================
Features:
✔ Host Discovery
✔ Multithreaded Port Scanning
✔ Service Detection
✔ Banner Grabbing
✔ OS Detection
✔ CSV Export
✔ Subnet Scanning
=================================================
""")


def ping_host(ip):
    param = "-n" if platform.system().lower() == "windows" else "-c"

    command = ["ping", param, "1", ip]

    try:
        output = subprocess.check_output(command).decode()

        if "TTL" in output or "ttl" in output:
            return True

    except:
        pass

    return False


def banner_grab(ip, port):
    try:
        sock = socket.socket()
        sock.settimeout(2)

        sock.connect((ip, port))

        try:
            banner = sock.recv(1024).decode().strip()
            return banner
        except:
            return "No Banner"

    except:
        return "Unknown"

    finally:
        sock.close()


def detect_service(port):
    try:
        return socket.getservbyport(port)
    except:
        return "Unknown"


def scan_port(ip, port):

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        sock.settimeout(1)

        result = sock.connect_ex((ip, port))

        if result == 0:

            service = detect_service(port)

            banner = banner_grab(ip, port)

            with lock:

                print(
                    Fore.GREEN +
                    f"[OPEN] {ip}:{port} | Service: {service}"
                )

                results.append({
                    "IP": ip,
                    "Port": port,
                    "Service": service,
                    "Banner": banner
                })

        sock.close()

    except:
        pass


def threader(ip):

    while True:

        port = queue.get()

        scan_port(ip, port)

        queue.task_done()


def detect_os(ip):

    try:

        print(Fore.YELLOW + f"\n[+] Detecting OS for {ip}")

        nm.scan(ip, arguments='-O')

        for host in nm.all_hosts():

            if 'osmatch' in nm[host]:

                matches = nm[host]['osmatch']

                if len(matches) > 0:
                    os_name = matches[0]['name']

                    print(Fore.CYAN + f"[+] OS: {os_name}")

                    return os_name

    except Exception as e:

        print(Fore.RED + f"OS Detection Error: {e}")

    return "Unknown"


def export_csv():

    with open("scan_results.csv", "w", newline='') as file:

        writer = csv.writer(file)

        writer.writerow([
            "IP Address",
            "Port",
            "Service",
            "Banner"
        ])

        for result in results:

            writer.writerow([
                result["IP"],
                result["Port"],
                result["Service"],
                result["Banner"]
            ])

    print(Fore.GREEN + "\n[+] Results exported to scan_results.csv")


def scan_target(ip):

    print(Fore.YELLOW + f"\n[+] Scanning Host: {ip}")

    if ping_host(ip):

        print(Fore.GREEN + f"[+] Host {ip} is UP")

        for _ in range(200):

            t = threading.Thread(
                target=threader,
                args=(ip,)
            )

            t.daemon = True

            t.start()

        for worker in range(1, 1025):

            queue.put(worker)

        queue.join()

        detect_os(ip)

    else:

        print(Fore.RED + f"[-] Host {ip} is DOWN")


def subnet_scan(network):

    try:

        net = ipaddress.ip_network(network)

        for ip in net.hosts():

            scan_target(str(ip))

    except Exception as e:

        print(Fore.RED + f"Subnet Error: {e}")


def main():

    banner()

    print(Fore.YELLOW + """
1. Single IP Scan
2. Subnet Scan
""")

    choice = input(Fore.CYAN + "Select Option: ")

    if choice == "1":

        target = input(
            Fore.CYAN + "Enter Target IP: "
        )

        scan_target(target)

    elif choice == "2":

        subnet = input(
            Fore.CYAN +
            "Enter Subnet (Example 192.168.1.0/24): "
        )

        subnet_scan(subnet)

    else:

        print(Fore.RED + "Invalid Option")

    export_csv()


if __name__ == "__main__":
    main()