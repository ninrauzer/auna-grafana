import requests
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime, timezone

# ==== CONFIGURACIÓN ====

# Nagios
nagios_ip = "10.75.1.174"
api_key = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"

# InfluxDB
influx_url = "http://TU_HOST_INFLUX:8086"  # ej. http://localhost:8086
influx_token = "TU_TOKEN"
influx_org = "TU_ORG"
influx_bucket = "meta"
measurement = "inventario"

# ==== FUNCIONES ====

def obtener_host_con_customvars(host_name):
    url = f"http://{nagios_ip}/nagiosxi/api/v1/objects/host"
    params = {
        "apikey": api_key,
        "pretty": "1",
        "customvars": "1",
        "host_name": host_name
    }

    try:
        response = requests.get(url, params=params, verify=False)
        response.raise_for_status()
        data = response.json()

        if "host" in data and len(data["host"]) == 1:
            host_data = data["host"][0]
            ip = host_data["address"]
            customvars = host_data.get("customvars", {})
            customvars["host_name"] = host_data["host_name"]
            customvars["IP"] = ip
            return customvars
        else:
            print("⚠️ Host no encontrado o múltiples coincidencias.")
            return None

    except requests.exceptions.RequestException as e:
        print("❌ Error al consultar Nagios:", e)
        return None

def eliminar_host_en_influx(ip, host_name):
    try:
        client = InfluxDBClient(url=influx_url, token=influx_token, org=influx_org)
        delete_api = client.delete_api()

        start = datetime(2000, 1, 1, tzinfo=timezone.utc)
        stop = datetime.now(timezone.utc)

        predicate = f'_measurement="{measurement}" AND IP="{ip}" AND host_name="{host_name}"'

        delete_api.delete(start, stop, predicate, bucket=influx_bucket, org=influx_org)
        print(f"🗑️ Eliminado host {host_name} con IP {ip} de InfluxDB.")

    except Exception as e:
        print("❌ Error al eliminar datos:", e)

def insertar_en_influx(customvars):
    try:
        client = InfluxDBClient(url=influx_url, token=influx_token, org=influx_org)
        write_api = client.write_api(write_options=SYNCHRONOUS)

        punto = Point(measurement)

        for key, value in customvars.items():
            if key in ["IP", "host_name"]:
                punto = punto.tag(key, value)
            else:
                punto = punto.field(key, value)

        write_api.write(bucket=influx_bucket, org=influx_org, record=punto)
        print(f"✅ Insertado nuevamente el host {customvars['host_name']} en InfluxDB.")

    except Exception as e:
        print("❌ Error al escribir en InfluxDB:", e)

# ==== FUNCIÓN PRINCIPAL ====

def reemplazar_host_en_meta(host_name_objetivo):
    datos = obtener_host_con_customvars(host_name_objetivo)
    if datos:
        ip = datos["IP"]
        host_name = datos["host_name"]
        eliminar_host_en_influx(ip, host_name)
        insertar_en_influx(datos)
    else:
        print("⚠️ No se pudo obtener la información del host para reemplazar.")

# ==== EJEMPLO DE USO ====
# reemplazar_host_en_meta("AP_CO_AGUACATALA_10.15.21.29")
 