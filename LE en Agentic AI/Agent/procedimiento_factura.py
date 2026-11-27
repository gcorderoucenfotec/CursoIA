"""Procedimiento de cierre de factura contra su orden de compra."""
import json
import sys
from pathlib import Path

UMBRAL_DIFERENCIA = 1000
UMBRAL_ALTO_VALOR = 250000
INTENTOS_CONSULTA = 2

LISTA = "LISTA"
REVISION = "REVISION"
DATOS_FALTANTES = "DATOS_FALTANTES"


def consultar_orden(orden_id, consultar, log):
    """Consulta la orden hasta 2 veces. Devuelve (estado_consulta, respuesta).

    `consultar(orden_id)` debe devolver un dict con: estado ("encontrada",
    "no_encontrada" o "sin_respuesta"), id y total_crc.
    """
    for intento in range(1, INTENTOS_CONSULTA + 1):
        respuesta = consultar(orden_id) if consultar else {}
        estado = respuesta.get("estado", "sin_respuesta")
        id_coincide = respuesta.get("id") == orden_id

        if id_coincide and estado == "no_encontrada":
            log.append(f"Intento {intento}: orden {orden_id} no_encontrada. Acción: cerrar en DATOS_FALTANTES.")
            return "no_encontrada", None
        if id_coincide and estado == "encontrada":
            log.append(f"Intento {intento}: orden {orden_id} encontrada con ID coincidente. Acción: aceptar respuesta.")
            return "encontrada", respuesta

        log.append(
            f"Intento {intento}: respuesta '{estado}' con id {respuesta.get('id')!r}. "
            "Acción: repetir consulta."
        )
    return "fallo_tecnico", None


RUTA_ORDENES = Path(__file__).resolve().parent.parent / "Facturas" / "ordenes.json"


def consultar_desde_archivo(orden_id, ruta=RUTA_ORDENES):
    """Busca la orden en ordenes.json y devuelve la respuesta que espera `consultar_orden`."""
    ordenes = json.loads(ruta.read_text(encoding="utf-8"))
    for orden in ordenes:
        if orden.get("orden_id") == orden_id:
            return {
                "estado": "encontrada",
                "id": orden_id,
                "total_crc": orden.get("total_crc"),
                "verificada": orden.get("verificada"),
            }
    return {"estado": "no_encontrada", "id": orden_id}


def cerrar(estado, regla, evidencia, log):
    return {"estado": estado, "regla": regla, "evidencia": evidencia, "log": log}


def procesar(factura, consultar=None):
    log = []
    orden_id = factura.get("orden_id")
    total = factura.get("total_crc")

    if not orden_id:
        log.append("Observación: la factura no tiene orden_id. Acción: cerrar. Motivo: falta ID de orden.")
        return cerrar(DATOS_FALTANTES, "P2: falta ID de la orden", None, log)

    resultado, orden = consultar_orden(orden_id, consultar, log)
    if resultado == "no_encontrada":
        return cerrar(DATOS_FALTANTES, "P2: orden no encontrada para el ID", {"orden_id": orden_id}, log)
    if resultado == "fallo_tecnico":
        log.append("Acción: cerrar en REVISION. Motivo: sin evidencia válida tras 2 intentos.")
        return cerrar(REVISION, "Fallo técnico: sin respuesta válida de la orden", {"orden_id": orden_id}, log)

    # Error corregido: antes no se revisaba "verificada", que P1 y P4 exigen.
    if orden.get("verificada") is not True:
        log.append(f"Observación: orden {orden_id} no verificada. Acción: cerrar en REVISION.")
        return cerrar(REVISION, "Orden no verificada", {"orden_id": orden_id}, log)

    total_orden = orden.get("total_crc")
    if not isinstance(total, (int, float)) or not isinstance(total_orden, (int, float)):
        return cerrar(DATOS_FALTANTES, "Falta total_crc en factura u orden", {"orden_id": orden_id}, log)

    diferencia = abs(total - total_orden)
    evidencia = {
        "orden_id": orden_id,
        "total_factura": total,
        "total_orden": total_orden,
        "diferencia_absoluta": diferencia,
    }

    if diferencia > UMBRAL_DIFERENCIA:
        return cerrar(REVISION, "P2: diferencia absoluta mayor a ₡1 000", evidencia, log)
    if total >= UMBRAL_ALTO_VALOR:
        return cerrar(REVISION, "P1: orden verificada y factura igual o mayor a ₡250 000", evidencia, log)
    return cerrar(LISTA, "P4: orden verificada, diferencia hasta ₡1 000 y factura menor a ₡250 000", evidencia, log)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "Facturas" / "Fact-0001.json"
    factura = json.loads(ruta.read_text(encoding="utf-8"))

    # Error corregido: antes era consultar=None, por lo que la consulta siempre devolvía sin_respuesta.
    resultado = procesar(factura, consultar=consultar_desde_archivo)

    for linea in resultado["log"]:
        print(linea)
    print(f"Estado final: {resultado['estado']}")
    print(f"Regla aplicada: {resultado['regla']}")
    print(f"Evidencia: {resultado['evidencia']}")
    return 0 if resultado["estado"] == LISTA else 1


if __name__ == "__main__":
    sys.exit(main())
