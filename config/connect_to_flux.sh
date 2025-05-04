influx config create \
  --config-name conect_flux \
  --host-url https://v3ge9rw6ji-cb7pbpvkhvyinm.timestream-influxdb.us-east-1.on.aws:8086/ \
  --org auna-com \
  --token "1L3Sc_TuEWSddRyu-mDNAG9HgAHcgv7HJ9h9w95bL_Ag4LsCI7wQH0MPTshmiG7nuYZJ71o-9mnNdRNTSKlKxQ=="

#activar mi conexion:
influx query --active-config conect_flux 
influx query -c conect_flux 'from(bucket: "alerts") |> range(start: -1h)'

#borrar configuracion:
influx config delete onboarding


#Usar el CLI para Ejecutar Consultas u Operaciones
#Una vez configurado, ya puedes usar otros comandos del CLI para interactuar con InfluxDB. Por ejemplo, para realizar una consulta Flux:

influx query 'from(bucket: "alerts") |> range(start: -1h)'

#O para escribir datos usando el protocolo Line Protocol:

echo "mi_medicion,tag1=valor1 campo=123 1612288000000000000" | influx write --bucket mi_bucket --precision ns

influx delete \
  --bucket servicestatus \
  --org auna-com\
  --start "1970-01-01T00:00:00Z" \
  --stop "$(date -u -Iseconds -d '1 hour ago')"

  influx delete \
  --bucket servicestatus \
  --org auna-com \
  --start "1970-01-01T00:00:00Z" \
  --stop "$(date -u -Iseconds)" \
  --predicate '_field="uptime"'


#backups
influx query 'from(bucket: "servicestatus") |> range(start: -inf)' > respaldo.txt
