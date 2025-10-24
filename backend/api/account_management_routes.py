"""
Account Management API Routes - Handle CRUD operations for trading accounts
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
import logging

from database.connection import SessionLocal
from database.models import Account, AIDecisionLog
from repositories.account_repo import (
    create_account, get_account, get_accounts_by_user,
    update_account, update_account_cash, deactivate_account,
    get_or_create_default_account
)
from repositories.user_repo import verify_auth_session, get_user
from schemas.account import (
    AccountCreate, AccountUpdate, AccountOut, AccountOverview
)
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_current_user_id(session_token: str, db: Session = Depends(get_db)) -> int:
    """Get current user ID from session token"""
    user_id = verify_auth_session(db, session_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return user_id


@router.get("/", response_model=List[AccountOut])
async def list_user_accounts(session_token: str, db: Session = Depends(get_db)):
    """Get all trading accounts for the current user"""
    try:
        user_id = await get_current_user_id(session_token, db)
        accounts = get_accounts_by_user(db, user_id, active_only=True)
        
        return [
            AccountOut(
                id=account.id,
                user_id=account.user_id,
                name=account.name,
                model=account.model,
                base_url=account.base_url,
                api_key="****" + account.api_key[-4:] if account.api_key else "",  # Mask API key
                initial_capital=float(account.initial_capital),
                current_cash=float(account.current_cash),
                frozen_cash=float(account.frozen_cash),
                account_type=account.account_type,
                is_active=account.is_active == "true"
            )
            for account in accounts
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get account list: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get account list: {str(e)}")


@router.post("/", response_model=AccountOut)
async def create_trading_account(
    session_token: str,
    account_data: AccountCreate,
    db: Session = Depends(get_db)
):
    """Create a new trading account"""
    try:
        user_id = await get_current_user_id(session_token, db)
        
        # Check if account name exists for this user
        existing_accounts = get_accounts_by_user(db, user_id, active_only=True)
        for acc in existing_accounts:
            if acc.name == account_data.name:
                raise HTTPException(status_code=400, detail="Account name already exists")
        
        account = create_account(
            db=db,
            user_id=user_id,
            name=account_data.name,
            account_type=account_data.account_type,
            initial_capital=account_data.initial_capital,
            model=account_data.model,
            base_url=account_data.base_url,
            api_key=account_data.api_key
        )
        
        return AccountOut(
            id=account.id,
            user_id=account.user_id,
            name=account.name,
            model=account.model,
            base_url=account.base_url,
            api_key="****" + account.api_key[-4:] if account.api_key else "",
            initial_capital=float(account.initial_capital),
            current_cash=float(account.current_cash),
            frozen_cash=float(account.frozen_cash),
            account_type=account.account_type,
            is_active=account.is_active == "true"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create account: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create account: {str(e)}")


@router.get("/{account_id}", response_model=AccountOut)
async def get_account_details(
    account_id: int,
    session_token: str,
    db: Session = Depends(get_db)
):
    """Get account details"""
    try:
        user_id = await get_current_user_id(session_token, db)
        account = get_account(db, account_id)
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        if account.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return AccountOut(
            id=account.id,
            user_id=account.user_id,
            name=account.name,
            model=account.model,
            base_url=account.base_url,
            api_key="****" + account.api_key[-4:] if account.api_key else "",
            initial_capital=float(account.initial_capital),
            current_cash=float(account.current_cash),
            frozen_cash=float(account.frozen_cash),
            account_type=account.account_type,
            is_active=account.is_active == "true"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get account details: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get account details: {str(e)}")


@router.put("/{account_id}", response_model=AccountOut)
async def update_trading_account(
    account_id: int,
    session_token: str,
    account_data: AccountUpdate,
    db: Session = Depends(get_db)
):
    """Update trading account"""
    try:
        user_id = await get_current_user_id(session_token, db)
        account = get_account(db, account_id)
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        if account.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Check if new name conflicts with existing accounts
        if account_data.name:
            existing_accounts = get_accounts_by_user(db, user_id, active_only=True)
            for acc in existing_accounts:
                if acc.name == account_data.name and acc.id != account_id:
                    raise HTTPException(status_code=400, detail="Account name already exists")
        
        updated_account = update_account(
            db=db,
            account_id=account_id,
            name=account_data.name,
            model=account_data.model,
            base_url=account_data.base_url,
            api_key=account_data.api_key
        )
        
        return AccountOut(
            id=updated_account.id,
            user_id=updated_account.user_id,
            name=updated_account.name,
            model=updated_account.model,
            base_url=updated_account.base_url,
            api_key="****" + updated_account.api_key[-4:] if updated_account.api_key else "",
            initial_capital=float(updated_account.initial_capital),
            current_cash=float(updated_account.current_cash),
            frozen_cash=float(updated_account.frozen_cash),
            account_type=updated_account.account_type,
            is_active=updated_account.is_active == "true"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update account: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to update account: {str(e)}")


@router.delete("/{account_id}")
async def delete_trading_account(
    account_id: int,
    session_token: str,
    db: Session = Depends(get_db)
):
    """Delete trading account (soft delete)"""
    try:
        user_id = await get_current_user_id(session_token, db)
        account = get_account(db, account_id)
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        if account.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        deactivate_account(db, account_id)
        return {"message": f"Account {account.name} deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete account: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to delete account: {str(e)}")


@router.get("/{account_id}/default")
async def get_or_create_default(
    session_token: str,
    db: Session = Depends(get_db)
):
    """Get or create default account (for backward compatibility)"""
    try:
        user_id = await get_current_user_id(session_token, db)
        account = get_or_create_default_account(db, user_id)
        
        return AccountOut(
            id=account.id,
            user_id=account.user_id,
            name=account.name,
            model=account.model,
            base_url=account.base_url,
            api_key="****" + account.api_key[-4:] if account.api_key else "",
            initial_capital=float(account.initial_capital),
            current_cash=float(account.current_cash),
            frozen_cash=float(account.frozen_cash),
            account_type=account.account_type,
            is_active=account.is_active == "true"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get default account: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get default account: {str(e)}")


# AI Decision endpoints
class AIDecisionOut(BaseModel):
    id: int
    account_id: int
    decision_time: str
    reason: str
    operation: str
    symbol: Optional[str]
    prev_portion: float
    target_portion: float
    total_balance: float
    executed: str
    order_id: Optional[int]

    class Config:
        from_attributes = True


@router.get("/{account_id}/ai-decisions", response_model=List[AIDecisionOut])
async def get_ai_decisions(
    account_id: int,
    operation: Optional[str] = None,
    symbol: Optional[str] = None,
    executed: Optional[bool] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get AI decisions for an account"""
    try:
        # Skip authentication for demo mode
        user_id = None  # No session token needed for demo
        
        # Get account to verify access
        account = get_account(db, account_id)
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        # Build query
        query = db.query(AIDecisionLog).filter(AIDecisionLog.account_id == account_id)
        
        # Apply filters
        if operation:
            query = query.filter(AIDecisionLog.operation == operation.lower())
        if symbol:
            query = query.filter(AIDecisionLog.symbol == symbol.upper())
        if executed is not None:
            query = query.filter(AIDecisionLog.executed == "true" if executed else "false")
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                query = query.filter(AIDecisionLog.decision_time >= start_dt)
            except ValueError:
                pass  # Ignore invalid date format
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                query = query.filter(AIDecisionLog.decision_time <= end_dt)
            except ValueError:
                pass  # Ignore invalid date format
        
        # Order by decision time (newest first)
        query = query.order_by(AIDecisionLog.decision_time.desc())
        
        # Apply limit
        if limit:
            query = query.limit(limit)
        
        decisions = query.all()
        
        return [
            AIDecisionOut(
                id=decision.id,
                account_id=decision.account_id,
                decision_time=decision.decision_time.isoformat(),
                reason=decision.reason,
                operation=decision.operation,
                symbol=decision.symbol,
                prev_portion=float(decision.prev_portion),
                target_portion=float(decision.target_portion),
                total_balance=float(decision.total_balance),
                executed=decision.executed,
                order_id=decision.order_id
            )
            for decision in decisions
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get AI decisions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get AI decisions: {str(e)}")


@router.get("/{account_id}/ai-decisions/{decision_id}", response_model=AIDecisionOut)
async def get_ai_decision_by_id(
    account_id: int,
    decision_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific AI decision"""
    try:
        # Get account to verify access
        account = get_account(db, account_id)
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        # Get decision
        decision = db.query(AIDecisionLog).filter(
            AIDecisionLog.id == decision_id,
            AIDecisionLog.account_id == account_id
        ).first()
        
        if not decision:
            raise HTTPException(status_code=404, detail="AI decision not found")
        
        return AIDecisionOut(
            id=decision.id,
            account_id=decision.account_id,
            decision_time=decision.decision_time.isoformat(),
            reason=decision.reason,
            operation=decision.operation,
            symbol=decision.symbol,
            prev_portion=float(decision.prev_portion),
            target_portion=float(decision.target_portion),
            total_balance=float(decision.total_balance),
            executed=decision.executed,
            order_id=decision.order_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get AI decision: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get AI decision: {str(e)}")


@router.get("/{account_id}/ai-decisions/stats")
async def get_ai_decision_stats(
    account_id: int,
    days: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get AI decision statistics"""
    try:
        # Get account to verify access
        account = get_account(db, account_id)
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        # Build query
        query = db.query(AIDecisionLog).filter(AIDecisionLog.account_id == account_id)
        
        # Filter by date range if specified
        if days:
            from datetime import timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            query = query.filter(AIDecisionLog.decision_time >= cutoff_date)
        
        decisions = query.all()
        
        # Calculate statistics
        total_decisions = len(decisions)
        executed_decisions = len([d for d in decisions if d.executed == "true"])
        execution_rate = executed_decisions / total_decisions if total_decisions > 0 else 0
        
        # Count operations
        operations = {}
        total_target_portion = 0
        for decision in decisions:
            op = decision.operation
            operations[op] = operations.get(op, 0) + 1
            total_target_portion += float(decision.target_portion)
        
        avg_target_portion = total_target_portion / total_decisions if total_decisions > 0 else 0
        
        return {
            "total_decisions": total_decisions,
            "executed_decisions": executed_decisions,
            "execution_rate": execution_rate,
            "operations": operations,
            "avg_target_portion": avg_target_portion
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get AI decision stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get AI decision stats: {str(e)}")