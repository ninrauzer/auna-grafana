option task = { 
  name: "Ram Alert",
  every: 5m,
}



ram_data =
    from(bucket: "servicestatus")
        |> range(start: -5m)
        // Considera los últimos 5 minutos
        |> filter(fn: (r) => r["_measurement"] == "nagios_service")
        |> filter(fn: (r) => r["service"] == "Memory_Usage")
        // Solo el servicio de CPU
        |> group(columns: ["host"])
        // Agrupa por host
        |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
        // Calcula la media por ventana de 1 minuto
        |> keep(columns: ["_time", "host", "_value"])

// Conserva columnas necesarias
// Obtiene el último valor registrado por host
latest_ram = ram_data |> last()

// Calcula la duración (en minutos) en que el CPU ha estado por encima del 70%
duration_ram =
    ram_data
        |> filter(fn: (r) => r["_value"] > 20)
        |> group(columns: ["host"])
        |> count(column: "_value")
        |> rename(columns: {"_value": "duration_minutes"})

// Une el último valor con la duración del exceso
alert_data = join(tables: {a: latest_ram, b: duration_ram}, on: ["host"])

// Prepara el formato final de la alerta y asegura que existe una columna _value
alert_data
    |> filter(fn: (r) => r["_value"] > 20)
    |> map(
        fn: (r) =>
            ({
                _time: now(),
                _measurement: "alerts",
                _field: "memory_usage",
                _value: r._value,
                host: r.host,
                message:
                    "🚨 Memory Alert on " + r.host + ": " + string(v: r._value) + "% (Duration: "
                        +
                        string(v: r.duration_minutes) + " min)",
                severity: if r._value > 85 then "critical" else "warning",
                duration: r.duration_minutes,
                avg_cpu: r._value,
            }),
    )
    |> to(bucket: "alerts")
