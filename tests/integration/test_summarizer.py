import httpx
import pytest

from app.bootstrap.steps.summary_model import ensure_summary_model
from app.config import Settings
from app.services.errors import DependencyFailed
from app.summarizer.ollama import OllamaSummarizer
from tests.fakes import ContextFactory

TITLE = "Electricity bill, March 2026"
BILL = (
    "Northgrid Energy\n\nAccount holder: Ms Anika Patel\nAccount number: 4417 2290 18\n"
    "Supply address: 14 Elm Street, Leeds LS6 2QT\nBill date: 2 April 2026\n"
    "Billing period: 1 March 2026 to 31 March 2026\n\n"
    "Meter readings\nMeter serial: NG-88231407\n"
    "Previous reading (28 February 2026, actual): 40,118 kWh\n"
    "Current reading (31 March 2026, actual): 40,430 kWh\nElectricity used: 312 kWh\n\n"
    "Charges\nEnergy: 312 kWh at 28.60p per kWh: £89.23\n"
    "Standing charge: 31 days at 45.81p per day: £14.20\nTotal charges this period: £103.43\n\n"
    "Account summary\nBalance brought forward: £0.00\nPayments received: £0.00\n"
    "Amount due: £103.43\n\n"
    "Payment\nThe amount due will be collected by direct debit from the account ending 6819 on "
    "15 April 2026. If you change your bank details, tell us at least ten working days before "
    "the collection date.\n\n"
    "Your tariff\nNorthgrid Fixed Saver, March 2025 to March 2027. Unit rate 28.60p per kWh, "
    "standing charge 45.81p per day. Your usage over the last twelve months was 3,940 kWh, and "
    "the estimated annual cost on this tariff is £1,295. Compared with March 2025, you used 6% "
    "less electricity.\n\n"
    "Contact\nCall 0113 496 0192, Monday to Friday 8am to 6pm, or write to Northgrid Energy, "
    "PO Box 7710, Leeds LS1 4AP. If you are worried about paying, contact us as soon as possible. "
    "For a power cut, call 105."
)
DENSE = ("0123456789 " * 2000)[:20000]
CONTEXT_REFUSALS = ("exceeds the available context size", "longer than the context length")


@pytest.fixture
async def summarizer(
    startup_context: ContextFactory, ollama: httpx.AsyncClient
) -> OllamaSummarizer:
    await ensure_summary_model(startup_context())
    return OllamaSummarizer(ollama, Settings())


async def test_a_bill_gets_a_summary_within_the_timeout(summarizer: OllamaSummarizer) -> None:
    summary = await summarizer.summarise(TITLE, BILL)

    assert isinstance(summary, str)
    assert summary.strip()


async def test_a_bill_gets_a_uses_line_within_the_timeout(summarizer: OllamaSummarizer) -> None:
    uses = await summarizer.describe_uses(TITLE, BILL)

    assert uses.strip() == uses
    assert uses
    assert "\n" not in uses


async def test_content_too_long_for_the_context_is_refused(summarizer: OllamaSummarizer) -> None:
    with pytest.raises(DependencyFailed) as raised:
        await summarizer.summarise("Numbers", DENSE)

    error = raised.value.fields["ollama_error"]
    assert raised.value.fields["status_code"] == 400
    assert any(message in error for message in CONTEXT_REFUSALS)
