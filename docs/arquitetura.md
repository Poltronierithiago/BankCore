# Decisões técnicas e arquitetura

## Contexto e requisitos

O sistema legado apresenta lentidão, instabilidade e manutenção difícil. A solução registra créditos e débitos e fornece posição consolidada por cliente, inclusive em um instante passado. Prioriza integridade financeira sobre disponibilidade irrestrita. Assume moeda única BRL, contas sem cheque especial, movimentações efetivadas no momento do registro e acesso por serviço interno confiável. Não implementa transferências entre contas ou lançamentos retroativos.

## Arquitetura

Cliente HTTP → FastAPI (validação e autenticação) → serviço (regras e persistência SQL) → SQLite (transações e armazenamento). A separação modular facilita testes e manutenção sem introduzir rede entre serviços. Microsserviços adicionariam falhas distribuídas e coordenação de transações; não se justificam para o escopo inicial.

## Modelo de dados

Cliente 1:N Conta 1:N Movimentação. Identificadores UUID. Conta mantém saldo corrente; movimentação guarda tipo, valor positivo, instante UTC, saldo resultante e chave de idempotência única por conta. Índices por cliente e por conta/data auxiliam consultas. Chaves estrangeiras e restrições CHECK reforçam integridade. Não existem endpoints para editar ou apagar lançamentos. Correções futuras devem ser novos lançamentos compensatórios autorizados. O histórico não é inviolável contra acesso direto ao banco.

## Consistência e concorrência

Valores inteiros em centavos evitam arredondamento binário. A transação BEGIN IMMEDIATE obtém o bloqueio de escrita antes de ler o saldo. Validação, lançamento e atualização do saldo são atômicos: commit confirma tudo; rollback desfaz tudo. O SQLite serializa escritores, inclusive entre processos no mesmo host. WAL permite leitores durante escrita. A consulta consolidada usa uma transação de leitura para obter snapshot consistente. O saldo histórico soma créditos e subtrai débitos até o instante informado, inclusive. O instante é atribuído pelo servidor dentro da transação, não representa necessariamente o instante exato do commit; relógios devem ser sincronizados em produção.

## Falhas e idempotência

Uma chave repetida com os mesmos dados retorna o lançamento original; com dados diferentes retorna 409. Se a resposta se perder após commit, o cliente deve repetir com a mesma chave. Em falha antes do commit, a transação é revertida. Erros operacionais de banco retornam 503 com Retry-After. Clientes devem aplicar retentativas limitadas com backoff e jitter para 503 ou falhas de rede, mantendo a chave. Não repetir automaticamente erros de negócio. A idempotência implementada é de movimentações bem-sucedidas; cadastro e erros de negócio não têm essa garantia.

## Alta demanda e disponibilidade

O SQLite é simples para demonstração, mas possui um escritor por vez e não oferece alta disponibilidade entre servidores. Para produção: migrar para PostgreSQL com transações, bloqueio de linha SELECT FOR UPDATE por conta, restrição única de idempotência e pool de conexões limitado. A migração exige adaptar SQL e retestar concorrência. API sem estado de sessão pode ter réplicas atrás de balanceador. Limitar requisições, configurar timeouts e monitorar latência, erros, contenção e saturação. Consultas financeiras críticas devem usar o primário para evitar atraso de réplica; réplicas podem atender relatórios não críticos. Se o banco primário não estiver disponível, rejeitar escritas com 503 em vez de confirmar operações sem persistência. Failover com fencing evita dois primários. Replicação síncrona reduz risco de perda, mas aumenta latência e pode reduzir disponibilidade. Backups criptografados, recuperação point-in-time e exercícios de restauração são necessários. Metas propostas: RPO próximo de zero para transações confirmadas e RTO de até 15 minutos, sujeitos à validação de infraestrutura.

Histórico cresce linearmente; a implementação soma lançamentos e usa memória constante, mas pode ficar lenta. Em produção, avaliar snapshots periódicos reconciliados e paginação por cursor. Cache não deve ser fonte de verdade para saldo. Mensageria e transactional outbox podem ser usados para notificações após commit, sem depender delas para efetivar o lançamento.

## Segurança

A API exige chave de serviço em variável de ambiente e compara em tempo constante. SQL parametrizado evita injeção. Validação rejeita valores inválidos. Não coleta CPF ou dados de cartão. A chave local permite acesso a todos os clientes: não é autorização por titular. Em produção usar identidade individual, OAuth2/OIDC, RBAC e autorização por conta, TLS, criptografia em repouso, gestão e rotação de segredos, trilhas de auditoria protegidas, monitoramento e minimização/retenção de dados conforme LGPD. Não registrar chaves ou dados sensíveis em logs. Restringir acesso ao banco e à documentação interativa. Usar somente dados fictícios no GitHub.

## Testes e operação

Testes automatizados verificam saldo atual/histórico, idempotência, concorrência de saques, autenticação, validação e múltiplas contas. Ainda faltam testes de carga, recuperação após queda, failover e segurança independente. Antes de produção, definir SLOs, medir carga real e reconciliar periodicamente saldo materializado com soma do histórico. Criar alertas e procedimentos de incidentes, migrações versionadas e CI. O protótipo não garante disponibilidade durante falha total do banco.

## Referências técnicas

- Python sqlite3: https://docs.python.org/3/library/sqlite3.html
- SQLite WAL: https://sqlite.org/wal.html
- FastAPI: https://fastapi.tiangolo.com/
- PostgreSQL locking: https://www.postgresql.org/docs/current/explicit-locking.html
- LGPD: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
