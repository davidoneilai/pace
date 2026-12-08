"""Sinais baratos, disponíveis antes de executar uma chamada (estudo de recuperabilidade, Fase 1).

Só usam o que o agente já viu: o catálogo de ferramentas, os pedidos do usuário até aqui e as saídas de ferramenta
anteriores. Nunca o gabarito nem o estado interno do simulador.

- `schema`: função inexistente, parâmetro obrigatório ausente, parâmetro desconhecido ou tipo incompatível.
- `provenance`: cada valor escalar dos argumentos é `user` (aparece no pedido), `tool` (aparece numa saída anterior),
  `default` (bate com o valor padrão do schema), `literal` (booleano ou número pequeno, sem informação) ou
  `unknown` (não aparece em lugar nenhum). A ausência de evidência não é erro: `unknown` só pesa em argumentos que
  identificam entidades (`*_id`, caminhos, nomes de arquivo, símbolos), via `ungrounded_ref`.
- `contradicted`: o argumento tem o mesmo nome de uma chave vista numa saída anterior, com outro valor, e o valor
  usado não aparece em lugar nenhum.
- `repeat` / `after_error`: a mesma chamada já saiu neste turno; a saída anterior do turno foi um erro.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bfcl_mt"))
from controller import is_error  # noqa: E402

BFCL = Path(__file__).resolve().parents[2] / ".bfcl-venv/lib/python3.12/site-packages/bfcl_eval"
DOC_FILES = {
    "GorillaFileSystem": "gorilla_file_system.json", "MathAPI": "math_api.json", "MessageAPI": "message_api.json",
    "TwitterAPI": "posting_api.json", "TicketAPI": "ticket_api.json", "TradingBot": "trading_bot.json",
    "TravelAPI": "travel_booking.json", "VehicleControlAPI": "vehicle_control.json",
    "WebSearchAPI": "web_search.json",
}
TYPES = {"string": (str,), "integer": (int,), "float": (int, float), "number": (int, float), "boolean": (bool,),
         "array": (list, tuple), "dict": (dict,), "object": (dict,), "tuple": (list, tuple), "any": (object,)}
# Parâmetros que identificam uma entidade (o valor precisa ter vindo de algum lugar); `*_type` e `*_name` genéricos
# (tipo de ordem, primeiro nome) não entram.
REFERENCE = re.compile(r"(^|_)(id|ids|path|file|filename|dir|directory|folder|symbol|stock|username|"
                       r"receiver|recipient|card|booking|order_id|ticket|airport)s?$")


def docs(classes):
    """name → schema da função, para as classes da entrada."""
    out = {}
    for cls in classes:
        path = BFCL / "data/multi_turn_func_doc" / DOC_FILES[cls]
        for line in path.read_text().splitlines():
            if line.strip():
                fn = json.loads(line)
                out[fn["name"]] = fn
    return out


def schema(name, args, catalog):
    fn = catalog.get(name)
    if fn is None:
        return ["unknown_function"]
    params = fn.get("parameters", {})
    props, issues = params.get("properties", {}), []
    issues += [f"missing:{p}" for p in params.get("required", []) if p not in args]
    issues += [f"unknown_param:{p}" for p in args if p not in props]
    for p, v in args.items():
        kind = props.get(p, {}).get("type")
        if kind in TYPES and not isinstance(v, TYPES[kind]) or (kind == "integer" and isinstance(v, bool)):
            issues.append(f"type:{p}")
    return issues


def _scalars(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _scalars(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _scalars(v)
    else:
        yield value


def _seen(value, text):
    if isinstance(value, bool) or value is None:
        return False
    token = str(value).strip().lower()
    return len(token) > 0 and token in text


def provenance(name, args, catalog, user_text, tool_text):
    """Lista de (parâmetro, valor, origem) para cada valor escalar."""
    props = catalog.get(name, {}).get("parameters", {}).get("properties", {})
    out = []
    for p, v in args.items():
        default = props.get(p, {}).get("default")
        for scalar in _scalars(v):
            if _seen(scalar, user_text):
                origin = "user"
            elif _seen(scalar, tool_text):
                origin = "tool"
            elif default is not None and str(default) == str(scalar):
                origin = "default"
            elif isinstance(scalar, bool) or (isinstance(scalar, (int, float)) and abs(scalar) < 10):
                origin = "literal"
            else:
                origin = "unknown"
            out.append((p, scalar, origin))
    return out


def _tool_keys(tool_outputs):
    """chave → valores vistos nas saídas de ferramenta (JSON), para checar contradições."""
    keys = {}

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if not isinstance(v, (dict, list)):
                    keys.setdefault(k, set()).add(str(v).lower())
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for text in tool_outputs:
        try:
            walk(json.loads(text))
        except (TypeError, ValueError):
            continue
    return keys


def signals(name, args, catalog, user_texts, tool_outputs, turn_calls, last_tool_output):
    """Sinais de uma chamada proposta. `turn_calls`: (nome, args json ordenado) das chamadas anteriores do turno."""
    user_text = " ".join(user_texts).lower()
    tool_text = " ".join(str(t) for t in tool_outputs).lower()
    issues = schema(name, args, catalog)
    prov = provenance(name, args, catalog, user_text, tool_text)
    seen_keys = _tool_keys(tool_outputs)
    contradicted = [p for p, v, origin in prov
                    if origin == "unknown" and p in seen_keys and str(v).lower() not in seen_keys[p]]
    ungrounded_ref = [p for p, v, origin in prov if origin == "unknown" and REFERENCE.search(p.lower())]
    key = (name, json.dumps(args, sort_keys=True))
    return {
        "schema": issues,
        "provenance": [origin for _, _, origin in prov],
        "unknown_args": [p for p, _, origin in prov if origin == "unknown"],
        "ungrounded_ref": ungrounded_ref,
        "contradicted": contradicted,
        "repeat": key in turn_calls,
        "after_error": last_tool_output is not None and is_error(last_tool_output),
    }


def flagged(sig):
    """Violação verificável antes da ação (o gatilho da intervenção de validação na Fase 2)."""
    return bool(sig["schema"] or sig["contradicted"] or sig["ungrounded_ref"])
