 #!/usr/bin/env python3
import requests
from collections import Counter

# Configuración
nagios_ip = "10.75.1.174"
api_key = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"

def obtener_hosts_nagios():
    url = f"http://{nagios_ip}/nagiosxi/api/v1/objects/host"
    params = {'apikey': api_key, 'pretty': '1'}

    try:
        response = requests.get(url, params=params, verify=False)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict) and "host" in data and isinstance(data["host"], list):
            hosts_raw = data["host"]

            # Lista completa de direcciones (para detectar duplicados)
            addresses = [host["address"] for host in hosts_raw if "address" in host and "host_name" in host]

            # Diccionario con IPs únicas
            hosts_nagios = {host["address"]: host["host_name"] for host in hosts_raw if "address" in host and "host_name" in host}

            # Mostrar todos los hosts
            for ip, host in hosts_nagios.items():
                print(f"🔍 IP en Nagios: {ip} - Host: {host}")

            # Mostrar total
            print(f"\n✅ Total de hosts únicos: {len(hosts_nagios)}")

            # Detectar IPs duplicadas
            counter = Counter(addresses)
            duplicados = {ip: count for ip, count in counter.items() if count > 1}
            if duplicados:
                print("\n⚠️ IPs duplicadas detectadas:")
                for ip, count in duplicados.items():
                    print(f"   - {ip}: {count} veces")
            else:
                print("\n✅ No hay IPs duplicadas.")

            return hosts_nagios

        print("❌ La API de Nagios devolvió una estructura inesperada.")
        return {}

    except requests.exceptions.RequestException as e:
        print("❌ Error al obtener la lista de hosts:", e)
        return {}

# Ejecutar
obtener_hosts_nagios()
