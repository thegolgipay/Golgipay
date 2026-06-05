import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.credit_score import CreditScoreService, _profiles, START_SCORE, MIN_SCORE, MAX_SCORE


def setup_function():
    _profiles.clear()


def test_new_wallet_starts_at_start_score():
    c = CreditScoreService()
    assert c.get("walletA").score() == START_SCORE
    assert c.get("walletA").band() == "fair"


def test_repay_increases_score():
    c = CreditScoreService()
    w = "walletB"
    c.on_loan_opened(w)
    before = c.get(w).score()
    c.on_repaid(w, 5.0)
    assert c.get(w).score() > before


def test_liquidation_decreases_score():
    c = CreditScoreService()
    w = "walletC"
    # build some history first
    for _ in range(3):
        c.on_loan_opened(w); c.on_repaid(w, 5.0)
    high = c.get(w).score()
    c.on_loan_opened(w); c.on_liquidated(w)
    assert c.get(w).score() < high


def test_streak_resets_on_liquidation():
    c = CreditScoreService()
    w = "walletD"
    c.on_loan_opened(w); c.on_repaid(w, 5.0)
    c.on_loan_opened(w); c.on_repaid(w, 5.0)
    assert c.get(w).streak == 2
    c.on_loan_opened(w); c.on_liquidated(w)
    assert c.get(w).streak == 0


def test_clean_history_reaches_strong_or_prime():
    c = CreditScoreService()
    w = "walletE"
    for _ in range(8):
        c.on_loan_opened(w); c.on_repaid(w, 10.0)
    assert c.get(w).score() >= 700
    assert c.get(w).band() in ("strong", "prime")


def test_score_bounds():
    c = CreditScoreService()
    w = "walletF"
    for _ in range(50):
        c.on_loan_opened(w); c.on_repaid(w, 100.0)
    assert c.get(w).score() <= MAX_SCORE
    w2 = "walletG"
    for _ in range(20):
        c.on_loan_opened(w2); c.on_liquidated(w2)
    assert c.get(w2).score() >= MIN_SCORE


def test_terms_improve_with_band():
    c = CreditScoreService()
    w = "walletH"
    for _ in range(8):
        c.on_loan_opened(w); c.on_repaid(w, 10.0)
    terms = c.get(w).terms()
    assert terms["ltv_bonus"] > 0
    assert terms["rate_adjustment"] < 0
