# BankCore — Sistema de movimentações financeiras

Projeto acadêmico de Engenharia de Software. API REST para créditos, débitos, extratos e posição consolidada atual ou histórica de clientes. Todos os valores são inteiros em centavos de real (10000 = R$ 100,00).

## Executar localmente

Requisitos: Python 3.11 ou superior e Git (opcional para execução).

No terminal, dentro da pasta BankCore:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BANK_API_KEY = 'chave-local-de-demonstracao'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export BANK_API_KEY='chave-local-de-demonstracao'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000/docs. Clique em Try it out em cada operação e preencha o cabeçalho x-api-key com a chave configurada. O banco é criado automaticamente. BANK_DB permite configurar outro caminho de banco.

## Demonstração no Swagger

1. POST /clients: `{"name":"Cliente Demonstração"}`. Copie o id retornado.
2. POST /accounts: `{"client_id":"ID_DO_CLIENTE"}`. Copie o id da conta.
3. POST /accounts/{account_id}/movements: use Idempotency-Key `deposito-1` e corpo `{"kind":"credit","amount":10000}`. Salve o created_at retornado.
4. Repita a mesma operação com a mesma chave: o saldo não muda.
5. Faça um débito com chave `saque-1` e corpo `{"kind":"debit","amount":3000}`.
6. GET /clients/{client_id}/balance: saldo 7000 (R$ 70,00). Informe em at o created_at do depósito para consultar saldo histórico de 10000.
7. GET /accounts/{account_id}/movements: extrato paginado.
8. Tente debitar 8000 com chave nova: resposta 409, sem alteração de saldo.

## Testes

Windows: `.\.venv\Scripts\python.exe -m pytest -q -W error` e `.\.venv\Scripts\python.exe -W error -m compileall -q -f app tests`.

Linux/macOS: `python -m pytest -q -W error` e `python -W error -m compileall -q -f app tests`.

Os testes utilizam banco temporário e não alteram dados locais. Cinco testes cobrem histórico, repetição, conflito de chave, validação, concorrência, autenticação e consolidação.

## Estrutura

- app/main.py: API, validação e autenticação.
- app/service.py: regras de negócio e consultas SQL.
- app/db.py: conexão, esquema e controle transacional.
- tests/: testes automatizados.
- docs/arquitetura.md: decisões técnicas, riscos e evolução.
- docs/apresentacao.md: roteiro para defesa.

## Publicação no GitHub

Crie um repositório público vazio chamado bankcore em https://github.com/new. No terminal da pasta do projeto:

```bash
git init
git add .
git commit -m "Implementa BankCore"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/bankcore.git
git push -u origin main
```

Substitua SEU_USUARIO pelo seu usuário. Confira se o README e docs aparecem publicamente. Não publique dados reais nem chaves. A publicação depende da sua conta GitHub.

## Limites

Protótipo acadêmico funcional, não homologado para produção bancária. SQLite e autenticação por chave de serviço são escolhas locais; PostgreSQL, autorização granular, alta disponibilidade e controles operacionais são propostas de evolução, não funcionalidades já implantadas.
