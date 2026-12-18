# Controle de créditos de agentes

Aplicação Streamlit para o time interno gerenciar os contratos de créditos de cada cliente e dividir
esses créditos entre os usuários do cliente. Ela só grava na tabela de contratos (`credit_contracts`).
Os créditos gastos são apenas consultados. Quem bloqueia os agentes é o serviço de agentes, que lê o
mesmo banco.

Este projeto é um spike para aprender desenvolvimento guiado por especificação (Spec Kit). Ele não
está pronto para produção.

## Requisitos

- Python 3.13 ou mais recente
- [uv](https://docs.astral.sh/uv/)

## Como rodar

Na raiz do repositório:

```bash
uv sync                                # instala as dependências
uv run python -m scripts.init_db       # cria data/credits.db com dados de teste
uv run streamlit run app.py            # abre a aplicação
```

O `init_db` mostra o login (`admin`) e uma senha gerada na hora. **A senha aparece só dessa vez**,
então guarde-a.

A aplicação abre em http://localhost:8501 e aceita conexões apenas desta máquina (veja
`.streamlit/config.toml`).

### Recriar o banco

Se o banco já existir, o `init_db` não roda. Para apagar o banco e voltar aos dados de teste:

```bash
uv run python -m scripts.init_db --reset
```

Isso apaga todos os contratos cadastrados e gera uma nova senha.

## Testes

```bash
uv run python -m unittest discover tests
```

Para conferir as telas manualmente, os dados de teste e os cenários estão em
[quickstart.md](specs/001-agent-credit-control/quickstart.md).

## Estrutura

| Caminho | Conteúdo |
|---------|----------|
| `app.py` | Entrada da aplicação: login e navegação entre telas |
| `views/` | Telas: login, início, cliente, contratos do cliente, contratos do usuário |
| `credit_control/` | Acesso ao banco, autenticação, regras de cota e de contratos |
| `scripts/` | Esquema do banco (`schema.sql`) e criação com dados de teste (`init_db.py`) |
| `tests/` | Testes automatizados (`unittest`) |
| `specs/001-agent-credit-control/` | Especificação, plano, modelo de dados, contratos e tarefas |
| `.specify/` | Configuração do Spec Kit e constituição do projeto |

O banco fica em `data/credits.db` e não vai para o git.

## Documentação

- [Especificação](specs/001-agent-credit-control/spec.md): o que a aplicação faz e por quê
- [Plano](specs/001-agent-credit-control/plan.md): decisões técnicas
- [Modelo de dados](specs/001-agent-credit-control/data-model.md): tabelas e regras de cálculo
- [Dados usados pelo serviço de agentes](specs/001-agent-credit-control/contracts/agent-service-data.md)
- [Constituição](.specify/memory/constitution.md): regras do projeto

Os documentos do Spec Kit estão em inglês. A interface da aplicação está em português.
