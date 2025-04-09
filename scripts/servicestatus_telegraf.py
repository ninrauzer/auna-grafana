#!/usr/bin/env python3

import requests
import json
import re
import time

NAGIOS_API_URL = "http://10.75.1.174/nagiosxi/api/v1/objects/servicestatus"
NAGIOS_API_KEY = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"




def parse_perfdata(perfdata):
    """
    Analiza la cadena de perfdata y extrae las métricas en un diccionario.
    """
    metrics = {}
    if perfdata:
        for item in perfdata.split(" "):
            match = re.match(r"'([^']+)'=([\d.]+)([a-zA-Z%]*)", item)
            if match:
                key, value, unit = match.groups()
                try:
                    value = float(value)
                except ValueError:
                    value = 0.0
                metrics[key] = value
    return metrics

def get_nagios_service_data():
    """
    Consulta la API de Nagios XI y retorna la lista de estados de servicios.
    """
    params = {"apikey": NAGIOS_API_KEY, "pretty": 1}
    response = requests.get(NAGIOS_API_URL, params=params)
    if response.status_code == 200:
        return response.json().get("servicestatus", [])
    else:
        print(f"Error al obtener datos de Nagios XI: {response.status_code}", flush=True)
        return []

def convert_to_influx(data):
    """
    Convierte los datos obtenidos de Nagios XI al formato InfluxDB Line Protocol.
    Se incluyen las métricas de CPU, Memory, Disk Usage, User Count y ancho de banda.
    """
    lines = []

 # Lista de palabras clave para filtrar los servicios que nos interesan.
    # Se incluye "bandwidth" para capturar tanto inbound como outbound.
    keywords = ["cpu", "memory", "disk usage", "user count", "bandwidth", "uptime" ]
    for service in data:
        service_description = service.get("service_description", "").lower()
        if any(keyword in service_description for keyword in keywords):
            perfdata = parse_perfdata(service.get("perfdata", ""))
            if not perfdata:
                continue
            # Determinar el estado: 0 si current_state es "0", o 1 en caso contrario.
#            status = 0 if service.get("current_state", "") == "0" else 1

            try:
                status = int(service.get("current_state", "3"))
            except ValueError:
                status = 3  # Asignar "UNKNOWN" si el valor no es válido

            try:
                timestamp = int(time.mktime(time.strptime(
                    service.get("status_update_time"), "%Y-%m-%d %H:%M:%S"
                ))) * 1000000000
            except Exception:
                timestamp = int(time.time()) * 1000000000

            # Generar los campos en formato key=value separados por comas.
            fields = ",".join([f"{k}={v}" for k, v in perfdata.items()])
            # Formatear la línea de acuerdo al protocolo de InfluxDB.
            line = (
                f"nagios_service,host={service.get('host_name')},"
                f"host_address={service.get('host_address')},"
                f"service={service.get('service_description').replace(' ', '_')} "
                f"status={status},{fields} {timestamp}"
            )
            lines.append(line)
    return "\n".join(lines)

def main():
    nagios_service_data = get_nagios_service_data()
    if nagios_service_data:
        influx_data = convert_to_influx(nagios_service_data)
        print(influx_data, flush=True)

if __name__ == "__main__":
    main()                                                                              