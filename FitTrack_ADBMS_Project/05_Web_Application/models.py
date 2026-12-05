"""
FitTrack Pydantic Request & Validation Schemas.
Enforces domain bounds and clean input normalization at the API boundary.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class MemberCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    branch_id: int = Field(..., gt=0)
    address_id: int = Field(default=1, gt=0)
    role: Literal["MEMBER", "TRAINER", "ADMIN"] = "MEMBER"
    dob: str = Field(default="1996-01-15")
    gender: Literal["Male", "Female", "Other"] = "Other"
    height_cm: float = Field(default=172.0, gt=50, le=260)
    weight_kg: float = Field(default=70.0, gt=20, le=300)
    emergency_contact: Optional[str] = None
    blood_group: str = Field(default="O+", max_length=10)
    fitness_goal: str = Field(default="general_fitness", max_length=50)

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return cleaned


class MemberProfileUpdateRequest(BaseModel):
    height_cm: float = Field(..., gt=50, le=260)
    weight_kg: float = Field(..., gt=20, le=300)
    emergency_contact: str = Field(..., min_length=7, max_length=20)
    fitness_goal: str = Field(..., min_length=2, max_length=50)
    target_weight: Optional[float] = Field(default=None, gt=20, le=300)


class CartItemAddRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    plan_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, gt=0, le=12)


class CartCheckoutRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    branch_id: int = Field(..., gt=0)
    payment_mode: Literal["UPI", "CREDIT_CARD", "DEBIT_CARD", "CASH", "NET_BANKING"]
    coupon_code: Optional[str] = None


class CouponValidateRequest(BaseModel):
    coupon_code: str = Field(..., min_length=2, max_length=30)
    base_amount: float = Field(..., ge=0)


class SubscriptionCreateRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    plan_id: int = Field(..., gt=0)
    branch_id: int = Field(..., gt=0)
    payment_mode: Literal["UPI", "CREDIT_CARD", "DEBIT_CARD", "CASH", "NET_BANKING"]
    coupon_code: Optional[str] = None


class BookingCreateRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    class_id: int = Field(..., gt=0)


class BookingCancelRequest(BaseModel):
    booking_id: int = Field(..., gt=0)


class EquipmentStatusUpdateRequest(BaseModel):
    equipment_id: int = Field(..., gt=0)
    condition_status: Literal["OPERATIONAL", "UNDER_MAINTENANCE", "RETIRED"]


class ReviewCreateRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    trainer_id: int = Field(..., gt=0)
    rating: int = Field(..., ge=1, le=5)
    comments: str = Field(..., min_length=3, max_length=500)


class RefundCreateRequest(BaseModel):
    payment_id: int = Field(..., gt=0)
    refund_amount: float = Field(..., gt=0)
    refund_reason: str = Field(..., min_length=4, max_length=255)


class AttendanceActionRequest(BaseModel):
    member_id: int = Field(..., gt=0)
    branch_id: int = Field(..., gt=0)


class DietJsonUpdateRequest(BaseModel):
    diet_id: int = Field(..., gt=0)
    hydration_liters: float = Field(..., gt=0, le=15)
    protein_grams: int = Field(..., gt=0, le=500)


class XmlXPathQueryRequest(BaseModel):
    xml_doc_id: int = Field(default=1, gt=0)
    xpath: str = Field(..., min_length=1, max_length=200)


class QueryExecuteRequest(BaseModel):
    sql: str = Field(..., min_length=1)
