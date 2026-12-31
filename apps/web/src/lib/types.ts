// Mirrors the FastAPI response models (backend/app/modules/*). Keep in sync with /docs.

export type Lang = "en" | "hi";

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface User {
  id: string;
  full_name: string;
  email: string | null;
  phone: string;
  preferred_language: Lang;
  phone_verified: boolean;
  status: string;
  roles: string[];
}

export interface TokenResponse {
  access_token: string;
  expires_in_seconds: number;
  user: User;
}

export interface OtpSent {
  message: string;
  expires_in_seconds: number;
  dev_otp: string | null;
}

export interface Specialty {
  id: string;
  slug: string;
  name: string;
  name_hi: string | null;
  description: string | null;
  icon: string | null;
}

export interface HospitalRef {
  id: string;
  name: string;
  city: string;
  department: string | null;
}

export interface DoctorCard {
  id: string;
  full_name: string;
  qualification: string;
  experience_years: number | null;
  city: string | null;
  state: string | null;
  specialties: Specialty[];
  languages: string[];
  offers_in_person: boolean;
  offers_online: boolean;
  consultation_fee_inr: number | null;
  hospitals: HospitalRef[];
  verification_status: string;
  next_available_at: string | null;
}

export interface DoctorDetail extends DoctorCard {
  bio: string | null;
  registration_council: string;
  registration_number: string;
  verified_at: string | null;
}

export interface Slot {
  id: string;
  start_at: string;
  end_at: string;
  consultation_type: "in_person" | "online";
  hospital_id: string | null;
  status: string;
}

export interface HospitalCard {
  id: string;
  name: string;
  hospital_type: string | null;
  address: string;
  city: string;
  state: string;
  postal_code: string | null;
  phone: string | null;
  has_emergency: boolean;
  facilities: string[];
  departments: Specialty[];
  verification_status: string;
  maps_url: string;
}

export interface HospitalDetail extends HospitalCard {
  description: string | null;
  email: string | null;
  doctors: DoctorCard[];
}

export interface Appointment {
  id: string;
  status: "requested" | "confirmed" | "rescheduled" | "completed" | "cancelled" | "no_show";
  appointment_type: "in_person" | "online";
  start_at: string;
  end_at: string;
  reason: string | null;
  status_note: string | null;
  doctor: { id: string; name: string };
  doctor_specialties: string[];
  hospital: { id: string; name: string } | null;
  hospital_address: string | null;
  created_at: string;
  patient_name: string | null;
  patient_phone: string | null;
}

export interface ArticleCard {
  id: string;
  slug: string;
  language: Lang;
  category: string;
  title: string;
  summary: string;
  reviewed_at: string | null;
}

export interface ArticleDetail extends ArticleCard {
  content: Record<string, string[]>;
  sources: { title: string; publisher: string | null; url: string; published_on: string | null }[];
  reviewer_name: string | null;
  available_languages: Lang[];
}

export interface Category {
  slug: string;
  name: string;
  name_hi: string;
}

export interface PatientProfile {
  user: User;
  date_of_birth: string | null;
  gender: string | null;
  city: string | null;
  state: string | null;
  emergency_contact: { name: string; phone: string; relation: string | null } | null;
}

export interface Meta {
  environment: string;
  demo_data: boolean;
  emergency_numbers: Record<string, string>;
}

// ---- Medical knowledge base ----

export type MatchStrength = "strong" | "moderate" | "weak";
export type TriageLevel = "emergency" | "urgent" | "soon" | "routine" | "self_care";

export interface KbReference {
  title: string;
  publisher: string;
  url: string;
}

export interface ConditionCard {
  slug: string;
  name: string;
  alternative_names: string[];
  summary: string | null;
  body_system: string;
  urgency: string;
  icd10_code: string | null;
  india_priority: boolean;
  contagious: boolean;
}

export interface ConditionDetail extends ConditionCard {
  language: Lang;
  fallback_fields: string[];
  sections: Record<string, string[]>;
  symptom_list: { code: string; name: string; key: boolean }[];
  specialty: { slug: string; name: string; name_hi: string | null } | null;
  icd11_code: string | null;
  references: KbReference[];
  reviewer_name: string | null;
  reviewed_at: string | null;
  next_review_due: string | null;
}

export interface BodySystem {
  name: string;
  count: number;
}

export interface DrugCard {
  slug: string;
  generic_name: string;
  name_hi: string | null;
  drug_class: string;
  rx_required: boolean;
  summary: string | null;
  brand_examples: string[];
}

export interface BrandOut {
  id: string;
  brand_name: string;
  manufacturer: string | null;
  dosage_form: string;
  strength: string;
  status: "unverified" | "verified" | "withdrawn";
  ingredients: { slug: string; generic_name: string; strength: string }[];
}

export interface DrugDetail extends DrugCard {
  language: Lang;
  fallback_fields: string[];
  sections: Record<string, string[]>;
  atc_code: string | null;
  nlem_listed: boolean | null;
  forms: string[];
  brands: BrandOut[];
  interactions: { with_slug: string; with_name: string; severity: string; effect: string }[];
  references: KbReference[];
  reviewer_name: string | null;
  reviewed_at: string | null;
  next_review_due: string | null;
  identifiers: { system: string; code: string; display: string | null; url: string | null }[];
  regulatory: { jurisdiction: "IN" | "US"; authority: string; summary: string; url: string | null; checked_on: string }[];
  more_info: { title: string; url: string; publisher: string; kind: string }[];
  attributions: { source: string; text: string; url: string }[];
}

/** Display names for medicine code systems. */
export const CODE_SYSTEM_NAMES: Record<string, string> = {
  rxnorm: "RxNorm",
  unii: "FDA UNII",
  pubchem_cid: "PubChem CID",
  abdm: "ABDM Drug Registry",
  snomed_ct: "SNOMED CT",
};

export interface SourceInfo {
  key: string;
  name: string;
  publisher: string;
  jurisdiction: string;
  homepage: string;
  terms_url: string;
  licence: string;
  reuse: "show" | "evidence" | "link" | "licence";
  commercial_use: string;
  attribution: string | null;
  rate_limit: string;
  terms_checked_on: string;
  notes: string;
  fetchable: boolean;
  licence_held: boolean;
  blocked_reason: string | null;
  records: number;
  last_fetched: string | null;
}

export interface SourceRecord {
  id: string;
  drug_slug: string;
  drug_name: string;
  source_key: string;
  source_name: string;
  kind: string;
  title: string;
  url: string | null;
  jurisdiction: string;
  data: Record<string, unknown>;
  status: "new" | "accepted" | "dismissed";
  fetched_at: string;
  changed_at: string;
  review_note: string | null;
  public_summary: Record<string, string> | null;
  reviewer_only: boolean;
}

export interface SourceCode {
  id: string;
  drug_slug: string;
  drug_name: string;
  system: string;
  code: string;
  display: string | null;
  source_key: string;
  status: "suggested" | "verified" | "rejected";
  fetched_at: string;
}

export interface LookupItem {
  kind: "drug" | "brand";
  id: string;
  label: string;
  detail: string;
  status: string | null;
}

export interface InteractionResult {
  medicines: { kind: string; id: string; label: string; ingredients: { slug: string; generic_name: string }[] }[];
  interactions: {
    severity: string;
    drugs: { slug: string; generic_name: string }[];
    items: string[];
    effect: string;
    mechanism: string | null;
    management: string;
    references: KbReference[];
  }[];
  duplicates: { drug: { slug: string; generic_name: string }; items: string[] }[];
  pairs_checked: number;
  disclaimer: string;
}

export interface SymptomItem {
  code: string;
  name: string;
  body_area: string;
  common: boolean;
}

export interface Recognised {
  code: string;
  name: string;
  present: boolean;
}

export interface AssessResult {
  triage: { level: TriageLevel; title: string; advice: string; reasons: string[] };
  red_flags: { id: string; level: string; title: string; advice: string; call: string[] }[];
  possible_conditions: {
    slug: string;
    name: string;
    summary: string | null;
    match: MatchStrength;
    matched_symptoms: string[];
    not_reported_key_symptoms: string[];
    urgency: string;
    emergency_signs: string[];
    specialty: { slug: string; name: string } | null;
  }[];
  follow_up_questions: { code: string; question: string }[];
  recognised_symptoms: Recognised[];
  unrecognised_text: boolean;
  duration_days: number | null;
  method: "words" | "ai" | "selected";
  disclaimer: string;
  engine_version: string;
}
