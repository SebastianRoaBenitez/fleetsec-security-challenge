# A. Indicadores de compromiso (IOC)

Incidente: compromiso de credenciales IAM svc-monitoring con
exfiltracion de S3. Ventana 02:14 a 03:10 UTC.

| Tipo | Indicador | Contexto |
| --- | --- | --- |
| IP | 185.220.101.22 | Origen del ataque, nodo Tor |
| Usuario IAM | svc-monitoring | Credencial comprometida |
| Politica | AdministratorAccess | Escalacion 02:17 |
| Bucket | fleetpay-prod-drivers | 387 GetObject/min, 45.7 GB |
| KMS | prod-data-key | 12 Decrypt |
| IP interna | 10.0.2.45:39201 | Egreso 49 GB en 38 min a la IP atacante |
| Imagen | attacker/exfiltrate:latest | Task ECS en cluster prod |
| Instancia | i-0abc1234def56789 | GuardDuty Trojan:EC2/DNSDataExfiltration |
| Accion | DeleteTrail | Bloqueado por SCP |

## Enriquecimiento IP 185.220.101.22

- VirusTotal: 6/93 motores la marcan maliciosa, proxy, historial Log4j CVE-2021-44228.
- AbuseIPDB: 100% Critical, 4.856 reportes, berlin01.tor-exit.artikel10.org, Berlin.
- Shodan: Tor exit node, Artikel10 e.V., AS60729, puertos 80, 443, 9001, 9002.

Conclusion: IP maliciosa confirmada, Tor exit node. El escenario
indica AS213151, las fuentes reales reportan AS60729.

## Threat Intel Set para GuardDuty

Archivo threat-intel.txt con una IP por linea. Carga por CLI:

    aws s3 cp docs/ir/threat-intel.txt s3://BUCKET/threat-intel.txt
    aws guardduty create-threat-intel-set --detector-id DETECTOR_ID --name fleetsec-iocs --format TXT --location https://s3.amazonaws.com/BUCKET/threat-intel.txt --activate

O por Terraform con aws_s3_object y aws_guardduty_threatintelset
apuntando a la URL HTTPS del objeto en S3, activate = true.

## Patrones de comportamiento

- Volumen anomalo: 387 GetObject por minuto, 45.7 GB en total,
  frente a un patron normal de usuario de servicio de monitoreo.
- Velocidad: egreso de 49 GB en 38 minutos por VPC Flow Logs,
  sostenido, no rafaga corta.
- Horario: actividad 02:14 a 03:10 UTC, fuera de la ventana
  operativa normal del servicio.
- Secuencia: login, escalacion en 3 minutos, enumeracion,
  exfiltracion, persistencia en ECS e intento de borrar logs.
  Patron de atacante humano, no de job automatizado.
- Anonimizacion: origen en Tor exit node confirmado.

## Presencia en MISP / OTX

Pendiente de verificacion manual en MISP y AlienVault OTX: buscar
185.220.101.22 y registrar si existe en feeds, pulsos asociados y
fecha de primer avistamiento. Aun sin ese dato, AbuseIPDB con 100%
y 4.856 reportes y Shodan confirmando Tor exit node bastan para
tratarla como maliciosa e incluirla en el Threat Intel Set.
