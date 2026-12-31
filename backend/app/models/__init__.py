"""Import every model so Base.metadata is complete (used by Alembic and tests)."""
from app.models.audit import AuditLog
from app.models.content import ArticleSource, MedicalArticle
from app.models.directory import (
    Doctor,
    DoctorHospital,
    DoctorLanguage,
    DoctorSpecialty,
    Hospital,
    HospitalAdmin,
    HospitalDepartment,
    Specialty,
)
from app.models.knowledge import (
    BrandIngredient,
    Condition,
    ConditionReference,
    ConditionSymptom,
    ConditionText,
    Drug,
    DrugBrand,
    DrugInteraction,
    DrugReference,
    DrugText,
    Symptom,
)
from app.models.medsources import DrugCode, DrugSourceRecord, SourceSyncRun
from app.models.identity import ConsentRecord, OtpCode, PatientProfile, User, UserRole
from app.models.scheduling import Appointment, AppointmentSlot

__all__ = [
    "Appointment", "AppointmentSlot", "ArticleSource", "AuditLog", "BrandIngredient", "Condition", "ConditionReference", "ConditionSymptom",
    "ConditionText", "Drug", "DrugBrand", "DrugCode", "DrugInteraction", "DrugReference", "DrugSourceRecord", "DrugText", "SourceSyncRun", "Symptom", "ConsentRecord", "Doctor",
    "DoctorHospital", "DoctorLanguage", "DoctorSpecialty", "Hospital", "HospitalAdmin",
    "HospitalDepartment", "MedicalArticle", "OtpCode", "PatientProfile", "Specialty", "User", "UserRole",
]
