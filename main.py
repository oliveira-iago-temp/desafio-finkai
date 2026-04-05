import json
import os
import re
import sys
from typing import TextIO

from dotenv import load_dotenv
from groq import Groq, GroqError

CATEGORIES = [
    "grocery",
    "restaurant",
    "food_delivery",
    "ride_hailing",
    "transfer",
    "shopping",
    "subscription",
    "utilities",
    "health",
    "education",
    "travel",
    "entertainment",
    "salary",
    "fees",
    "other",
]

REQUIRED_KEYS = (
    "original",
    "category",
    "merchant_or_counterparty",
    "direction",
    "amount",
    "currency",
    "confidence",
)

# ID do Modelo da Groq
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """
Tarefa: classificar cada linha de extrato e devolver um array JSON (um objeto por linha, mesma ordem). Sem markdown, sem texto fora do JSON.

Categorias (use exatamente uma por linha):
""" + ", ".join(CATEGORIES) + """

Campos de cada objeto:
- original: copia EXATA da linha de entrada (nao reformule)
- category: uma das categorias acima; se nao couber, other
- merchant_or_counterparty: loja, servico ou pessoa identificavel; senao null
- direction: in | out | null (entrada de dinheiro, saida, ou incerto)
- amount: numero (ponto decimal) ou null; se a linha tiver virgula decimal tipo 12,50 ou 1.234,56 BR, converta para float corretamente
- currency: codigo ISO de 3 letras. R$, reais, BRL na linha => BRL. USD, $ em contexto US, "dolar" => USD. Outra moeda explicita => ISO correspondente. So use BRL se for claramente real ou se nao houver pista e o contexto for Brasil
- confidence: numero de 0 a 1

Exemplo de entrada (2 linhas) e saida:
Linhas:
1. Transfer 100 to Alex
2. Luz R$ 187,42 fatura

Saida:
[
  {"original":"Transfer 100 to Alex","category":"transfer","merchant_or_counterparty":"Alex","direction":"out","amount":100,"currency":"BRL","confidence":0.92},
  {"original":"Luz R$ 187,42 fatura","category":"utilities","merchant_or_counterparty":null,"direction":"out","amount":187.42,"currency":"BRL","confidence":0.78}
]
"""


def read_records(argv: list[str], stdin: TextIO) -> list[str]:
    if len(argv) > 1:
        path = argv[1]
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    else:
        raw = stdin.read()
    return [ln.strip() for ln in raw.splitlines() if ln.strip()]


def extract_json_array(text: str) -> str:
    """Tira o markdown em volta do json"""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, count=1, flags=re.IGNORECASE)
        text = re.sub(r"\s*```\s*$", "", text)
    return text.strip()


def _is_real_number(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate_results(lines: list[str], data: object) -> list[dict]:
    """Confere se a resposta do modelo está no padrao e se cada item bate com a linha certa."""
    if not isinstance(data, list):
        raise ValueError("Resposta nao e um array JSON")
    if len(data) != len(lines):
        raise ValueError(
            f"Esperado {len(lines)} itens, veio {len(data)}"
        )
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Item {i} nao e um objeto")
        for k in REQUIRED_KEYS:
            if k not in item:
                raise ValueError(f"Item {i} sem chave {k!r}")
        cat = item["category"]
        if cat not in CATEGORIES:
            raise ValueError(
                f"Item {i}: category {cat!r} invalida"
            )
        if item["original"] != lines[i]:
            raise ValueError(
                f"Item {i}: original nao bate com a entrada"
            )
        direction = item["direction"]
        if direction not in (None, "in", "out"):
            raise ValueError(
                f"Item {i}: direction invalida (use in, out ou null)"
            )
        amount = item["amount"]
        if amount is not None and not _is_real_number(amount):
            raise ValueError(f"Item {i}: amount deve ser numero ou null")
        conf = item["confidence"]
        if not _is_real_number(conf):
            raise ValueError(f"Item {i}: confidence deve ser numero")
        if not 0 <= conf <= 1:
            raise ValueError(f"Item {i}: confidence fora de [0, 1]")
    return data


def fetch_classification(lines: list[str], *, client: Groq, model: str = MODEL) -> str:
    """Envia as linhas pro Groq e devolve a resposta ainda em texto"""
    user_content = "Registros (na ordem):\n" + "\n".join(
        f"{n}. {line}" for n, line in enumerate(lines, start=1)
    )
    reply = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0,
    )
    return (reply.choices[0].message.content or "").strip()


def process_model_response(raw_text: str, lines: list[str]) -> list[dict]:
    """Transforma o texto em json e valida com validate_results"""
    if not raw_text:
        raise ValueError("Resposta do modelo vazia")
    payload = json.loads(extract_json_array(raw_text))
    return validate_results(lines, payload)


def main() -> None:
    # 1. Variaveis de ambiente (chave da API)
    load_dotenv()
    key = os.getenv("API_KEY")
    if not key or not key.strip():
        print("Defina API_KEY no arquivo .env", file=sys.stderr)
        sys.exit(2)

    # 2. Entrada: arquivo
    try:
        lines = read_records(sys.argv, sys.stdin)
    except OSError as e:
        print(f"Erro ao ler entrada: {e}", file=sys.stderr)
        sys.exit(2)

    # 3. Nada para processar
    if not lines:
        print("Nenhum registro na entrada", file=sys.stderr)
        sys.exit(2)

    # 4. LLM
    client = Groq(api_key=key)
    try:
        raw_text = fetch_classification(lines, client=client)
    except GroqError as e:
        print(f"Erro na API Groq: {e}", file=sys.stderr)
        sys.exit(1)

    # 5. JSON + validacao do resultado do modelo
    try:
        validated = process_model_response(raw_text, lines)
    except json.JSONDecodeError as e:
        print("JSON invalido na resposta do modelo:", e, file=sys.stderr)
        print(raw_text[:500], file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    # 6. Saida final
    print(json.dumps(validated, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
