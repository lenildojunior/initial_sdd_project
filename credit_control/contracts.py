"""Contract queries and changes. Changes are checked and saved in one transaction."""

from datetime import date

from credit_control import db, rules, usage

TYPES = ("BASE_QUOTA", "ADDON_CREDIT")
SPENDING_UNAVAILABLE = (
    "O consumo não pôde ser lido agora, então não é possível reduzir nem encerrar cotas."
)


class Rejected(Exception):
    """A change that breaks a rule. The message is meant for the admin."""


def list_clients(today=None):
    today = today or db.today()
    with db.read() as connection:
        clients = connection.execute(
            "SELECT id, nome_cliente AS name FROM clientes ORDER BY nome_cliente"
        ).fetchall()
        contracts = connection.execute("SELECT * FROM credit_contracts").fetchall()
    by_client = {}
    for contract in contracts:
        by_client.setdefault(contract["company_id"], []).append(contract)
    result = []
    for client in clients:
        own = by_client.get(client["id"], [])
        result.append(
            {
                **dict(client),
                "cap": rules.cap(own, today),
                "excess": rules.excess(own, today),
                "about_to_end": any(
                    contract["user_id"] is None and rules.about_to_end(contract, today)
                    for contract in own
                ),
            }
        )
    return result


def get_client(company_id, today=None):
    today = today or db.today()
    with db.read() as connection:
        client = connection.execute(
            "SELECT id, nome_cliente AS name FROM clientes WHERE id = ?", (company_id,)
        ).fetchone()
        contracts = _client_contracts(connection, company_id)
    return {
        **dict(client),
        "cap": rules.cap(contracts, today),
        "allocated": rules.allocated(contracts, today),
        "unallocated": rules.unallocated(contracts, today),
        "excess": rules.excess(contracts, today),
    }


def list_users(company_id, today=None):
    """Return the client's users with contracts, including their quota, and those without."""
    today = today or db.today()
    with db.read() as connection:
        users = connection.execute(
            "SELECT id, name FROM usuarios WHERE company_id = ? ORDER BY name", (company_id,)
        ).fetchall()
        contracts = _client_contracts(connection, company_id)
    holders = {contract["user_id"] for contract in contracts}
    with_contracts = [
        {**dict(user), "quota": rules.quota(contracts, user["id"], today)}
        for user in users
        if user["id"] in holders
    ]
    return with_contracts, [dict(user) for user in users if user["id"] not in holders]


def get_user(user_id, today=None):
    """Return a user with their quota, spending, and the range the quota can take.

    Spending and the minimum are None when spending cannot be read.
    """
    today = today or db.today()
    with db.read() as connection:
        user = connection.execute(
            "SELECT id, company_id, name FROM usuarios WHERE id = ?", (user_id,)
        ).fetchone()
        contracts = _client_contracts(connection, user["company_id"])
        spent = _spending_or_none(connection, user["company_id"], user_id, today)
    quota = rules.quota(contracts, user_id, today)
    minimum, maximum = rules.quota_range(quota, rules.unallocated(contracts, today), spent)
    return {**dict(user), "quota": quota, "spent": spent, "minimum": minimum, "maximum": maximum}


def list_contracts(company_id, user_id=None):
    """Return the contracts of a user or, without one, of the client itself."""
    with db.read() as connection:
        contracts = _client_contracts(connection, company_id)
        names = dict(connection.execute("SELECT id, name FROM usuarios").fetchall())
    return [
        {
            **dict(contract),
            "created_by_name": names.get(contract["created_by"]),
            "updated_by_name": names.get(contract["updated_by"]),
        }
        for contract in contracts
        if contract["user_id"] == user_id
    ]


def add_contract(admin_id, company_id, user_id, type_, credits, start, end, today=None):
    if type_ not in TYPES:
        raise Rejected("Escolha um tipo de contrato válido.")
    _check_values(user_id, credits, start, end)
    new = {
        "company_id": company_id,
        "user_id": user_id,
        "type": type_,
        "credits": credits,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "created_at": db.utc_now(),
        "created_by": admin_id,
    }
    with db.write() as connection:
        _check_holder(connection, company_id, user_id)
        before = _client_contracts(connection, company_id)
        _check_limits(
            connection, company_id, user_id, before, [*before, new], today or db.today()
        )
        return connection.execute(
            "INSERT INTO credit_contracts (company_id, user_id, type, credits, start_date,"
            " end_date, created_at, created_by) VALUES (:company_id, :user_id, :type, :credits,"
            " :start_date, :end_date, :created_at, :created_by)",
            new,
        ).lastrowid


def edit_contract(admin_id, contract_id, credits, start, end, today=None):
    with db.write() as connection:
        current = connection.execute(
            "SELECT * FROM credit_contracts WHERE id = ?", (contract_id,)
        ).fetchone()
        if current is None:
            raise Rejected("Este contrato não existe mais.")
        _check_values(current["user_id"], credits, start, end)
        changed = {
            **dict(current),
            "credits": credits,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "updated_at": db.utc_now(),
            "updated_by": admin_id,
        }
        before = _client_contracts(connection, current["company_id"])
        after = [changed if c["id"] == contract_id else c for c in before]
        _check_limits(
            connection,
            current["company_id"],
            current["user_id"],
            before,
            after,
            today or db.today(),
        )
        connection.execute(
            "UPDATE credit_contracts SET credits = :credits, start_date = :start_date,"
            " end_date = :end_date, updated_at = :updated_at, updated_by = :updated_by"
            " WHERE id = :id",
            changed,
        )


def preview_end_quota(user_id, today=None):
    """Return the credits that ending a quota gives back, or None if there is nothing to end."""
    with db.read() as connection:
        plan = _plan_end_quota(connection, user_id, today or db.today())
    return plan["preview"] if plan["changes"] else None


def end_quota(admin_id, user_id, today=None):
    """Keep only what was spent until the end of the month, and nothing afterwards."""
    with db.write() as connection:
        plan = _plan_end_quota(connection, user_id, today or db.today())
        connection.executemany(
            "UPDATE credit_contracts SET credits = ?, end_date = ?, updated_at = ?,"
            " updated_by = ? WHERE id = ?",
            [
                (credits, end_date, db.utc_now(), admin_id, contract_id)
                for contract_id, credits, end_date in plan["changes"]
            ],
        )


def _plan_end_quota(connection, user_id, today):
    company_id = connection.execute(
        "SELECT company_id FROM usuarios WHERE id = ?", (user_id,)
    ).fetchone()["company_id"]
    contracts = _client_contracts(connection, company_id)
    spent = _spending_or_none(connection, company_id, user_id, today)
    if spent is None:
        raise Rejected(SPENDING_UNAVAILABLE)

    quota = rules.quota(contracts, user_id, today)
    held = rules.quota_after_ending(quota, spent)
    month_end = db.last_day(today).isoformat()
    changes, remaining = [], held
    for contract in sorted(contracts, key=lambda contract: contract["id"]):
        status = rules.status(contract, today)
        if contract["user_id"] != user_id or status == "ended" or contract["credits"] == 0:
            continue
        if status == "upcoming":
            new = (0, contract["end_date"])
        else:
            kept = min(contract["credits"], remaining)
            remaining -= kept
            new = (kept, month_end)
        if new != (contract["credits"], contract["end_date"]):
            changes.append((contract["id"], *new))

    returned = quota - held
    reduces_excess = min(returned, rules.excess(contracts, today))
    return {
        "changes": changes,
        "preview": {
            "now": returned,
            "reduces_excess": reduces_excess,
            "unallocated": returned - reduces_excess,
            "next_month": quota,
        },
    }


def _spending_or_none(connection, company_id, user_id, today):
    try:
        return usage.user_spending(connection, company_id, user_id, today)
    except usage.Unavailable:
        return None


def _client_contracts(connection, company_id):
    """Return all contracts of a client, both its own and those of its users."""
    return connection.execute(
        "SELECT * FROM credit_contracts WHERE company_id = ? ORDER BY start_date, id",
        (company_id,),
    ).fetchall()


def _check_values(user_id, credits, start, end):
    minimum = 1 if user_id is None else 0
    if type(credits) is not int or credits < minimum:
        raise Rejected(f"Os créditos devem ser um número inteiro de no mínimo {minimum}.")
    if start != db.first_day(start) or end != db.last_day(end):
        raise Rejected("Os contratos devem cobrir meses inteiros.")
    if end < start:
        raise Rejected("O mês final não pode ser anterior ao mês inicial.")


def _check_holder(connection, company_id, user_id):
    if user_id is None:
        query, values = "SELECT 1 FROM clientes WHERE id = ?", (company_id,)
    else:
        query = "SELECT 1 FROM usuarios WHERE id = ? AND company_id = ?"
        values = (user_id, company_id)
    if connection.execute(query, values).fetchone() is None:
        raise Rejected("O cliente ou usuário não foi encontrado.")


def _check_limits(connection, company_id, user_id, before, after, today):
    later_months = sorted(
        {
            date.fromisoformat(contract["start_date"])
            for contract in [*before, *after]
            if contract["user_id"] is not None and contract["start_date"] > today.isoformat()
        }
    )
    if user_id is None:
        for day in [today, *later_months]:
            _check_cap(before, after, day, today)
        return
    old, new = rules.quota(before, user_id, today), rules.quota(after, user_id, today)
    if new != old:
        spent = _spending_or_none(connection, company_id, user_id, today)
        _check_quota_now(old, new, rules.unallocated(before, today), spent)
    for day in later_months:
        _check_quota_later(before, after, user_id, day)


def _check_cap(before, after, day, today):
    excess = rules.excess(after, day)
    if excess > 0 and excess > rules.excess(before, day):
        month = "" if day == today else f"Em {day:%m/%Y}: "
        raise Rejected(
            f"{month}O total de créditos do cliente ficaria em"
            f" {format_number(rules.cap(after, day))}. O mínimo é"
            f" {format_number(rules.allocated(after, day))}, já alocados para usuários."
        )


def _check_quota_now(old, new, unallocated, spent):
    minimum, maximum = rules.quota_range(old, unallocated, spent)
    if minimum is None and new < old:
        raise Rejected(SPENDING_UNAVAILABLE)
    if minimum is not None and minimum > maximum:
        raise Rejected(no_valid_quota(minimum, maximum))
    result = f"A cota do usuário ficaria em {format_number(new)}."
    if new > maximum:
        raise Rejected(f"{result} O máximo é {format_number(maximum)}.")
    if minimum is not None and new < minimum:
        raise Rejected(f"{result} O mínimo é {format_number(minimum)}, já gastos neste mês.")


def _check_quota_later(before, after, user_id, day):
    excess = rules.excess(after, day)
    if excess > 0 and rules.allocated(after, day) > rules.allocated(before, day):
        quota = rules.quota(after, user_id, day)
        maximum = max(rules.quota(before, user_id, day), quota - excess)
        raise Rejected(
            f"Em {day:%m/%Y}: A cota do usuário ficaria em {format_number(quota)}."
            f" O máximo é {format_number(maximum)}."
        )


def no_valid_quota(minimum, maximum):
    return (
        f"Nenhum valor de cota é válido agora: o usuário já gastou {format_number(minimum)} e o"
        f" máximo é {format_number(maximum)}. Adicione créditos ao cliente ou reduza a cota de"
        " outro usuário."
    )


def format_number(value):
    """Format a number the Brazilian way, with at most two decimal places."""
    text = f"{round(value, 2):,}".removesuffix(".0")
    return text.translate(str.maketrans(",.", ".,"))
