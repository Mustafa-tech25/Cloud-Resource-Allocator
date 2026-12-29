import unittest
from copy import deepcopy
from mock_data import *
from billing import *
from os_engine import *
from os_extra import wallet_race
from lifecycle import settle_booking, advance_clock
from dispatcher import process_request, dispatch_all

def fresh():
    return deepcopy(COMPANIES), deepcopy(ALLOCATIONS), deepcopy(MAX_NEEDS), deepcopy(INITIAL_REQUESTS), []

class PaygTests(unittest.TestCase):
    def test_pricing(self):
        cs = {c["id"]: c for c in COMPANIES}
        self.assertEqual(hourly_rate(cs["P2"], "GPU Node (A100)"), 1875)
        self.assertEqual(hourly_rate(cs["P0"], "CPU Node (16-core)", urgent=True), 1250)
        self.assertEqual(hourly_rate(cs["P0"], "CPU Node (16-core)"), 1000)
        self.assertEqual([billable_hours(u, 8) for u in (0, 1, 3, 8, 9)], [0, 2, 4, 8, 8])
        for r in INITIAL_REQUESTS:   # seed data matches the rate card
            c = cs[r["process"]]
            self.assertEqual(r["estimated_cost"], hourly_rate(c, r["skill"]) * r["hours"])

    def test_every_plan_is_payg(self):
        self.assertTrue(all(c["plan"].startswith("PAYG") for c in COMPANIES))

    def test_autotopup_and_credit_limit(self):
        cs = {c["id"]: c for c in COMPANIES}
        self.assertEqual(topup_needed(cs["P1"], 12000), 10000)
        self.assertIsNone(topup_needed(cs["P1"], 50000))
        self.assertIsNone(topup_needed(cs["P0"], 60000))
        self.assertTrue(can_afford(cs["P3"], 20000)[0])
        self.assertFalse(can_afford(cs["P3"], 20001)[0])

    def test_dispatch_metering_and_refund(self):
        cs, a, mx, reqs, led = fresh()
        a, ok, _ = process_request(reqs[1], cs, a, mx, TOTAL_RESOURCES, led)     # P1 High-RAM Node (128 GB), safe
        self.assertTrue(ok)
        self.assertEqual((cs[1]["wallet"], cs[1]["escrow"]), (5600, 2400))
        advance_clock(reqs, cs, a, RESOURCES, led)                               # 2h used -> completes
        self.assertEqual(reqs[1]["status"], "Completed")
        self.assertEqual((cs[1]["wallet"], cs[1]["escrow"], cs[1]["spent"]), (5600, 0, 2400))
        self.assertEqual(a[1][2], 0)

    def test_early_finish_refunds_unused(self):
        cs, a, mx, reqs, led = fresh()
        a, ok, _ = process_request(reqs[0], cs, a, mx, TOTAL_RESOURCES, led)     # P0 CPU 4h = 4000
        self.assertTrue(ok)
        self.assertTrue(settle_booking(cs[0], reqs[0], a, RESOURCES, led, "complete", 2)[0])
        self.assertEqual((cs[0]["wallet"], cs[0]["spent"]), (50000 - 2000, 2000))

    def test_unsafe_request_blocked_then_requeued(self):
        cs, a, mx, reqs, led = fresh()
        a2, ok, msg = process_request(reqs[2], cs, a, mx, TOTAL_RESOURCES, led)  # UrbanCart GPU -> unsafe
        self.assertFalse(ok); self.assertTrue(reqs[2]["status"].startswith("Blocked"))
        self.assertEqual(cs[2]["wallet"], 30000)                                 # nothing was charged

    def test_postpaid_flow(self):
        cs, a, mx, reqs, led = fresh()
        a, ok, _ = process_request(reqs[3], cs, a, mx, TOTAL_RESOURCES, led)
        self.assertTrue(ok); self.assertEqual(cs[3]["postpaid_held"], 6000)
        settle_booking(cs[3], reqs[3], a, RESOURCES, led, "complete", 4)
        self.assertEqual((cs[3]["postpaid_held"], cs[3]["invoice_due"]), (0, 4000))
        ok, _ = pay_invoice(cs[3], led); self.assertTrue(ok); self.assertEqual(cs[3]["invoice_due"], 0)

    def test_cancel_running_bills_consumed_slices(self):
        cs, a, mx, reqs, led = fresh()
        a, _, _ = process_request(reqs[0], cs, a, mx, TOTAL_RESOURCES, led)
        advance_clock(reqs, cs, a, RESOURCES, led)                               # 2 of 4h consumed
        settle_booking(cs[0], reqs[0], a, RESOURCES, led, "cancel")
        self.assertEqual((reqs[0]["status"], cs[0]["spent"], cs[0]["wallet"]), ("Cancelled", 2000, 48000))

    def test_dispatch_all_keeps_state_safe(self):
        cs, a, mx, reqs, led = fresh()
        a, msgs = dispatch_all(reqs, "Priority + Aging", cs, a, mx, TOTAL_RESOURCES, led)
        self.assertEqual(len(msgs), 4)
        self.assertTrue(run_bankers_safety_check(TOTAL_RESOURCES, a, mx)["safe"])
        self.assertTrue(all(x >= 0 for x in calculate_available(TOTAL_RESOURCES, a)))

    def test_semaphore_and_trace(self):
        s = CountingSemaphore("x", 1)
        self.assertTrue(s.wait("A")); self.assertFalse(s.wait("B"))
        self.assertEqual(s.signal(), "B")
        res = run_bankers_safety_check(TOTAL_RESOURCES, ALLOCATIONS, MAX_NEEDS)
        self.assertEqual([t["Process"] for t in res["trace"]], ["P1", "P0", "P3", "P2"])

    def test_booking_cap(self):
        self.assertFalse(booking_validation(2, projects_today=3)[0])
        self.assertTrue(booking_validation(2, projects_today=2)[0])

    def test_wallet_race(self):
        bad, good = wallet_race(use_mutex=False), wallet_race(use_mutex=True)
        self.assertEqual((bad["services"], bad["collected"]), (2, 8000))
        self.assertEqual((good["services"], good["collected"]), (1, 8000))

if __name__ == "__main__":
    unittest.main()
