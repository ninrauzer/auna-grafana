option task = {name: "Cpu Alert", every: 1m}

// ← cambia esto por tu org real
// === 1) Lectura y preprocesamiento de datos de CPU ===
cpu_data =
    from(bucket: "servicestatus")
        |> range(start: -5m)
        // Considera los últimos 5 minutos
        |> filter(fn: (r) => r["_measurement"] == "nagios_service")
        |> filter(fn: (r) => r["service"] == "CPU_Usage")
        // Solo el servicio de CPU
        |> group(columns: ["host", "host_address"])
        // Agrupa por host
        |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
        // Calcula la media por ventana de 1 minuto
        |> keep(columns: ["_time", "host", "host_address",  "_value"])
        |> rename(columns: {"host_address": "IP"})

// Último valor por host
latest_cpu =
    cpu_data
        |> last()

// Duración sobre umbral (>20%)
duration_cpu =
    cpu_data
        |> filter(fn: (r) => r._value > 2)
        |> group(columns: ["host", "IP"])
        |> count(column: "_value")
        |> rename(columns: {_value: "duration_minutes"})

// Join de valor + duración
alert_data = join(tables: {last: latest_cpu, dur: duration_cpu}, on: ["host", "IP"])

// === 2) Carga y pivoteo de metadatos ===
meta_data =
    from(bucket: "meta")
        |> range(start: 0)
        |> filter(fn: (r) => r._measurement == "inventario")
        |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
        |> filter(fn: (r) => r.Categoria == "Servidor")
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
            ],
        )

// === 3) Unión, enriquecimiento y escritura de alertas ===
enriched_alert =
    join(tables: {cpu: alert_data, meta: meta_data}, on: ["IP"])
        |> filter(fn: (r) => r._value > 2)
        |> map(
            fn: (r) =>
                ({
                    _time: now(),
                    _measurement: "alerts",
                    _field: "cpu_usage",
                    _value: r._value,
                    host: r.host_name,
                    IP: r.IP,
                    message:
                        "🚨 CPU Alert on " + r.host_name + ": " + string(v: r._value)
                            +
                            "% (Duration: " + string(v: r.duration_minutes) + " min)",
                    severity: if r._value > 90 then "critical" else "warning",
                    level: if r._value > 20 then "critical" else "warning",
                    duration: r.duration_minutes,
                    clinica: r.Clinica,
                    pais: r.Pais,
                    categoria: r.Categoria,
                    sistema: r.Sistema,
                }),
        )
        |> to(bucket: "alerts")