"""Recupera evidências de um snapshot por meio de seleção local de fontes."""
import json
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

from .setup_copilot import ROOT

TOPICS = {
    "cvm": ("balanço da Petrobras: receita, lucro e margem", r"balanco|lucro|receita|fatur|margem|itr|demonstrativo"),
    "bcb": ("taxa básica de juros Selic", r"selic|juros"),
    "ipca": ("inflação brasileira pelo IPCA", r"inflacao|ipca"),
    "usd": ("cotação do dólar em reais", r"dolar|cambio"),
    "ibge": ("manchetes econômicas do IBGE", r"noticia|manchete|ibge"),
    "close": ("último fechamento ajustado da ação", r"fech|preco|cotacao"),
    "risk": ("perda e limite de risco VaR", r"risco|perda|\bvar\b"),
    "screen": ("resultado e conflitos do scanner", r"scanner|triagem|conflit|destaque"),
}

INDICATORS = {
    "bcb": ("Meta Selic", "% ao ano"),
    "ipca": ("IPCA mensal", "%"),
    "usd": ("Dólar de venda", " reais por dólar"),
}


def select_evidence(question, candidates):
    executable = ROOT / "llama-cli.exe"
    model = ROOT / "model.gguf"
    if not executable.is_file() or not model.is_file():
        raise RuntimeError("Modelo local ausente.")
    schema = {
        "type": "array", "items": {"type": "string", "enum": candidates},
        "minItems": 1, "maxItems": len(candidates),
    }
    choices = {key: TOPICS[key][0] for key in candidates}
    prompt = (
        "<|im_start|>system\nSelecione as fontes necessárias à pergunta. Responda somente com uma lista JSON "
        f"de identificadores. Fontes: {json.dumps(choices, ensure_ascii=False)}<|im_end|>\n"
        f"<|im_start|>user\n{question}<|im_end|>\n<|im_start|>assistant\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        prompt_file = Path(tmp) / "prompt.txt"
        prompt_file.write_text(prompt, encoding="utf8")
        process = subprocess.run(
            [str(executable), "-m", str(model), "-f", str(prompt_file), "--json-schema", json.dumps(schema),
             "--no-conversation", "--no-display-prompt", "--simple-io", "--temp", "0", "--seed", "42",
             "-c", "1024", "-n", "48", "-t", "4"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding="utf8", errors="replace", timeout=45, check=True,
        )
    keys, _ = json.JSONDecoder().raw_decode(process.stdout.lstrip())
    if not isinstance(keys, list) or not keys or any(key not in candidates for key in keys):
        raise ValueError("Seleção de fontes inválida.")
    return list(dict.fromkeys(keys))


def number(value, digits=2):
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def context_evidence(context, key, asset):
    record = context.get("record")
    if not record or (key == "cvm" and asset != "PETR4"):
        return []
    data = record["data"]
    if key == "ibge":
        items = [dict(text=item["title"], date=item["published"][:10], source="IBGE", url=item["url"])
                 for item in data[:3]]
    elif key == "cvm":
        text = (f"Petrobras acumulou receita de R$ {number(data['revenue']/1e9)} bilhões e lucro de "
                f"R$ {number(data['profit']/1e9)} bilhões desde janeiro. A margem foi de {number(data['margin'])}%.")
        items = [dict(text=text, date=data["period"], source=f"CVM · ITR versão {data['version']}", url=record["url"])]
    else:
        label, unit = INDICATORS[key]
        rate = number(data["rate"], 4 if key == "usd" else 2)
        items = [dict(text=f"{label}: {rate}{unit}.", date=data["date"], source="Banco Central", url=record["url"])]
    for item in items:
        item["known"] = record["known"]
        if context.get("failure"):
            item["text"] += " A última atualização falhou. Esta é a versão arquivada."
    return items


def evidence(data, key, asset):
    if key in ("cvm", "ibge") or key in INDICATORS:
        return context_evidence(data.get("context", {}).get(key, {}), key, asset)
    if not data.get("history"):
        return []
    last = data["history"][-1]
    scanner = data.get("scanner") or {}
    if key == "close" and last.get(asset) is not None:
        text = f"Fechamento ajustado de {asset}: R$ {number(last[asset])}."
        source, url = "Snapshot de preços", "#overview"
    else:
        if scanner.get("run") != data["run"] or scanner.get("date") != last["date"]:
            return []
        card = next((c for c in scanner["cards"] if c["asset"] == asset), None)
        if not card:
            return []
        if key == "risk" and card["var"] is not None and card["var"] < 0 and card["realized"] is not None:
            text = (f"{asset} teve retorno de {number(card['realized'])}%. "
                    f"O limite diário estimado pelo VaR de 99% era {number(card['var'])}%.")
            source, url = "GJR-GARCH-t", "#risco"
        elif key == "screen":
            text = f"{asset} · {card['status']}. " + " ".join(card["missing"] + card["conflicts"])
            source, url = "Scanner", "#scanner"
        else:
            return []
    expected = scanner.get("expected")
    if expected and expected > last["date"]:
        text += f" O pregão esperado no relatório era {expected}."
    return [dict(text=text, date=last["date"], source=source, url=url)]


def answer(data, question, asset, choose=select_evidence):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 300 or asset not in ("PETR4", "VALE3"):
        raise ValueError("Pergunta ou ativo inválido.")
    text = unicodedata.normalize("NFKD", question.strip().lower()).encode("ascii", "ignore").decode()
    tickers = set(re.findall(r"\b[a-z]{4}\d{1,2}\b", text))
    aliases = {"PETR4": r"\bpetr4\b|\bpetrobras\b", "VALE3": r"\bvale3?\b"}
    symbols = [name for name, pattern in aliases.items() if re.search(pattern, text)]
    keys = [key for key, (_, pattern) in TOPICS.items() if re.search(pattern, text)]
    if "usd" in keys and not symbols and "close" in keys:
        keys.remove("close")
    unsupported = r"\d{4}|\d/\d|ontem|amanha|semana passada|passado|proxim|previs|preve|\b(?:compre|comprar|vender)\b"
    result = dict(run=data["run"], snapshot=data["snapshot"], items=[], missing=[], model=None)
    if not keys or tickers - {"petr4", "vale3"} or len(symbols) > 1 or re.search(unsupported, text):
        return result
    selected = choose(question, keys)
    result["model"] = "Qwen2.5-0.5B-Instruct · local"
    result["missing"] = [TOPICS[key][0] for key in keys if key not in selected]
    for key in selected:
        if key not in keys:
            raise ValueError("Fonte fora do escopo da consulta.")
        items = evidence(data, key, symbols[0] if symbols else asset)
        if items:
            result["items"].extend(items)
        else:
            result["missing"].append(TOPICS[key][0])
    return result
