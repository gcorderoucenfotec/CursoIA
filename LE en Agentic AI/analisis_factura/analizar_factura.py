"""Valida si una factura en JSON contiene los datos mínimos requeridos."""
import json
import sys
from pathlib import Path

# Campo -> descripción. Basado en los datos típicos de una factura electrónica.
CAMPOS_REQUERIDOS = {
    "numero_factura": "Número o consecutivo de la factura",
    "fecha_emision": "Fecha de emisión",
    "emisor": "Datos del emisor (nombre e identificación)",
    "receptor": "Datos del receptor/cliente (nombre e identificación)",
    "detalle": "Líneas de detalle (descripción, cantidad, precio unitario, monto)",
    "impuestos": "Desglose de impuestos (por ejemplo IVA)",
    "subtotal": "Subtotal antes de impuestos",
    "total_crc": "Total de la factura",
    "moneda": "Moneda de la factura",
    "condicion_venta": "Condición de venta (contado, crédito, etc.)",
    "medio_pago": "Medio de pago",
}


def analizar(factura: dict) -> dict:
    """Devuelve los campos presentes, faltantes y las observaciones de calidad."""
    presentes = [c for c in CAMPOS_REQUERIDOS if factura.get(c) not in (None, "", [], {})]
    faltantes = [c for c in CAMPOS_REQUERIDOS if c not in presentes]

    observaciones = []
    total = factura.get("total_crc")
    if total is not None and not isinstance(total, (int, float)):
        observaciones.append("total_crc debe ser numérico.")
    detalle = factura.get("detalle")
    if isinstance(detalle, list) and isinstance(total, (int, float)):
        suma = sum(linea.get("monto") or 0 for linea in detalle if isinstance(linea, dict))
        subtotal = factura.get("subtotal")
        if isinstance(subtotal, (int, float)) and suma and suma != subtotal:
            observaciones.append(f"La suma de las líneas ({suma}) no coincide con subtotal ({subtotal}).")
        impuestos = factura.get("impuestos") or []
        iva = sum(i.get("monto") or 0 for i in impuestos if isinstance(i, dict))
        if isinstance(subtotal, (int, float)) and subtotal + iva != total:
            observaciones.append(f"subtotal + impuestos ({subtotal + iva}) no coincide con total_crc ({total}).")

    return {
        "completa": not faltantes,
        "presentes": presentes,
        "faltantes": {c: CAMPOS_REQUERIDOS[c] for c in faltantes},
        "observaciones": observaciones,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "Facturas" / "Fact-0001.json"
    factura = json.loads(ruta.read_text(encoding="utf-8"))
    resultado = analizar(factura)

    print(f"Archivo: {ruta}")
    print(f"Completa: {'SÍ' if resultado['completa'] else 'NO'}")
    print(f"Campos presentes ({len(resultado['presentes'])}): {', '.join(resultado['presentes'])}")
    if resultado["faltantes"]:
        print("Campos faltantes:")
        for campo, descripcion in resultado["faltantes"].items():
            print(f"  - {campo}: {descripcion}")
    for obs in resultado["observaciones"]:
        print(f"Observación: {obs}")
    return 0 if resultado["completa"] and not resultado["observaciones"] else 1


if __name__ == "__main__":
    sys.exit(main())
