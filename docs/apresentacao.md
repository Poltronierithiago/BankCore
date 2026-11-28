# Roteiro de defesa

O BankCore foi desenvolvido para substituir um sistema legado de movimentações financeiras. A prioridade é garantir que nenhum lançamento seja duplicado e que o saldo permaneça consistente mesmo quando várias operações acontecem simultaneamente.

Escolhi Python e FastAPI por simplicidade, validação e documentação automática. Separei a API, as regras de negócio e a infraestrutura de banco. Utilizei SQLite para facilitar a execução acadêmica, mas recomendo PostgreSQL para produção devido à concorrência por linha e opções de replicação.

Os valores são armazenados em centavos. Cada lançamento e a atualização do saldo acontecem na mesma transação. Uma chave de idempotência evita duplicidade caso o cliente repita uma requisição após perder a resposta. O saldo histórico é calculado a partir das movimentações registradas até a data solicitada.

Na demonstração, cadastro um cliente, crio uma conta, deposito R$ 100 e retiro R$ 30. O saldo atual fica em R$ 70, mas posso consultar os R$ 100 no instante do depósito. Também demonstro a repetição de uma chave e a rejeição de saldo insuficiente.

Para alta demanda, proponho réplicas da API, PostgreSQL, monitoramento e controle de carga. Em caso de indisponibilidade do banco, prefiro rejeitar temporariamente a operação a confirmar um valor que não foi persistido. A segurança local usa chave de serviço; em produção seriam necessárias autenticação individual, autorização por conta, criptografia e auditoria.

## Perguntas possíveis

**Por que não microsserviços?** O escopo é pequeno e exige atomicidade. A separação modular permite evoluir sem custo inicial de coordenação distribuída.

**Como evitar dois saques simultâneos acima do saldo?** O bloqueio de escrita é adquirido antes da leitura e mantido até o commit. O segundo saque lê o saldo atualizado.

**E se a resposta cair depois do commit?** Repetir a mesma chave retorna o lançamento existente sem debitar novamente.

**O sistema está pronto para produção?** Não. É um protótipo testado localmente. A arquitetura de produção requer migração, controles de segurança e testes de carga e recuperação.
