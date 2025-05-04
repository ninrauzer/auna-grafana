#!/usr/bin/env python3
import requests
import re
from datetime import datetime

# Configuración de la API de Nagios XI
NAGIOS_API_URL = "http://10.75.1.174/nagiosxi/api/v1/objects/hoststatus"
NAGIOS_API_KEY = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"

def escape_tag_value(value):
    """
    Escapa espacios, comas y signos igual en el valor de un tag para el Influx Line Protocol.
    """
    value = str(value)
    value = value.replace(" ", "\\ ")    # Escapar espacios
    value = value.replace(",", "\\,")    # Escapar comas
    value = value.replace("=", "\\=")    # Escapar el signo igual
    return value

def parse_perfdata(perfdata):
    metrics = {}
    for item in perfdata.split(" "):
        match = re.match(r"(\w+)=([\d.]+)([a-zA-Z%]*)", item)
        if match:
            key, value, unit = match.groups()
            metrics[key] = value
    return metrics

def get_nagios_data():
    params = {"apikey": NAGIOS_API_KEY, "pretty": 1}
    response = requests.get(NAGIOS_API_URL, params=params)
    if response.status_code == 200:
        data = response.json()
        return data.get("hoststatus", [])
    else:
        print(f"Error al obtener datos de Nagios XI: {response.status_code}", flush=True)
        return []

def format_timestamp(timestamp):
    
    try:
        dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    except Exception:
        dt = datetime.utcnow()
    return int(dt.timestamp() * 1e9)

def process_nagios_data(data):
    lines = []
    for host in data:
        # Parsear los datos de performance
        perfdata = parse_perfdata(host.get("perfdata", ""))
        try:
            rta = float(perfdata.get("rta", 0))
        except Exception:
            rta = 0.0
        try:
            lost = float(perfdata.get("pl", 0))
        except Exception:
            lost = 0.0

        # Determinar el estado basado en el campo 'output'
        # status = "ok" if "OK" in host.get("output", "").upper() else "critical" 28/03/2025
        status = "ok" if "OK" in host.get("output", "").upper() else ("warning" if "WARNING" in host.get("output", "").upper() else "critical") #Agregando Warning, no considera "unknown"

        # Obtener otros datos y asignar valores por defecto si no existen
        host_name = escape_tag_value(host.get("host_name", "unknown"))
        address = escape_tag_value(host.get("address", "unknown"))
        status_tag = escape_tag_value(status)
        timestamp_str = host.get("status_update_time", "2025-02-20 22:17:40")
        ts = format_timestamp(timestamp_str)

        # Formatear la línea en Influx Line Protocol
        # Formato: measurement,tag1=valor,tag2=valor field1=valor,field2=valor timestamp
        line = (f"nagios_hosts,host_name={host_name},address={address},status={status_tag} "
                f"rta={rta},lost={lost} {ts}")
        lines.append(line)
    return lines

def main():
    data = get_nagios_data()
    if data:
        lines = process_nagios_data(data)
        for line in lines:
            print(line, flush=True)
    else:
        print("No se recibieron datos de Nagios XI", flush=True)

if __name__ == "__main__":
    main()

                                             