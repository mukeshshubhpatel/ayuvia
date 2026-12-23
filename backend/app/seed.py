"""Load demo data for local development:  python -m app.seed

Every person, hospital and registration number here is invented. Hospital names start with
"Demo" and registration numbers with "DEMO-" so nobody mistakes them for real listings.
"""
import sys
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal, utcnow
from app.core.security import hash_password
from app.knowledge.seed import seed_knowledge
from app.models.audit import record_audit
from app.models.content import ArticleSource, MedicalArticle, ReviewStatus
from app.models.directory import (
    Doctor,
    DoctorHospital,
    DoctorLanguage,
    Hospital,
    HospitalAdmin,
    Specialty,
    VerificationStatus,
)
from app.models.identity import ConsentRecord, PatientProfile, Role, User, UserRole
from app.models.knowledge import Symptom
from app.models.scheduling import AppointmentSlot
from app.seed_content import ARTICLES, DRAFT_ARTICLE

IST = timedelta(hours=5, minutes=30)

SPECIALTIES = [
    ("general-medicine", "General Medicine", "सामान्य चिकित्सा", "stethoscope"),
    ("cardiology", "Cardiology", "हृदय रोग विज्ञान", "heart"),
    ("neurology", "Neurology", "तंत्रिका विज्ञान", "brain"),
    ("pediatrics", "Pediatrics", "बाल रोग", "baby"),
    ("endocrinology", "Endocrinology & Diabetes", "मधुमेह एवं अंतःस्रावी रोग", "droplet"),
    ("orthopedics", "Orthopedics", "हड्डी रोग", "bone"),
    ("dermatology", "Dermatology", "त्वचा रोग", "sparkles"),
    ("obstetrics-gynecology", "Obstetrics & Gynecology", "प्रसूति एवं स्त्री रोग", "flower"),
    ("pulmonology", "Pulmonology", "फेफड़ा रोग", "wind"),
    ("psychiatry", "Psychiatry", "मनोचिकित्सा", "smile"),
    ("ophthalmology", "Ophthalmology", "नेत्र रोग", "eye"),
    ("ent", "ENT", "नाक, कान, गला", "ear"),
]

HOSPITALS = [
    {"key": "mumbai", "name": "Demo Care Multispecialty Hospital", "hospital_type": "multispecialty",
     "address": "12 Example Road, Andheri East", "city": "Mumbai", "state": "Maharashtra", "postal_code": "400069",
     "phone": "+912200000001", "has_emergency": True, "facilities": ["emergency", "icu", "laboratory", "pharmacy", "radiology"],
     "departments": ["general-medicine", "cardiology", "neurology", "orthopedics", "endocrinology"],
     "description": "Illustrative listing used for development. Not a real hospital."},
    {"key": "delhi", "name": "Demo Sunrise Hospital", "hospital_type": "multispecialty",
     "address": "45 Sample Marg, Saket", "city": "New Delhi", "state": "Delhi", "postal_code": "110017",
     "phone": "+911100000002", "has_emergency": True, "facilities": ["emergency", "icu", "laboratory", "blood_bank", "dialysis"],
     "departments": ["general-medicine", "cardiology", "obstetrics-gynecology", "pediatrics", "pulmonology"],
     "description": "Illustrative listing used for development. Not a real hospital."},
    {"key": "bengaluru", "name": "Demo Lakeview Children's & Family Clinic", "hospital_type": "clinic",
     "address": "8 Placeholder Layout, Indiranagar", "city": "Bengaluru", "state": "Karnataka", "postal_code": "560038",
     "phone": "+918000000003", "has_emergency": False, "facilities": ["laboratory", "pharmacy", "vaccination"],
     "departments": ["pediatrics", "dermatology", "general-medicine", "psychiatry"],
     "description": "Illustrative listing used for development. Not a real clinic."},
    {"key": "lucknow", "name": "Demo Government District Hospital", "hospital_type": "government",
     "address": "1 Test Chowk, Hazratganj", "city": "Lucknow", "state": "Uttar Pradesh", "postal_code": "226001",
     "phone": "+915200000004", "has_emergency": True, "facilities": ["emergency", "laboratory", "pharmacy", "maternity"],
     "departments": ["general-medicine", "obstetrics-gynecology", "pediatrics", "ophthalmology", "ent"],
     "description": "Illustrative listing used for development. Not a real hospital."},
]

# name, qualification, years, specialties, languages, hospital key, online?, fee
DOCTORS = [
    ("Dr. Ananya Rao", "MBBS, MD (Medicine), DM (Cardiology)", 14, ["cardiology"], ["en", "hi", "mr"], "mumbai", True, 1200),
    ("Dr. Vikram Sethi", "MBBS, MD (Medicine)", 9, ["general-medicine"], ["en", "hi"], "mumbai", True, 600),
    ("Dr. Farah Siddiqui", "MBBS, MD (Medicine), DM (Endocrinology)", 11, ["endocrinology"], ["en", "hi", "ur"], "mumbai", True, 1000),
    ("Dr. Rohan Kulkarni", "MBBS, MS (Orthopaedics)", 16, ["orthopedics"], ["en", "mr", "hi"], "mumbai", False, 900),
    ("Dr. Meera Iyer", "MBBS, MD (Medicine), DM (Neurology)", 12, ["neurology"], ["en", "ta", "hi"], "mumbai", False, 1100),
    ("Dr. Harpreet Kaur", "MBBS, MS (Obstetrics & Gynaecology)", 18, ["obstetrics-gynecology"], ["en", "hi", "pa"], "delhi", True, 1000),
    ("Dr. Arjun Malhotra", "MBBS, MD (Medicine), DM (Cardiology)", 20, ["cardiology"], ["en", "hi"], "delhi", False, 1500),
    ("Dr. Sana Qureshi", "MBBS, MD (Pulmonary Medicine)", 8, ["pulmonology"], ["en", "hi", "ur"], "delhi", True, 800),
    ("Dr. Kavya Nair", "MBBS, MD (Paediatrics)", 10, ["pediatrics"], ["en", "kn", "ml", "hi"], "bengaluru", True, 700),
    ("Dr. Siddharth Menon", "MBBS, MD (Dermatology)", 7, ["dermatology"], ["en", "kn", "ml"], "bengaluru", True, 800),
    ("Dr. Priya Raghavan", "MBBS, MD (Psychiatry)", 13, ["psychiatry"], ["en", "kn", "ta", "hi"], "bengaluru", True, 1000),
    ("Dr. Alok Srivastava", "MBBS, MD (Medicine)", 22, ["general-medicine"], ["hi", "en"], "lucknow", False, 300),
    ("Dr. Nidhi Verma", "MBBS, DGO, MS (Obstetrics & Gynaecology)", 15, ["obstetrics-gynecology"], ["hi", "en"], "lucknow", False, 400),
    ("Dr. Imran Ansari", "MBBS, MS (Ophthalmology)", 11, ["ophthalmology"], ["hi", "ur", "en"], "lucknow", False, 400),
]

COUNCILS = {"Maharashtra": "Maharashtra Medical Council", "Delhi": "Delhi Medical Council",
            "Karnataka": "Karnataka Medical Council", "Uttar Pradesh": "Uttar Pradesh Medical Council"}

DEMO_PASSWORDS = {"admin": "Admin@12345", "reviewer": "Review@12345", "patient": "Patient@123",
                  "doctor": "Doctor@123", "hospital_admin": "Hospital@123"}


def _user(db: Session, name: str, phone: str, password: str, roles: list[Role], email: str | None = None) -> User:
    u = User(full_name=name, phone=phone, email=email, password_hash=hash_password(password),
             phone_verified=True, preferred_language="en")
    u.roles = [UserRole(role=r.value) for r in roles]
    db.add(u)
    db.flush()
    if Role.patient in roles:
        db.add(PatientProfile(user_id=u.id))
        db.add(ConsentRecord(user_id=u.id, purpose="terms_and_privacy", status="granted", version="2026-12"))
    return u


def _slots(doctor: Doctor, hospital: Hospital, online: bool, days: int = 14) -> list[AppointmentSlot]:
    slots = []
    today_ist = (utcnow() + IST).date()
    for d in range(1, days + 1):
        day: date = today_ist + timedelta(days=d)
        if day.weekday() == 6:  # Sunday off
            continue
        blocks = [(time(10, 0), 6), (time(17, 0), 4)]  # 10:00-13:00 and 17:00-19:00, 30-minute slots
        for start, count in blocks:
            for i in range(count):
                local = datetime.combine(day, start) + timedelta(minutes=30 * i)
                s = (local - IST).replace(tzinfo=UTC)
                slots.append(AppointmentSlot(doctor_id=doctor.id, hospital_id=hospital.id, start_at=s,
                                             end_at=s + timedelta(minutes=30), consultation_type="in_person"))
        if online:
            for i in range(2):  # 20:00-21:00 online
                local = datetime.combine(day, time(20, 0)) + timedelta(minutes=30 * i)
                s = (local - IST).replace(tzinfo=UTC)
                slots.append(AppointmentSlot(doctor_id=doctor.id, hospital_id=None, start_at=s,
                                             end_at=s + timedelta(minutes=30), consultation_type="online"))
    return slots


def seed(db: Session) -> None:
    if db.scalar(select(User).limit(1)):
        if db.scalar(select(Symptom).limit(1)) is None:
            print(f"Users exist; loading the knowledge base only: {seed_knowledge(db)}.")
            db.commit()
        else:
            print("Database already has data; nothing seeded.")
        return

    specs = {}
    for slug, name, name_hi, icon in SPECIALTIES:
        specs[slug] = Specialty(slug=slug, name=name, name_hi=name_hi, icon=icon)
        db.add(specs[slug])
    db.flush()

    admin = _user(db, "Platform Admin (demo)", "+919000000001", DEMO_PASSWORDS["admin"],
                  [Role.platform_admin, Role.patient], "admin@demo.aarogya.local")
    reviewer = _user(db, "Demo Medical Reviewer (placeholder)", "+919000000003", DEMO_PASSWORDS["reviewer"],
                     [Role.content_reviewer], "reviewer@demo.aarogya.local")
    _user(db, "Asha Patel (demo patient)", "+919000000002", DEMO_PASSWORDS["patient"], [Role.patient],
          "patient@demo.aarogya.local")

    hospitals = {}
    for h in HOSPITALS:
        data = {k: v for k, v in h.items() if k not in {"key", "departments"}}
        hosp = Hospital(**data, verification_status=VerificationStatus.verified.value, verified_at=utcnow(),
                        verified_by=admin.id, verification_evidence="Demo record - no real verification performed")
        hosp.departments = [specs[s] for s in h["departments"]]
        db.add(hosp)
        hospitals[h["key"]] = hosp
    db.flush()

    hadmin = _user(db, "Hospital Admin (demo, Mumbai)", "+919000000004", DEMO_PASSWORDS["hospital_admin"],
                   [Role.hospital_admin], "hospital.admin@demo.aarogya.local")
    db.add(HospitalAdmin(hospital_id=hospitals["mumbai"].id, user_id=hadmin.id))

    for n, (name, qual, years, spec_slugs, langs, hkey, online, fee) in enumerate(DOCTORS, start=1):
        hosp = hospitals[hkey]
        u = _user(db, name, f"+91910000{n:04d}", DEMO_PASSWORDS["doctor"], [Role.doctor, Role.patient])
        doc = Doctor(
            user_id=u.id, registration_number=f"DEMO-{hosp.state[:2].upper()}-{n:05d}",
            registration_council=COUNCILS[hosp.state], qualification=qual, experience_years=years,
            bio=f"{name.split()[1]} is a demo profile used to develop and test Aarogya Connect.",
            city=hosp.city, state=hosp.state, offers_in_person=True, offers_online=online, consultation_fee_inr=fee,
            verification_status=VerificationStatus.verified.value, verified_at=utcnow(), verified_by=admin.id,
            verification_evidence="Demo record - no real verification performed",
        )
        doc.specialties = [specs[s] for s in spec_slugs]
        doc.language_rows = [DoctorLanguage(language=l) for l in langs]
        db.add(doc)
        db.flush()
        db.add(DoctorHospital(doctor_id=doc.id, hospital_id=hosp.id, department=specs[spec_slugs[0]].name,
                              affiliation_status="active"))
        db.add_all(_slots(doc, hosp, online))

    # Something for the admin verification queues.
    pending_user = _user(db, "Dr. Pending Applicant (demo)", "+919100009999", DEMO_PASSWORDS["doctor"],
                         [Role.doctor, Role.patient])
    pending = Doctor(user_id=pending_user.id, registration_number="DEMO-MH-99999",
                     registration_council="Maharashtra Medical Council", qualification="MBBS, MD (Paediatrics)",
                     experience_years=4, city="Pune", state="Maharashtra",
                     verification_status=VerificationStatus.pending.value)
    pending.specialties = [specs["pediatrics"]]
    pending.language_rows = [DoctorLanguage(language="en"), DoctorLanguage(language="mr")]
    db.add(pending)
    db.add(Hospital(name="Demo Riverside Nursing Home (pending)", hospital_type="nursing_home",
                    address="3 Draft Street, Kothrud", city="Pune", state="Maharashtra", postal_code="411038",
                    has_emergency=False, facilities=["laboratory"],
                    verification_status=VerificationStatus.pending.value))

    now = utcnow()
    for art in ARTICLES:
        a = MedicalArticle(slug=art["slug"], language=art["language"], category=art["category"], title=art["title"],
                           summary=art["summary"], content=art["content"], review_status=ReviewStatus.published.value,
                           author_id=admin.id, reviewer_id=reviewer.id, reviewed_at=now, published_at=now)
        a.sources = [ArticleSource(**s) for s in art["sources"]]
        db.add(a)
    d = DRAFT_ARTICLE
    db.add(MedicalArticle(slug=d["slug"], language=d["language"], category=d["category"], title=d["title"],
                          summary=d["summary"], content=d["content"], review_status=ReviewStatus.in_review.value,
                          author_id=admin.id))

    knowledge = seed_knowledge(db)

    record_audit(db, actor_id=None, action="system.seed", resource_type="system",
                 details={"doctors": len(DOCTORS), "hospitals": len(HOSPITALS)})
    db.commit()
    print(f"Seeded {len(SPECIALTIES)} specialties, {len(HOSPITALS)} hospitals, {len(DOCTORS)} doctors, "
          f"{len(ARTICLES)} articles.")
    print(f"Knowledge base: {knowledge}.")
    print("Demo sign-ins (mobile / password):")
    print(f"  patient        9000000002 / {DEMO_PASSWORDS['patient']}")
    print(f"  platform admin 9000000001 / {DEMO_PASSWORDS['admin']}")
    print(f"  reviewer       9000000003 / {DEMO_PASSWORDS['reviewer']}")
    print(f"  hospital admin 9000000004 / {DEMO_PASSWORDS['hospital_admin']}")
    print(f"  doctor         9100000001 / {DEMO_PASSWORDS['doctor']}  (Dr. Ananya Rao)")


if __name__ == "__main__":
    if get_settings().environment == "production":
        sys.exit("Refusing to load demo data in production.")
    with SessionLocal() as session:
        seed(session)
