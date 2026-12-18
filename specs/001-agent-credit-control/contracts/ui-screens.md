# Contract: Screens and Navigation

```text
Sign-in → Home → Client → Client contracts
                        → User contracts
```

Every screen after sign-in has a sign-out action. Every screen after Home has a back action to the
previous level (FR-007). Messages for rejected changes state the limit that was violated.

## Displayed text (FR-032)

This document uses English names. The interface shows them in Brazilian Portuguese:

| Here | On screen |
|------|-----------|
| Clients (Home) | Clientes |
| Total credits / Unallocated credits | Créditos totais / Créditos não alocados |
| View contracts | Ver contratos |
| Give first contract | Dar o primeiro contrato |
| Quota / Spent / Available | Cota / Gasto / Disponível |
| Add contract / Edit / Save / Cancel | Adicionar contrato / Editar / Salvar / Cancelar |
| End quota | Encerrar cota |
| Over-allocated by N | N acima do teto |
| Contract about to end | Contrato perto de vencer |
| Upcoming / In force / Ended | Futuro / Vigente / Encerrado |
| BASE_QUOTA / ADDON_CREDIT | Cota base / Crédito adicional |
| Back / Sign in / Sign out | Voltar / Entrar / Sair |

Stored values, such as `BASE_QUOTA`, do not change.

## Sign-in

- Fields: login and password.
- Wrong login, wrong password, and non-admin users all get the same message.

## Home

- One row per client: name, total credits today, and alerts.
- Alerts: "over-allocated by N" and "contract about to end" (client contracts only).
- Spending whose `company_id` matches no client is listed below, when there is any.
- **Select a client** → Client.

## Client

- Card **Total credits**: cap today. **Click** → Client contracts.
- Card **Unallocated credits**: unallocated today. When over-allocated, 0 and the excess, with guidance
  on how to resolve it.
- User list: users with at least one contract, with quota, spent, available, and alerts. Users who
  have spent their whole quota are highlighted, except those with a quota of 0 and no spending.
- **Select a user** → User contracts.
- **Give first contract**: choose one of the client's users without contracts → User contracts.
- Spending outside the list: users of the client with no contract, and people who are not its users.
- Time of the last reading and a refresh action.
- If spending cannot be read: a warning, and "unavailable" in place of spent and available.

## Client contracts

- List of the client's own contracts: type, credits, start, end, status, created by/at, and last
  changed by/at. Contracts about to end are highlighted.
- **Add**: type, credits, start month, end month. **Edit**: credits, start month, end month.
- The form shows the minimum total the client must keep.

## User contracts

- The user's quota, spent, and available, then the same contract list for that user.
- **Add** and **Edit**: same fields as above. The form shows the allowed minimum and maximum quota.
- **End quota**: shows credits returned now and from next month, and asks for confirmation. When the
  client is over-allocated, it separates what reduces the excess from what becomes unallocated.
  Unavailable while spending cannot be read, or when there is nothing to end: no contract grants credits
  after this month and the quota is already down to what was spent.
