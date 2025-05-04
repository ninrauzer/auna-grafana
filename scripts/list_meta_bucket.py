from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS
from collections import Counter


# Configuración de conexión
url = "https://v3ge9rw6ji-cb7pbpvkhvyinm.timestream-influxdb.us-east-1.on.aws:8086"  # ej. http://localhost:8086
token = "1L3Sc_TuEWSddRyu-mDNAG9HgAHcgv7HJ9h9w95bL_Ag4LsCI7wQH0MPTshmiG7nuYZJ71o-9mnNdRNTSKlKxQ=="
org = "auna-com"
bucket = "meta"

def obtener_hosts_desde_influx():
    try:
        client = InfluxDBClient(url=url, token=token, org=org)
        query_api = client.query_api()

        query = f'''
        from(bucket: "{bucket}")
          |> range(start: 0)
          |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
          |> keep(columns: ["host_name", "IP"])
        '''

        tables = query_api.query(query)

        direcciones = []
        hosts_influx = {}

        for table in tables:
            for row in table.records:
                ip = row.values.get("IP")
                host = row.values.get("host_name")
                if ip and host:
                    direcciones.append(ip)
                    hosts_influx[ip] = host  # solo se queda con el último host por IP

        # Mostrar resultados
        for ip, host in hosts_influx.items():
            print(f"🔍 IP en Influx: {ip} - Host: {host}")

        # Total de hosts únicos
        print(f"\n✅ Total de hosts únicos en Influx: {len(hosts_influx)}")

        # Detectar IPs duplicadas
        counter = Counter(direcciones)
        duplicados = {ip: count for ip, count in counter.items() if count > 1}
        if duplicados:
            print("\n⚠️ IPs duplicadas detectadas en Influx:")
            for ip, count in duplicados.items():
                print(f"   - {ip}: {count} veces")
        else:
            print("\n✅ No hay IPs duplicadas en Influx.")

        return hosts_influx

    except Exception as e:
        print("❌ Error al consultar InfluxDB:", e)
        return {}

# Ejecutar
obtener_hosts_desde_influx()