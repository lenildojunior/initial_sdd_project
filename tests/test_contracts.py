import sqlite3
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path

from credit_control import contracts, db, usage

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 3, 15)
ADMIN = 1
ALFA, BETA = 1, 2
ANA, BRUNO, DAVI = 2, 3, 4
MARCH = (date(2026, 3, 1), date(2026, 3, 31))
YEAR = (date(2026, 1, 1), date(2026, 12, 31))
FROM_JUNE = (date(2026, 6, 1), date(2026, 12, 31))
UNTIL_FEBRUARY = (date(2026, 1, 1), date(2026, 2, 28))

# The queries in contracts/agent-service-data.md
AGENT_QUOTA = """
    SELECT COALESCE(SUM(credits), 0) FROM credit_contracts
    WHERE company_id = :company_id AND user_id = :user_id
      AND :today BETWEEN start_date AND end_date
"""
AGENT_CAP = AGENT_QUOTA.replace("user_id = :user_id", "user_id IS NULL")


class ContractsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        original = db.DB_PATH
        self.addCleanup(setattr, db, "DB_PATH", original)
        db.DB_PATH = Path(folder.name) / "test.db"
        connection = sqlite3.connect(db.DB_PATH)
        connection.executescript((ROOT / "scripts" / "schema.sql").read_text())
        connection.executescript("""
            INSERT INTO clientes VALUES (1, 'Alfa'), (2, 'Beta');
            INSERT INTO usuarios (id, company_id, login, name, password, is_admin) VALUES
                (1, NULL, 'admin', 'Admin', 'x', 1),
                (2, 1, 'ana', 'Ana', 'x', 0),
                (3, 1, 'bruno', 'Bruno', 'x', 0),
                (4, 2, 'davi', 'Davi', 'x', 0);
        """)
        connection.close()

    def add(self, credits, user_id=None, company_id=ALFA, type_="BASE_QUOTA", period=YEAR):
        return contracts.add_contract(
            ADMIN, company_id, user_id, type_, credits, *period, today=TODAY
        )

    def edit(self, contract_id, credits, period=YEAR):
        contracts.edit_contract(ADMIN, contract_id, credits, *period, today=TODAY)

    def execute(self, query, values=()):
        connection = sqlite3.connect(db.DB_PATH)
        with connection:
            connection.execute(query, values)
        connection.close()

    def spend(self, credits, user_id=ANA, company_id=ALFA, at="2026-03-10 12:00:00"):
        self.execute(
            "INSERT INTO credits_usage (company_id, user_id, spent_credit, created_at)"
            " VALUES (?, ?, ?, ?)",
            (company_id, user_id, credits, at),
        )

    def over_allocate(self):
        """Cap 100, Ana 70 and Bruno 60, as if an additional contract of 30 had ended."""
        self.add(100)
        extra = self.add(30, type_="ADDON_CREDIT")
        contract_ids = self.add(70, ANA), self.add(60, BRUNO)
        self.execute("UPDATE credit_contracts SET end_date = '2026-02-28' WHERE id = ?", (extra,))
        return contract_ids

    def agent_reads(self, user_id=None, company_id=ALFA):
        connection = sqlite3.connect(db.DB_PATH)
        try:
            query = AGENT_CAP if user_id is None else AGENT_QUOTA
            values = {"company_id": company_id, "today": TODAY.isoformat()}
            if user_id is not None:
                values["user_id"] = user_id
            return connection.execute(query, values).fetchone()[0]
        finally:
            connection.close()

    def test_agent_service_sees_each_saved_change(self):
        client_contract = self.add(100)
        self.assertEqual(self.agent_reads(), 100)
        user_contract = self.add(60, ANA)
        self.assertEqual(self.agent_reads(ANA), 60)
        self.edit(client_contract, 120)
        self.assertEqual(self.agent_reads(), 120)
        self.edit(user_contract, 70)
        self.assertEqual(self.agent_reads(ANA), 70)

    def test_created_and_updated_fields(self):
        contract_id = self.add(100)
        row = contracts.list_contracts(ALFA)[0]
        self.assertEqual((row["created_by"], row["updated_by"]), (ADMIN, None))
        self.edit(contract_id, 110)
        row = contracts.list_contracts(ALFA)[0]
        self.assertEqual(row["updated_by"], ADMIN)
        self.assertIsNotNone(row["updated_at"])

    def test_quota_can_reach_but_not_exceed_the_maximum(self):
        self.add(100)
        self.add(60, ANA)
        with self.assertRaisesRegex(contracts.Rejected, "máximo.* 40"):
            self.add(41, BRUNO)
        self.assertEqual(self.agent_reads(BRUNO), 0)
        contract_id = self.add(40, BRUNO)
        with self.assertRaisesRegex(contracts.Rejected, "máximo.* 40"):
            self.edit(contract_id, 41)
        self.assertEqual(self.agent_reads(BRUNO), 40)

    def test_maximum_uses_the_users_total_quota(self):
        self.add(100)
        self.add(60, ANA)
        with self.assertRaisesRegex(contracts.Rejected, "máximo.* 100"):
            self.add(41, ANA, type_="ADDON_CREDIT")
        self.add(40, ANA, type_="ADDON_CREDIT")
        self.assertEqual(self.agent_reads(ANA), 100)

    def test_cap_cannot_go_below_the_allocated_total(self):
        contract_id = self.add(100)
        self.add(60, ANA)
        with self.assertRaisesRegex(contracts.Rejected, "mínimo.* 60"):
            self.edit(contract_id, 59)
        with self.assertRaisesRegex(contracts.Rejected, "mínimo.* 60"):
            self.edit(contract_id, 100, (date(2026, 4, 1), date(2026, 12, 31)))
        self.assertEqual(self.agent_reads(), 100)
        self.edit(contract_id, 60)
        self.assertEqual(self.agent_reads(), 60)

    def test_clients_are_isolated(self):
        self.add(100)
        self.add(50, company_id=BETA)
        self.add(50, DAVI, company_id=BETA)
        self.add(100, ANA)
        self.assertEqual(self.agent_reads(DAVI, BETA), 50)
        self.assertEqual(contracts.get_client(BETA, TODAY)["unallocated"], 0)
        with self.assertRaises(contracts.Rejected):
            self.add(0, DAVI, company_id=ALFA)

    def test_invalid_values(self):
        self.add(100)
        cases = [
            {"credits": 0},
            {"credits": -1, "user_id": ANA},
            {"credits": 1.5, "user_id": ANA},
            {"credits": True, "user_id": ANA},
            {"credits": 10, "type_": "OTHER"},
            {"credits": 10, "period": (date(2026, 3, 2), date(2026, 3, 31))},
            {"credits": 10, "period": (date(2026, 3, 1), date(2026, 3, 30))},
            {"credits": 10, "period": (date(2026, 4, 1), date(2026, 3, 31))},
            {"credits": 10, "company_id": 99},
        ]
        for case in cases:
            with self.subTest(case), self.assertRaises(contracts.Rejected):
                self.add(**case)
        self.assertEqual(len(contracts.list_contracts(ALFA)), 1)

    def test_zero_is_accepted_for_a_user_contract(self):
        self.add(100)
        contract_id = self.add(10, ANA)
        self.edit(contract_id, 0)
        self.assertEqual(self.agent_reads(ANA), 0)

    def test_one_month_contract(self):
        self.add(100, period=MARCH)
        self.assertEqual(contracts.get_client(ALFA, date(2026, 3, 31))["cap"], 100)
        self.assertEqual(contracts.get_client(ALFA, date(2026, 4, 1))["cap"], 0)

    def test_users_with_and_without_contracts(self):
        self.add(100)
        self.add(10, ANA)
        with_contracts, without = contracts.list_users(ALFA, TODAY)
        self.assertEqual([(u["name"], u["quota"]) for u in with_contracts], [("Ana", 10)])
        self.assertEqual([u["name"] for u in without], ["Bruno"])

    def test_simultaneous_changes_never_exceed_the_cap(self):
        self.add(100)
        start = threading.Barrier(2)
        results = []

        def give(user_id):
            start.wait()
            try:
                self.add(60, user_id)
                results.append("saved")
            except contracts.Rejected:
                results.append("rejected")

        threads = [threading.Thread(target=give, args=(u,)) for u in (ANA, BRUNO)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), ["rejected", "saved"])
        self.assertEqual(self.agent_reads(ANA) + self.agent_reads(BRUNO), 60)

    # Over-allocated clients

    def test_over_allocated_client(self):
        ana, bruno = self.over_allocate()
        self.assertEqual(contracts.get_client(ALFA, TODAY)["excess"], 30)
        with self.assertRaisesRegex(contracts.Rejected, "máximo.* 60"):
            self.edit(bruno, 61)
        self.edit(ana, 60)
        self.assertEqual(contracts.get_client(ALFA, TODAY)["excess"], 20)
        self.add(5)
        self.assertEqual(contracts.get_client(ALFA, TODAY)["excess"], 15)

    def test_client_alerts(self):
        self.over_allocate()
        self.add(10, company_id=BETA, period=MARCH)
        self.add(10, DAVI, company_id=BETA)
        alfa, beta = contracts.list_clients(TODAY)
        self.assertEqual((alfa["excess"], alfa["about_to_end"]), (30, False))
        self.assertEqual((beta["excess"], beta["about_to_end"]), (0, True))

    def test_user_contract_about_to_end_is_not_a_client_alert(self):
        self.add(100)
        self.add(10, ANA, period=MARCH)
        self.assertFalse(contracts.list_clients(TODAY)[0]["about_to_end"])

    # Later months

    def test_upcoming_user_contract_is_checked_in_its_first_month(self):
        self.add(100, period=MARCH)
        self.add(50, period=FROM_JUNE)
        with self.assertRaisesRegex(contracts.Rejected, "06/2026.*máximo.* 50"):
            self.add(51, ANA, period=FROM_JUNE)
        self.add(50, ANA, period=FROM_JUNE)

    def test_raising_a_quota_considers_contracts_that_start_later(self):
        self.add(100)
        ana = self.add(50, ANA)
        self.add(50, BRUNO, period=FROM_JUNE)
        with self.assertRaisesRegex(contracts.Rejected, "06/2026.*máximo.* 50"):
            self.edit(ana, 51)
        self.assertEqual(self.agent_reads(ANA), 50)

    def test_lowering_an_upcoming_client_contract(self):
        upcoming = self.add(100, period=FROM_JUNE)
        self.add(80, ANA, period=FROM_JUNE)
        with self.assertRaisesRegex(contracts.Rejected, "06/2026.*mínimo.* 80"):
            self.edit(upcoming, 79, FROM_JUNE)
        self.edit(upcoming, 80, FROM_JUNE)

    def test_user_contract_may_outlast_the_client_contract(self):
        self.add(100, period=MARCH)
        self.add(100, ANA)
        self.assertEqual(contracts.get_client(ALFA, date(2026, 4, 1))["excess"], 100)

    # Spending

    def test_quota_cannot_go_below_spending(self):
        self.add(60)
        ana = self.add(50, ANA)
        self.spend(19.5)
        with self.assertRaisesRegex(contracts.Rejected, "mínimo.* 20"):
            self.edit(ana, 19)
        with self.assertRaisesRegex(contracts.Rejected, "mínimo.* 20"):
            self.edit(ana, 50, FROM_JUNE)
        self.edit(ana, 20)
        self.edit(ana, 60)
        user = contracts.get_user(ANA, TODAY)
        self.assertEqual((user["spent"], user["minimum"], user["maximum"]), (19.5, 20, 60))

    def test_no_valid_quota(self):
        self.add(60)
        ana = self.add(50, ANA)
        self.spend(70)
        for credits in (40, 55):
            with self.assertRaisesRegex(contracts.Rejected, "Nenhum valor"):
                self.edit(ana, credits)
        self.edit(ana, 50, (date(2026, 1, 1), date(2027, 1, 31)))

    def test_month_limits_follow_the_business_time_zone(self):
        self.spend(1, at="2026-03-01 02:59:59")  # still February in São Paulo
        self.spend(2, at="2026-03-01 03:00:00")
        self.spend(4, at="2026-04-01 02:59:59")  # still March in São Paulo
        self.spend(8, at="2026-04-01 03:00:00")
        self.assertEqual(usage.read_client(ALFA, TODAY), {ANA: 6})

    def test_spending_is_separated_by_client(self):
        self.spend(5)
        self.spend(7, user_id=999)
        self.spend(3, company_id=BETA)
        self.spend(2, company_id=77)
        self.assertEqual(usage.read_client(ALFA, TODAY), {ANA: 5, 999: 7})
        self.assertEqual(usage.read_unknown_clients(TODAY), {77: 2})

    def test_unreadable_spending(self):
        self.add(100)
        ana = self.add(50, ANA)
        self.execute("DROP TABLE credits_usage")
        with self.assertRaises(usage.Unavailable):
            usage.read_client(ALFA, TODAY)
        with self.assertRaisesRegex(contracts.Rejected, "consumo"):
            self.edit(ana, 49)
        with self.assertRaisesRegex(contracts.Rejected, "máximo.* 100"):
            self.edit(ana, 101)
        self.edit(ana, 60)
        self.assertIsNone(contracts.get_user(ANA, TODAY)["spent"])
        with self.assertRaisesRegex(contracts.Rejected, "consumo"):
            contracts.end_quota(ADMIN, ANA, TODAY)

    # Ending a quota

    def end(self, user_id=ANA):
        preview = contracts.preview_end_quota(user_id, TODAY)
        contracts.end_quota(ADMIN, user_id, TODAY)
        return preview

    def test_end_quota(self):
        self.add(100)
        self.add(50, ANA)
        self.add(40, BRUNO)
        self.spend(20)
        self.assertEqual(
            self.end(), {"now": 30, "reduces_excess": 0, "unallocated": 30, "next_month": 50}
        )
        row = contracts.list_contracts(ALFA, ANA)[0]
        self.assertEqual((row["credits"], row["end_date"]), (20, "2026-03-31"))
        self.assertEqual(row["updated_by"], ADMIN)
        self.assertEqual(contracts.get_client(ALFA, TODAY)["unallocated"], 40)
        self.assertEqual(contracts.get_client(ALFA, date(2026, 4, 1))["unallocated"], 60)
        self.assertIsNone(contracts.preview_end_quota(ANA, TODAY))

    def test_end_quota_without_spending(self):
        self.add(100)
        self.add(50, ANA)
        self.assertEqual(self.end()["unallocated"], 50)
        self.assertEqual(self.agent_reads(ANA), 0)
        self.assertIsNone(contracts.preview_end_quota(ANA, TODAY))

    def test_end_quota_after_overspending(self):
        self.add(100)
        self.add(50, ANA)
        self.spend(60)
        self.assertEqual(self.end()["now"], 0)
        self.assertEqual(self.agent_reads(ANA), 50)
        self.assertEqual(contracts.get_client(ALFA, date(2026, 4, 1))["unallocated"], 100)

    def test_end_quota_with_several_contracts(self):
        self.add(200)
        self.add(30, ANA)
        self.add(40, ANA, type_="ADDON_CREDIT")
        self.add(10, ANA, type_="ADDON_CREDIT")
        self.add(25, ANA, period=FROM_JUNE)
        ended = self.add(15, ANA, period=UNTIL_FEBRUARY)
        self.spend(35.2)
        self.end()
        rows = {row["id"]: row for row in contracts.list_contracts(ALFA, ANA)}
        self.assertEqual(rows.pop(ended)["updated_by"], None)
        self.assertEqual([rows[i]["credits"] for i in sorted(rows)], [30, 6, 0, 0])
        self.assertEqual(contracts.get_user(ANA, TODAY)["quota"], 36)
        self.assertEqual(contracts.get_user(ANA, date(2026, 4, 1))["quota"], 0)
        self.assertEqual(contracts.get_user(ANA, date(2026, 6, 1))["quota"], 0)

    def test_end_quota_of_an_over_allocated_client(self):
        self.over_allocate()
        self.spend(10)
        preview = self.end()
        self.assertEqual(
            preview, {"now": 60, "reduces_excess": 30, "unallocated": 30, "next_month": 70}
        )
        client = contracts.get_client(ALFA, TODAY)
        self.assertEqual((client["excess"], client["unallocated"]), (0, 30))

    def test_only_contracts_are_written(self):
        self.add(100)
        ana = self.add(50, ANA)
        self.spend(20)

        def other_tables():
            connection = sqlite3.connect(db.DB_PATH)
            tables = ("clientes", "usuarios", "credits_usage")
            rows = [connection.execute(f"SELECT * FROM {t}").fetchall() for t in tables]
            connection.close()
            return rows

        before = other_tables()
        self.edit(ana, 60)
        self.end()
        self.assertEqual(other_tables(), before)


if __name__ == "__main__":
    unittest.main()
