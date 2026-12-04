# ANGDAAN CONNECT — Data Model

Implemented in `backend/app/models.py` via SQLAlchemy 2.0:

1. **`users`**: `id`, `username`, `display_name`, `email`, `password_hash`, `role` (`institution_staff`, `admin`, `authority_demo`), `institution_id` (FK -> `institutions.id`, nullable), `status`, `created_at`, `updated_at`.
2. **`institutions`**: `id`, `slug`, `name`, `institution_type` (`transplant`, `eye`, `college`), `authority_badge`, `address`, `city`, `district`, `state`, `pin_code`, `official_phone`, `official_website`, `programme_or_procedure_details`, `verification_source_title`, `verification_source_url`, `verification_status` (`verified`, `demo`, `needs_review`, `inactive`), `last_verified_at`, `created_at`, `updated_at`.
3. **`institution_procedures`**: `id`, `institution_id` (FK), `procedure_code` (`kidney`, `liver`, `heart`, `lung`, `cornea`, `skin`, `whole_body`), `procedure_name`, `authorisation_reference`, `source_url`, `verification_status`, `last_verified_at`.
4. **`knowledge_sources`**: `id`, `title`, `organisation`, `url`, `topic`, `published_or_updated_at`, `checked_at`, `verification_status`, `notes`.
5. **`knowledge_chunks`**: `id`, `source_id` (FK), `topic`, `title`, `language`, `chunk_text`, `keywords`, `updated_at`.
6. **`body_donation_enquiries`**: `id`, `reference_code`, `withdrawal_token_hash`, `submitter_name`, `mobile_number`, `city`, `district`, `preferred_contact_method`, `message` (max 300 chars), `status` (`New enquiry`, `Contacted`, `Official process explained`, `Closed`, `Withdrawn`), `created_at`, `updated_at`, `withdrawn_at`.
7. **`enquiry_recipients`**: `id`, `enquiry_id` (FK), `institution_id` (FK), `consent_given`, `consent_timestamp`, `recipient_status`, `last_contacted_at`.
8. **`notifications`**: `id`, `institution_id` (FK, nullable for authority demo), `enquiry_recipient_id` (FK, nullable), `notification_type`, `title`, `body`, `simulated` (always `True` in demo), `read_at`, `created_at`.
9. **`home_death_guidance_sessions`**: `id`, `broad_location`, `guidance_category`, `contacted_professional`, `pledge_status_known`, `emergency_confirmed_clear`, `demo_only`, `created_at`. (Stores no medical details or personal identifiers.)
10. **`audit_logs`**: `id`, `actor_user_id`, `actor_role`, `action`, `entity_type`, `entity_id`, `timestamp`, `metadata_json`.
