"""
Loan Fraud Detection Providers

External feature providers for traditional loan fraud detection rules.
These providers query the database tables to check for fraud indicators.
"""

import logging
from typing import Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import text
from sqlalchemy.orm import Session
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class LoanFraudProviders:
    """Collection of loan fraud detection providers"""
    
    @staticmethod
    async def check_active_loans(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if customer has active loans
        
        Rule 1: Fraud if applicant has an existing active loan
        
        Args:
            db: Database session
            payload: {"customer_id": "..."}
            
        Returns:
            {"has_active_loan": bool}
        """
        customer_id = payload.get("customer_id")
        
        query = text("""
            SELECT COUNT(*) as active_count
            FROM "CustomerLoan"
            WHERE customer_id = :customer_id
            AND status IN ('active', 'approved', 'disbursed')
        """)
        
        result = db.execute(query, {"customer_id": customer_id}).fetchone()
        active_count = result[0] if result else 0
        
        has_active = active_count > 0
        
        logger.info(
            f"Active loan check: customer_id={customer_id}, active_count={active_count}, has_active={has_active}"
        )
        
        return {
            "has_active_loan": has_active,
            "active_loan_count": active_count
        }
    
    @staticmethod
    async def check_phone_variations(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check for phone number variations with similar names
        
        Rule 2: Fraud if customer has varying phone numbers but similar name/gender
        
        Args:
            db: Database session
            payload: {"full_name": "...", "gender": "...", "phone": "..."}
            
        Returns:
            {"similar_name_diff_phone": bool}
        """
        full_name = payload.get("full_name", "").strip()
        gender = payload.get("gender", "").strip()
        phone = payload.get("phone", "").strip()
        
        # Find customers with similar names and same gender but different phone
        query = text("""
            SELECT phone, full_name
            FROM "Customer"
            WHERE gender = :gender
            AND phone != :phone
            AND full_name IS NOT NULL
        """)
        
        results = db.execute(query, {"gender": gender, "phone": phone}).fetchall()
        
        # Check name similarity using fuzzy matching
        similarity_threshold = 0.85
        found_similar = False
        
        for row in results:
            other_phone, other_name = row
            if other_name:
                similarity = SequenceMatcher(None, full_name.lower(), other_name.lower()).ratio()
                if similarity >= similarity_threshold:
                    found_similar = True
                    logger.info(
                        f"Phone variation detected: {full_name} ({phone}) similar to {other_name} ({other_phone}), "
                        f"similarity={similarity:.2f}"
                    )
                    break
        
        return {
            "similar_name_diff_phone": found_similar,
            "name_similarity_threshold": similarity_threshold
        }
    
    @staticmethod
    async def check_recent_applications(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check for repeat applications within 24 hours
        
        Rule 3: Fraud if customer reapplied within 24 hours
        
        Args:
            db: Database session
            payload: {"customer_id": "...", "application_timestamp": "..."}
            
        Returns:
            {"recent_application_within_24h": bool}
        """
        customer_id = payload.get("customer_id")
        application_timestamp_str = payload.get("application_timestamp")
        
        # Parse timestamp
        if isinstance(application_timestamp_str, str):
            application_timestamp = datetime.fromisoformat(application_timestamp_str.replace('Z', '+00:00'))
        else:
            application_timestamp = application_timestamp_str
        
        # Check for applications within last 24 hours
        time_threshold = application_timestamp - timedelta(hours=24)
        
        query = text("""
            SELECT COUNT(*) as recent_count
            FROM "CustomerLoan"
            WHERE customer_id = :customer_id
            AND loan_approval_date >= :time_threshold
            AND loan_approval_date < :current_time
        """)
        
        result = db.execute(query, {
            "customer_id": customer_id,
            "time_threshold": time_threshold,
            "current_time": application_timestamp
        }).fetchone()
        
        recent_count = result[0] if result else 0
        has_recent = recent_count > 0
        
        logger.info(
            f"Repeat application check: customer_id={customer_id}, "
            f"recent_count={recent_count}, has_recent={has_recent}"
        )
        
        return {
            "recent_application_within_24h": has_recent,
            "recent_application_count": recent_count
        }
    
    @staticmethod
    async def check_blacklist(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check against blacklist database
        
        Rule 4: Fraud if customer found in BlackListedCustomer table
        
        Args:
            db: Database session
            payload: {"full_name": "...", "phone": "...", "nid": "...", "tin": "..."}
            
        Returns:
            {"is_blacklisted": bool}
        """
        full_name = payload.get("full_name", "").strip()
        phone = payload.get("phone", "").strip()
        nid = payload.get("nid", "").strip()
        tin = payload.get("tin", "").strip()
        
        # Check blacklist by multiple criteria
        conditions = []
        params = {}
        
        if full_name:
            conditions.append("LOWER(full_name) = LOWER(:full_name)")
            params["full_name"] = full_name
        
        if phone:
            conditions.append("phone = :phone")
            params["phone"] = phone
        
        if nid:
            conditions.append('"NID" = :nid')
            params["nid"] = nid
        
        if tin:
            conditions.append("tin = :tin")
            params["tin"] = tin
        
        if not conditions:
            return {"is_blacklisted": False}
        
        where_clause = " OR ".join(conditions)
        query_str = f"""
            SELECT COUNT(*) as blacklist_count, 
                   STRING_AGG(reason, '; ') as reasons
            FROM "BlackListedCustomer"
            WHERE {where_clause}
        """
        
        query = text(query_str)
        result = db.execute(query, params).fetchone()
        
        blacklist_count = result[0] if result else 0
        reasons = result[1] if result and result[1] else ""
        is_blacklisted = blacklist_count > 0
        
        if is_blacklisted:
            logger.warning(
                f"Blacklist match found: full_name={full_name}, phone={phone}, "
                f"nid={nid}, tin={tin}, reasons={reasons}"
            )
        
        return {
            "is_blacklisted": is_blacklisted,
            "blacklist_count": blacklist_count,
            "blacklist_reasons": reasons
        }
    
    @staticmethod
    async def check_financial_consistency(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check for altered financial data in multiple applications
        
        Rule 5: Fraud if customer submitted multiple applications with significantly different financial data
        
        Args:
            db: Database session
            payload: {"customer_id": "...", "annual_income": float, "annual_profit": float, "current_capital": float}
            
        Returns:
            {"has_inconsistent_financials": bool}
        """
        customer_id = payload.get("customer_id")
        current_income = float(payload.get("annual_income", 0))
        current_profit = float(payload.get("annual_profit", 0))
        current_capital = float(payload.get("current_capital", 0))
        
        # Get historical financial data for this customer
        query = text("""
            SELECT annual_income, annual_profit, current_capital
            FROM "CustomerBusiness"
            WHERE customer_id = :customer_id
        """)
        
        results = db.execute(query, {"customer_id": customer_id}).fetchall()
        
        if not results:
            # No historical data, cannot determine inconsistency
            return {"has_inconsistent_financials": False}
        
        # Check for significant variations (> 30% difference)
        variance_threshold = 0.30
        has_inconsistency = False
        
        for row in results:
            hist_income, hist_profit, hist_capital = row
            
            # Calculate percentage differences
            if hist_income and hist_income > 0:
                income_diff = abs(current_income - hist_income) / hist_income
                if income_diff > variance_threshold:
                    has_inconsistency = True
                    logger.warning(
                        f"Income inconsistency: customer_id={customer_id}, "
                        f"current={current_income}, historical={hist_income}, diff={income_diff:.2%}"
                    )
            
            if hist_profit and hist_profit > 0:
                profit_diff = abs(current_profit - hist_profit) / hist_profit
                if profit_diff > variance_threshold:
                    has_inconsistency = True
                    logger.warning(
                        f"Profit inconsistency: customer_id={customer_id}, "
                        f"current={current_profit}, historical={hist_profit}, diff={profit_diff:.2%}"
                    )
            
            if hist_capital and hist_capital > 0:
                capital_diff = abs(current_capital - hist_capital) / hist_capital
                if capital_diff > variance_threshold:
                    has_inconsistency = True
                    logger.warning(
                        f"Capital inconsistency: customer_id={customer_id}, "
                        f"current={current_capital}, historical={hist_capital}, diff={capital_diff:.2%}"
                    )
            
            if has_inconsistency:
                break
        
        return {
            "has_inconsistent_financials": has_inconsistency,
            "variance_threshold": variance_threshold
        }
    
    @staticmethod
    async def verify_tin(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify TIN number against registered business name
        
        Rule 6: Fraud if TIN number does not match registered business name
        
        Args:
            db: Database session
            payload: {"tin": "...", "business_name": "..."}
            
        Returns:
            {"tin_mismatch": bool}
        """
        tin = payload.get("tin", "").strip()
        business_name = payload.get("business_name", "").strip()
        
        if not tin or not business_name:
            return {"tin_mismatch": False}
        
        # Check if TIN exists with different business name
        query = text("""
            SELECT business_name
            FROM "CustomerBusiness"
            WHERE tin = :tin
            AND LOWER(business_name) != LOWER(:business_name)
        """)
        
        result = db.execute(query, {"tin": tin, "business_name": business_name}).fetchone()
        
        has_mismatch = result is not None
        
        if has_mismatch:
            registered_name = result[0]
            logger.warning(
                f"TIN mismatch: tin={tin}, claimed={business_name}, registered={registered_name}"
            )
            return {
                "tin_mismatch": True,
                "registered_business_name": registered_name
            }
        
        return {"tin_mismatch": False}
    
    @staticmethod
    async def verify_nid_kyc(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify NID against KYC service
        
        Rule 7: Fraud if NID does not match KYC service data
        
        Note: This is a dummy implementation. In production, this would call
        an external KYC API service.
        
        Args:
            db: Database session
            payload: {"nid": "...", "full_name": "...", "birth_date": "..."}
            
        Returns:
            {"nid_mismatch": bool}
        """
        nid = payload.get("nid", "").strip()
        full_name = payload.get("full_name", "").strip()
        birth_date_str = payload.get("birth_date", "")
        
        if not nid or not full_name:
            return {"nid_mismatch": False}
        
        # Parse birth_date
        if isinstance(birth_date_str, str):
            birth_date = datetime.fromisoformat(birth_date_str.replace('Z', '+00:00'))
        else:
            birth_date = birth_date_str
        
        # Check Customer table for NID with different name/birth_date
        query = text("""
            SELECT full_name, birth_date
            FROM "Customer"
            WHERE "NID" = :nid
            AND (
                LOWER(full_name) != LOWER(:full_name)
                OR birth_date != :birth_date
            )
        """)
        
        result = db.execute(query, {
            "nid": nid,
            "full_name": full_name,
            "birth_date": birth_date
        }).fetchone()
        
        has_mismatch = result is not None
        
        if has_mismatch:
            registered_name, registered_birth_date = result
            logger.warning(
                f"NID mismatch: nid={nid}, "
                f"claimed_name={full_name}, registered_name={registered_name}, "
                f"claimed_dob={birth_date}, registered_dob={registered_birth_date}"
            )
            return {
                "nid_mismatch": True,
                "registered_name": registered_name,
                "registered_birth_date": str(registered_birth_date)
            }
        
        # TODO: In production, call external KYC API service here
        # kyc_response = await call_kyc_service(nid, full_name, birth_date)
        # return {"nid_mismatch": kyc_response.mismatch}
        
        return {"nid_mismatch": False}


# Provider registry mapping
LOAN_FRAUD_PROVIDER_REGISTRY = {
    "check_active_loans": LoanFraudProviders.check_active_loans,
    "check_phone_variations": LoanFraudProviders.check_phone_variations,
    "check_recent_applications": LoanFraudProviders.check_recent_applications,
    "check_blacklist": LoanFraudProviders.check_blacklist,
    "check_financial_consistency": LoanFraudProviders.check_financial_consistency,
    "verify_tin": LoanFraudProviders.verify_tin,
    "verify_nid_kyc": LoanFraudProviders.verify_nid_kyc,
}
