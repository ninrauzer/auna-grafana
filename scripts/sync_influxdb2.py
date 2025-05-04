import requests
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ==== CONFIGURACIÓN ====

# Nagios
nagios_ip = "10.75.1.174"
api_key = "fHlAinnVQd3NgTBEAWbVnBNmVHe3fc4PdtRKqJKOWiU2YI05hvZt6voRSFbGV7Qp"
host_name_objetivo = "AP_CO_AGUACATALA_10.15.21.29"

# InfluxDB
influx_url = "http://TU_HOST_INFLUX:8086"  # ej. http://localhost:8086
influx_token = "TU_TOKEN"
influx_org = "TU_ORG"
influx_bucket = "meta"
measurement = "inventario"

# ==== PASO 1: LEER HOST DESDE NAGIOS ====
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

# ==== PASO 2: VERIFICAR SI EL HOST YA EXISTE EN INFLUXDB ====
def host_ya_existe_en_influx(ip, host_name):
    try:
        client = InfluxDBClient(url=influx_url, token=influx_token, org=influx_org)
        query_api = client.query_api()

        query = f'''
        from(bucket: "{influx_bucket}")
          |> range(start: 0)
          |> filter(fn: (r) => r["_measurement"] == "{measurement}")
          |> filter(fn: (r) => r["IP"] == "{ip}" and r["host_name"] == "{host_name}")
          |> limit(n: 1)
        '''

        tables = query_api.query(query)
        return any(t.records for t in tables)

    except Exception as e:
        print("❌ Error al consultar InfluxDB:", e)
        return False

# ==== PASO 3: ESCRIBIR LOS DATOS EN INFLUXDB ====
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
        print(f"✅ Host {customvars['host_name']} insertado en InfluxDB.")

    except Exception as e:
        print("❌ Error al escribir en InfluxDB:", e)

# ==== EJECUCIÓN PRINCIPAL ====
datos = obtener_host_con_customvars(host_name_objetivo)

if datos:
    ip = datos["IP"]
    host_name = datos["host_name"]
    if not host_ya_existe_en_influx(ip, host_name):
        insertar_en_influx(datos)
    else:
        print(f"ℹ️ El host {host_name} con IP {ip} ya existe en InfluxDB. No se insertó.")
