"""Extrae de los logs de un RUN las líneas que contienen cada X-Request-ID registrado por la suite.

Uso:  py scripts\\filtrar_logs_por_rid.py docs\\evidencias\\RUNxx
Entrada : <dir>/evidencias.jsonl (rid + prueba)  y  <dir>/logs/*.log (salida de cada servicio)
Salida  : <dir>/logs_por_rid/<prueba>_<rid>.txt  (una por rid) y un resumen en consola.
Nunca copia líneas que parezcan cookies, tokens o contraseñas (se enmascaran).
"""
import codecs
import json
import re
import sys
from pathlib import Path

MASCARA = re.compile(r"(?i)(cookie|set-cookie|session_token|token|password|secret|secreto)\s*[=:]\s*\S+")


def _leer(ruta: Path) -> list[str]:
    """Los logs que guarda PowerShell (Tee-Object) están en UTF-16; los de los servicios levantados por las pruebas, en UTF-8."""
    datos = ruta.read_bytes()
    if datos[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) or (len(datos) > 1 and datos[1] == 0):
        texto = datos.decode("utf-16", errors="replace")
    else:
        texto = datos.decode("utf-8", errors="replace")
    return texto.splitlines()


def main(carpeta: Path) -> int:
    registros = [json.loads(l) for l in (carpeta / "evidencias.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    logs = {p.name: _leer(p) for p in sorted((carpeta / "logs").glob("*.log")) + sorted(carpeta.glob("servicio_*.log"))}
    salida = carpeta / "logs_por_rid"
    salida.mkdir(exist_ok=True)
    vistos = set()
    for reg in registros:
        rid = reg.get("rid")
        if not rid or rid in vistos:
            continue
        vistos.add(rid)
        lineas = [f"# {reg['prueba']} · rid={rid} · {reg['ts']}"]
        for nombre, contenido in sorted(logs.items()):
            hallazgos = [MASCARA.sub(r"\1=***", l) for l in contenido if rid in l]
            if hallazgos:
                lineas.append(f"\n## {nombre} ({len(hallazgos)} líneas)")
                lineas.extend(hallazgos)
        (salida / f"{reg['prueba']}_{rid}.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"{reg['prueba']:<16} rid={rid}  servicios con líneas: {sum(1 for n, c in logs.items() if any(rid in l for l in c))}")
    print(f"{len(vistos)} rid filtrados en {salida}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
