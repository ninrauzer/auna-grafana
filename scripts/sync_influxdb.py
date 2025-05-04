#!/usr/bin/env python3
import requests
from collections import Counter
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# === CONFIGURACIÓN ===

# Datos Nagios
nagios_ip = "10.75.1.174"
api_key = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"

# Datos InfluxDB
url = "https://v3ge9rw6ji-cb7pbpvkhvyinm.timestream-influxdb.us-east-1.on.aws:8086"  # ej. http://localhost:8086
token = "1L3Sc_TuEWSddRyu-mDNAG9HgAHcgv7HJ9h9w95bL_Ag4LsCI7wQH0MPTshmiG7nuYZJ71o-9mnNdRNTSKlKxQ=="
org = "auna-com"
bucket = "meta"

# === FUNCIONES ===

def obtener_hosts_nagios():
    url = f"http://{nagios_ip}/nagiosxi/api/v1/objects/host"
    params = {'apikey': api_key, 'pretty': '1'}
    try:
        response = requests.get(url, params=params, verify=False)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict) and "host" in data and isinstance(data["host"], list):
            return {h["address"]: h["host_name"] for h in data["host"] if "address" in h and "host_name" in h}
        return {}
    except Exception as e:
        print("❌ Error al obtener hosts desde Nagios:", e)
        return {}

def obtener_hosts_desde_influx():
    try:
        client = InfluxDBClient(url=influx_url, token=influx_token, org=influx_org)
        query_api = client.query_api()
        query = f'''
        from(bucket: "{bucket}")
          |> range(start: 0)
          |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
          |> keep(columns: ["host_name", "IP"])
        '''
        tables = query_api.query(query)
        hosts = {}
        for table in tables:
            for row in table.records:
                ip = row.values.get("IP")
                host = row.values.get("host_name")
                if ip and host:
                    hosts[ip] = host
        return hosts
    except Exception as e:
        print("❌ Error al obtener hosts desde InfluxDB:", e)
        return {}

def obtener_metadata_hosts(ip_faltantes):
    url = f"http://{nagios_ip}/nagiosxi/api/v1/config/host"
    params = {'apikey': api_key, 'pretty': '1'}
    metadata = {}
    try:
        response = requests.get(url, params=params, verify=False)
        response.raise_for_status()
        data = response.json()
        if "host" in data:
            for host in data["host"]:
                ip = host.get("address")
                if ip in ip_faltantes:
                    metadata[ip] = {
                        "host_name": host.get("host_name"),
                        "customvariables": host.get("customvariables", {})
                    }
        return metadata
    except Exception as e:
        print("❌ Error al obtener metadata de Nagios:", e)
        return {}

def insertar_hosts_en_influx(hosts_con_metadata):
    try:
        client = InfluxDBClient(url=influx_url, token=influx_token, org=influx_org)
        write_api = client.write_api(write_options=SYNCHRONOUS)
        for ip, data in hosts_con_metadata.items():
            point = Point("metadata_host").tag("IP", ip).field("host_name", data["host_name"])
            for key, value in data.get("customvariables", {}).items():
                key_clean = key.strip("_").lower()
                point = point.field(key_clean, value)
            write_api.write(bucket=bucket, org=influx_org, record=point)
        print(f"✅ Se insertaron {len(hosts_con_metadata)} nuevos hosts en InfluxDB.")
    except Exception as e:
        print("❌ Error al insertar en InfluxDB:", e)

def sincronizar_nagios_influx():
    hosts_nagios = obtener_hosts_nagios()
    hosts_influx = obtener_hosts_desde_influx()
    nuevos = {ip for ip in hosts_nagios if ip not in hosts_influx}
    print(f"🔍 Nuevos hosts detectados: {len(nuevos)}")
    if nuevos:
        metadata = obtener_metadata_hosts(nuevos)
        insertar_hosts_en_influx(metadata)
    else:
        print("✅ No hay nuevos hosts por insertar.")

# === EJECUCIÓN ===
if __name__ == "__main__":
    sincronizar_nagios_influx()
