# Migrate Data Storage for Vercel Hosting

Currently, the application relies on a local `patient_records_clean.json` file to serve API requests and build the RAG embeddings. When hosting the backend on platforms like Vercel (which are serverless), the local file system is read-only and ephemerally reset, meaning we need an external database.

Since you mentioned both Supabase and MongoDB, here is a detailed plan to transition the application to an external database.

> [!IMPORTANT]
> **Database Recommendation: MongoDB**
> Patient records are inherently document-oriented, containing nested arrays (medications, lab reports, visits, etc). While Supabase (PostgreSQL) handles JSONB, MongoDB provides a seamless 1:1 mapping with our existing JSON structure and makes queries and data migration trivially easy in Python.

## Open Questions

> [!WARNING] 
> **Action Required**: Please confirm your database preference.
> 1. Do you prefer **MongoDB** or **Supabase**? (I recommend MongoDB for this specific NoSQL-like JSON structure).
> 2. Do you already have a connection string (URI) for the database, or would you like me to wait until you set one up?

## Proposed Changes

If we proceed with MongoDB, the architectural changes will be:

---

### Data Migration

We need to push the local JSON data into the external database.

#### [NEW] `scripts/migrate_to_mongodb.py`
A one-time script that connects to your MongoDB cluster and uploads the `patient_records_clean.json` data into a `patients` collection.

---

### Backend API (`backend/app.py`)

We will remove reliance on `load_patient_data()` and query the external database directly.

#### [MODIFY] `backend/app.py`
- Add `pymongo` client initialization using a `MONGODB_URI` environment variable.
- Update `/api/health` to check the MongoDB connection instead of checking if the local JSON file exists.
- Update `/api/patients` to run a MongoDB query (with regex for search) instead of iterating over the local JSON array in memory.
- Update `/api/patients/<id>` to run a direct `find_one({"patient_id": patient_id})` query against the database.

---

### RAG Embedding Pipeline

The RAG engine needs to know how to pull data when rebuilding the vector index.

#### [MODIFY] `vector_embedding/embedding_utils.py` & `embed_patients.py`
- Modify `load_patient_data` (or create `load_patient_data_from_db`) to fetch the list of patients from MongoDB instead of the JSON file when `build_embeddings` is triggered.

---

## Verification Plan

### Automated Tests
- Run the migration script and ensure the documents count matches the JSON file.
- Verify `backend/app.py` successfully boots and connects to the database.

### Manual Verification
- Provide you with the updated API backend and have you click through the UI to ensure the Patient Directory and RAG Query engine work seamlessly while the JSON file is physically deleted or ignored.
