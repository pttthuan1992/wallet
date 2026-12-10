import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from errors.exceptions import AppException, WalletNotFound
from models.assistant_models import (
    AssistantAnswer, AssistantArguments, CategoryAnswer, CategoryArguments, DraftAnswer, DraftArguments,
    FraudAnswer, FraudArguments, HelpAnswer, HelpArguments, HelpSource, MonthlyAnswer,
    MonthlyArguments, MonthlyTotals, Recipient, SearchAnswer, SearchArguments,
)
from models.user_models import User
from models.wallet_models import Transfer, TransferInfo, Wallet
from services.transfer_service import get_transfer_summary_service


HELP_DOCUMENTS = [
    HelpSource(
        id="transfer-review", title="Fraud detection and transfer review", path="/management",
        excerpt="A transfer of at least 1,000,000,000 VND, or the fifth attributable outgoing attempt in 60 seconds, is held for review. Failed validation and retries count when a source wallet can be identified. Pending transfers do not move or reserve funds. A reviewer can approve or reject them; approval rechecks the wallets and available balance.",
    ),
    HelpSource(
        id="transfer-drafts", title="Preparing and sending a transfer", path="/transfer",
        excerpt="The assistant can prepare a draft using an exact recipient name or user ID and an amount of at least 1,000 VND. If names are ambiguous, choose the correct recipient. Check the recipient, amount and note in Money Transfer before explicitly submitting. The assistant never submits a transfer.",
    ),
    HelpSource(
        id="idempotency", title="Repeated requests and transfer IDs", path="/technologies",
        excerpt="Retry the same transfer with the same transfer ID to avoid a second transfer record or debit. Do not reuse the ID for different details: the current implementation returns the existing transfer rather than rejecting mismatched details. A network timeout does not prove that the transfer failed; inspect history.",
    ),
    HelpSource(
        id="traffic", title="Load testing and backpressure", path="/technologies",
        excerpt="The load test sends real transfers with a client-side concurrency limit. Server-side backpressure and a requests-per-minute rejection limit are not implemented. Browser connection limits and database contention affect throughput. High traffic may create pending reviews or failed requests.",
    ),
    HelpSource(
        id="privacy", title="Assistant privacy and access", path="/technologies",
        excerpt="Typed chat messages go to external AI. Wallet results, monthly reports, transfer search results and fraud summaries stay local and are replaced with neutral placeholders in follow-up history. Never type secrets. Demo selection tokens are not authentication; this application must not be exposed publicly.",
    ),
    HelpSource(
        id="categories", title="Transfer notes and categories", path="/transfer",
        excerpt="Notes and categories describe transfer purpose, not verified spending or income. Categorization sends only the description you explicitly approve to external AI. Suggestions and confidence are unverified model output. You can apply, correct or ignore a suggestion and edit the stored category later.",
    ),
    HelpSource(
        id="reports", title="Transaction search and monthly activity", path="/transfer",
        excerpt="Search supports inclusive UTC dates, amount bounds, exact counterparty names or user IDs, direction and status. Results are limited to the selected wallet. Monthly activity compares completed transfers with the previous calendar month in UTC. Incoming transfers are not necessarily income and outgoing transfers are not necessarily expenses.",
    ),
]


def involves_wallet(wallet_id: int):
    return or_(Transfer.from_wallet_id == wallet_id, Transfer.to_wallet_id == wallet_id)


async def require_selected_wallet(session: AsyncSession, wallet_id: int, user_id: str) -> Wallet:
    wallet = await session.get(Wallet, wallet_id)
    if wallet is None or wallet.user_id != user_id:
        raise WalletNotFound(wallet_id)
    return wallet


async def search_transfers(session: AsyncSession, wallet_id: int, args: SearchArguments) -> SearchAnswer:
    query = select(Transfer).where(involves_wallet(wallet_id))
    if args.direction == "outgoing":
        query = query.where(Transfer.from_wallet_id == wallet_id)
    elif args.direction == "incoming":
        query = query.where(Transfer.to_wallet_id == wallet_id)
    if args.status != "all":
        query = query.where(Transfer.status == args.status)
    if args.start_date:
        query = query.where(Transfer.created_at >= datetime.combine(args.start_date, time.min))
    if args.end_date:
        query = query.where(Transfer.created_at < datetime.combine(args.end_date + timedelta(days=1), time.min))
    if args.min_amount is not None:
        query = query.where(Transfer.amount >= args.min_amount)
    if args.max_amount is not None:
        query = query.where(Transfer.amount <= args.max_amount)
    if args.recipient:
        counterparty = case(
            (Transfer.from_wallet_id == wallet_id, Transfer.to_wallet_id),
            else_=Transfer.from_wallet_id,
        )
        query = query.join(Wallet, Wallet.id == counterparty).join(User, User.id == Wallet.user_id)
        query = query.where(or_(User.id == args.recipient, func.lower(User.name) == args.recipient.lower()))
    records = (await session.execute(
        query.order_by(Transfer.created_at.desc(), Transfer.id.desc()).limit(args.limit + 1)
    )).scalars().all()
    text = (
        f"Found {min(len(records), args.limit)} matching transfer(s) in your selected wallet. "
        f"Dates: {args.start_date or 'any'} through {args.end_date or 'any'} (inclusive UTC); "
        f"amount: {args.min_amount if args.min_amount is not None else 'any'} through "
        f"{args.max_amount if args.max_amount is not None else 'any'} VND; "
        f"direction: {args.direction}; status: {args.status}."
    )
    if args.recipient:
        text += f" Exact counterparty: {args.recipient}."
    if len(records) > args.limit:
        text += " More matches exist; narrow your filters to see them."
    return SearchAnswer(
        wallet_id=wallet_id, text=text,
        transfers=[TransferInfo.model_validate(row) for row in records[:args.limit]],
    )


async def monthly_activity(session: AsyncSession, wallet_id: int, args: MonthlyArguments) -> MonthlyAnswer:
    today = datetime.now(timezone.utc).date()
    start_date = date.fromisoformat(f"{args.month}-01") if args.month else today.replace(day=1)
    previous_date = (start_date - timedelta(days=1)).replace(day=1)
    end_date = (start_date.replace(day=28) + timedelta(days=4)).replace(day=1)
    current = MonthlyTotals(**await get_transfer_summary_service(
        session, wallet_id, datetime.combine(start_date, time.min), datetime.combine(end_date, time.min),
    ))
    previous = MonthlyTotals(**await get_transfer_summary_service(
        session, wallet_id, datetime.combine(previous_date, time.min), datetime.combine(start_date, time.min),
    ))
    delta = current.transfer_count - previous.transfer_count
    change = f"{abs(delta)} {'more' if delta > 0 else 'fewer'}" if delta else "the same number of"
    text = (
        f"In {start_date:%B %Y}, your selected wallet had {current.transfer_count} completed transfer(s), "
        f"{change} transfers compared with {previous_date:%B %Y}. "
        f"Incoming: {Decimal(current.incoming):,.2f} VND; outgoing: {Decimal(current.outgoing):,.2f} VND; "
        f"net: {Decimal(current.net):,.2f} VND. "
        "Calendar months use UTC. Pending and rejected transfers are excluded. "
        "Transfers are not necessarily income or spending. This report is calculated locally, not written by the model."
    )
    if start_date == today.replace(day=1):
        text += " The current month is still in progress; the comparison uses the full previous month."
    return MonthlyAnswer(
        wallet_id=wallet_id, text=text, month=f"{start_date:%Y-%m}", current=current, previous=previous,
    )


async def prepare_draft(session: AsyncSession, wallet_id: int, args: DraftArguments) -> DraftAnswer:
    records = (await session.execute(
        select(Wallet, User).join(User, User.id == Wallet.user_id)
        .where(Wallet.id != wallet_id)
        .where(or_(User.id == args.recipient, func.lower(User.name) == args.recipient.lower()))
        .order_by(User.id, Wallet.id).limit(11)
    )).all()
    recipients = [
        Recipient(wallet_id=wallet.id, user_id=user.id, name=user.name or user.id)
        for wallet, user in records
    ]
    if not recipients:
        text = "No recipient matched that exact name or user ID. Please provide the recipient's user ID."
    elif len(recipients) > 10:
        recipients = []
        text = "Too many recipients have that name. Please provide the exact user ID."
    elif len(recipients) > 1:
        text = "Several wallets match. Choose the correct recipient before opening the draft."
    else:
        text = "Draft prepared, not submitted. Review the recipient, amount and note in Money Transfer before sending."
    return DraftAnswer(wallet_id=wallet_id, text=text, amount=f"{args.amount:.2f}", note=args.note, recipients=recipients)


def application_help(wallet_id: int, args: HelpArguments) -> HelpAnswer:
    words = set(re.findall(r"[a-z0-9]+", args.question.lower())) - {
        "a", "an", "the", "is", "it", "my", "me", "to", "of", "in", "how", "what", "why", "can", "i",
    }
    ranked = sorted(
        ((len(words & set(re.findall(r"[a-z0-9]+", f"{doc.id} {doc.title} {doc.excerpt}".lower()))), doc) for doc in HELP_DOCUMENTS),
        key=lambda item: item[0], reverse=True,
    )
    sources = [doc for score, doc in ranked[:3] if score > 0]
    return HelpAnswer(
        wallet_id=wallet_id, sources=sources,
        text="Relevant application documentation is quoted below." if sources else
        "No matching application documentation was found. Ask about transfer review, drafts, privacy, categories, reports or load testing.",
    )


async def fraud_explanation(session: AsyncSession, wallet_id: int, args: FraudArguments) -> FraudAnswer:
    query = select(Transfer).where(involves_wallet(wallet_id))
    if args.transfer_id:
        query = query.where(Transfer.transfer_id == args.transfer_id)
    else:
        query = query.where(Transfer.review_reason.is_not(None))
    transfer = (await session.execute(query.order_by(Transfer.created_at.desc(), Transfer.id.desc()).limit(1))).scalar_one_or_none()
    if transfer is None:
        return FraudAnswer(wallet_id=wallet_id, text="No matching flagged transfer was found in the selected wallet.")
    if transfer.review_reason is None:
        text = "This transfer has no recorded fraud-rule flag."
    else:
        text = f"Recorded reason at submission: {transfer.review_reason}. This is a rule-based flag, not proof of fraud."
    related = (await session.execute(
        select(func.count(Transfer.id)).where(
            involves_wallet(wallet_id), Transfer.id != transfer.id,
            Transfer.created_at >= transfer.created_at - timedelta(seconds=60),
            Transfer.created_at <= transfer.created_at,
        )
    )).scalar_one()
    text += (
        f" There were {related} other recorded transfers involving the selected wallet in the preceding 60 seconds. "
        "This context counts transfer records, not all HTTP attempts."
    )
    if transfer.status == "pending_review":
        text += " Funds have not moved or been reserved. A reviewer must approve or reject it; approval rechecks the balance."
    elif transfer.status == "rejected":
        text += " The transfer was rejected and did not move funds."
    else:
        text += " The transfer is completed."
    text += " This explanation is generated locally. No model approves transfers."
    return FraudAnswer(
        wallet_id=wallet_id, text=text, transfer=TransferInfo.model_validate(transfer), related_count=related,
    )


async def execute_assistant_tool(session: AsyncSession, wallet_id: int, args: AssistantArguments) -> AssistantAnswer:
    if isinstance(args, SearchArguments):
        return await search_transfers(session, wallet_id, args)
    if isinstance(args, MonthlyArguments):
        return await monthly_activity(session, wallet_id, args)
    if isinstance(args, DraftArguments):
        return await prepare_draft(session, wallet_id, args)
    if isinstance(args, HelpArguments):
        return application_help(wallet_id, args)
    if isinstance(args, FraudArguments):
        return await fraud_explanation(session, wallet_id, args)
    if isinstance(args, CategoryArguments):
        return CategoryAnswer(wallet_id=wallet_id, **args.model_dump())
    raise AppException("Unsupported assistant tool", status_code=400)
