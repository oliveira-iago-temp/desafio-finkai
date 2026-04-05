### Record Categorizer

Solução em **Python** para o desafio **LLM-powered Record Categorizer**: classificar linhas de texto parecidas com lançamentos de extrato e devolver **JSON estruturado** por registro. O texto completo do desafio está em [`challenge.md`](challenge.md).

---

### Resumo

- **Entrada:** linhas curtas de texto (ex.: `Supermarket`, `Ifood`, `Transfer 100 to Alex`).
- **Processamento:** classificação via **LLM**.
- **Saída:** JSON com categorias normalizadas e campos extraídos (valor, moeda, direção, confiança, etc.).

---

### O que este repositório entrega

| Item | Implementação |
|------|----------------|
| LLM | API **Groq** (`chat.completions`) |
| Categorias | **15 categorias sugeridas** no enunciado, fixas em `main.py` |
| Validação | Checagem de schema após a resposta do modelo (chaves, `category` permitida, `original` igual à entrada, `direction`, `amount`, `confidence`) |
| Entrada | Linhas não vazias por **stdin** ou **arquivo** (`python main.py caminho.txt`) |
| Saída | Array JSON no **stdout** (indentado) |
| Testes | `pytest` em `tests/`, **sem chamadas de rede** (mocks) |

---

### LLM e configuração

| Configuração | Valor |
|--------------|--------|
| **Provedor** | [Groq](https://console.groq.com/) |
| **Modelo padrão** | `llama-3.3-70b-versatile` |
| **Onde alterar** | Constante `MODEL` em [`main.py`](main.py) |
| **Chave de API** | Variável de ambiente **`API_KEY`** (arquivo `.env` na raiz do projeto) |

> **Nota:** outros modelos disponíveis da Groq podem ser usados trocando `MODEL`. A lista oficial de IDs está na documentação da Groq.

---

### Como rodar

1. **Python 3.10+** recomendado.

2. Criar ambiente virtual e instalar dependências:

   ```bash
   cd desafio-finkai
   python3 -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Criar **`.env`** na **raiz** do repositório:

   ```env
   API_KEY=sua_chave_groq
   ```

4. Executar com o arquivo de exemplo ou com stdin:

   ```bash
   python main.py records.txt
   # ou
   python3 main.py records.txt
   ```

O resultado aparece no **terminal (stdout)**. Mensagens de erro vão para **stderr**.

[`records.txt`](records.txt) repete os cinco exemplos do enunciado e acrescenta linhas extras com valores, moedas e nomes de estabelecimento (estilo extrato) para exercitar extração de `amount`, contraparte e categorias.

---

### Códigos de saída do programa

| Código | Significado |
|--------|-------------|
| **0** | Sucesso |
| **1** | Falha na API Groq, resposta vazia, JSON inválido ou falha na validação do schema |
| **2** | `API_KEY` ausente, erro ao abrir/ler o arquivo de entrada, ou nenhuma linha válida na entrada |

---

### Testes automatizados (mock)

Não usam internet nem chave real:

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

---

### Estrutura dos arquivos

| Caminho | Descrição |
|---------|-----------|
| [`main.py`](main.py) | CLI, prompt, chamada Groq, parse e validação |
| [`tests/test_main.py`](tests/test_main.py) | Testes unitários |
| [`requirements.txt`](requirements.txt) | Dependências (`groq`, `python-dotenv`, `pytest`) |
| [`records.txt`](records.txt) | Entrada de exemplo |
| [`challenge.md`](challenge.md) | Enunciado original |