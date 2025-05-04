option task = {name: "Packet Loss Alert", every: 1m}

// === Paso 1: Datos base de pérdida de paquetes ===
loss_data =
    from(bucket: "hoststatus")
        |> range(start: -5m)
        |> filter(fn: (r) => r["_measurement"] == "nagios_hosts_tlg")
        |> filter(fn: (r) => r["_field"] == "lost")
        |> group(columns: ["host_name"])
        |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
        |> keep(columns: ["_time", "host_name", "_value"])

// Último valor de pérdida por host
latest_loss = loss_data |> last()

// === Paso 2: Obtener la IP de cada host ===
host_data =
    from(bucket: "hoststatus")
        |> range(start: -5m)
        |> filter(fn: (r) => r["_measurement"] == "nagios_hosts_tlg")
        |> filter(fn: (r) => r["_field"] == "lost" or r["_field"] == "rta")
        |> group(columns: ["_field", "host_name", "address", "status"])
        |> last()
        |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
        |> keep(
            columns: [
                "host_name",
                "rta",
                "lost",
                "address",
                "status",
            ],
        )
        |> rename(columns: {"address": "IP"})

// Unir pérdida con IP
latest_with_ip = join(tables: {loss: latest_loss, host: host_data}, on: ["host_name"])

// === Paso 3: Duración de la pérdida de paquetes ===
duration_loss =
    loss_data
        |> filter(fn: (r) => r["_value"] > 10)
        |> group(columns: ["host_name"])
        |> count(column: "_value")
        |> rename(columns: {"_value": "duration_minutes"})

// Unir IP + pérdida con duración
alert_data = join(tables: {a: latest_with_ip, b: duration_loss}, on: ["host_name"])

// === Paso 4: Obtener metadatos por IP ===
meta_data =
    from(bucket: "meta")
        |> range(start: 0)
        |> filter(fn: (r) => r["_measurement"] == "inventario")
        |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
        |> keep(
            columns: [
                "IP",
                "Clinica",
                "Localidad",
                "Pais",
                "Sistema",
                "Categoria",
                "Latitud",
                "Longitud",
                "status",
            ],
        )

// === Paso 5: Unir alertas con metadatos por IP ===
enriched_alert = join(tables: {alert: alert_data, meta: meta_data}, on: ["IP"])

// === Paso 6: Generar alerta final con campos adicionales visibles en Grafana ===
enriched_alert
    //|> filter(fn: (r) => r["_value"] > 10 and r["Categoria"] != "Servidor")
    |> map(
        fn: (r) =>
            ({
                _time: now(),
                _measurement: "alerts",
                _field: "packet_loss",
                _value: r._value,
                host: r.host_name,
                IP: r.IP,
                message:
                    "🚨 Packet Loss Alert on " + r.host_name + " (" + r.IP + "): " + string(
                            v: r._value,
                        ) + "% (Duration: " + string(v: r.duration_minutes) + " min) - "
                        +
                        r.Clinica,
                severity: if r._value > 20 then "critical" else "warning",
                level: if r._value > 20 then "critical" else "warning",
                duration: r.duration_minutes,
                avg_loss: r._value,
                clinica: r.Clinica,
                pais: r.Pais,
                tipo: r.Tipo,
                sistema: r.Sistema,
                latitud: r.Latitud,
                longitud: r.Longitud,
                localidad: r.Localidad,
                categoria: r.Categoria,
                status: r.status,
            }),
    )
    |> to(bucket: "alerts")
