"""Shared singletons so all blueprints + the bot operate on one protocol state."""
from app.services.solana_client import SolanaClient
from app.services.valuation import ValuationService
from app.services.credit_score import CreditScoreService
from app.services.loan_engine import LoanEngine
from app.services.risk_agent import RiskAgent

solana = SolanaClient()
valuation = ValuationService(solana)
credit = CreditScoreService()
loans = LoanEngine(solana=solana, valuation=valuation, credit=credit)
risk_agent = RiskAgent(valuation=valuation)
