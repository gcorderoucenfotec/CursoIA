# Procedimiento de cierre de factura contra orden de compra

Script: [procedimiento_factura.py](./procedimiento_factura.py)

## Estados finales

| Estado | Significado |
|---|---|
| `LISTA` | Pasa a revisión humana ordinaria. |
| `REVISION` | Requiere revisión humana antes de pagar. |
| `DATOS_FALTANTES` | Falta un dato necesario para cerrar. |

## Reglas

Se evalúan en este orden:

1. **P2, falta el ID de la orden:** si la factura no tiene `orden_id`, cierra en `DATOS_FALTANTES`.
2. **P2, orden no encontrada:** si la consulta devuelve `no_encontrada` para el ID correcto, cierra en `DATOS_FALTANTES`.
3. **Fallo técnico:** si tras 2 intentos no hay una respuesta válida, cierra en `REVISION`.
4. **P2, diferencia:** si la orden existe y la diferencia absoluta entre `total_crc` de la factura y de la orden es mayor a ₡1 000, cierra en `REVISION`.
5. **P1, monto alto:** si la orden está verificada y la factura es igual o mayor a ₡250 000, cierra en `REVISION`.
6. **P4, lista:** si la orden está verificada, la diferencia es de hasta ₡1 000 y la factura es menor a ₡250 000, cierra en `LISTA`.

## Consulta de la orden

La consulta por defecto es `consultar_desde_archivo(orden_id)`, que lee `Facturas/ordenes.json` y devuelve un diccionario:

```python
{"estado": "encontrada", "id": "OC100", "total_crc": 3090, "verificada": False}
```

Valores válidos de `estado`: `encontrada`, `no_encontrada` o `sin_respuesta`.
Si la orden está `encontrada` pero `verificada` es `false`, el resultado es REVISION ("Orden no verificada").

- Solo se acepta una respuesta si `id` coincide con el `orden_id` de la factura.
- Si la respuesta es `sin_respuesta` o tiene un ID incorrecto, se repite la consulta una vez más.

## Ejecución

Sin una consulta configurada, el procedimiento registra `sin_respuesta` en ambos intentos y cierra en `REVISION` por fallo técnico:

```powershell
cd "C:\Users\riveraga\LE en Agentic AI\Agent"
..\analisis_factura\.venv\Scripts\python.exe procedimiento_factura.py
```

Sin argumentos, lee `..\Facturas\Fact-0001.json`. Para otro archivo, indique la ruta como primer argumento.

El código de salida es `0` solo si el estado es `LISTA`, y `1` en cualquier otro caso.

## Salida

Cada intento deja una línea con la observación y la acción. Al final se imprimen:

- Estado final
- Regla aplicada o fallo técnico
- Evidencia (IDs, totales y diferencia)
