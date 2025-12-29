-- Enable pgvector extension for RAG
CREATE EXTENSION IF NOT EXISTS vector;

-- Users table
CREATE TABLE users (
    user_email VARCHAR(255) PRIMARY KEY,
    user_name VARCHAR(255) NOT NULL,
    user_password VARCHAR(255) NOT NULL,
    study_session_duration INTEGER, -- minutes
    total_study_hours_per_day DECIMAL(4,2),
    total_study_hours_per_week DECIMAL(5,2),
    availability JSONB, -- flexible schedule storage
    created_at TIMESTAMP DEFAULT NOW()
);

-- Subjects table
CREATE TABLE subjects (
    subject_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- User_Subjects (junction table with additional info)
CREATE TABLE user_subjects (
    user_subject_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_email VARCHAR(255) REFERENCES users(user_email) ON DELETE CASCADE,
    subject_id UUID REFERENCES subjects(subject_id) ON DELETE CASCADE,
    difficulty_rating INTEGER CHECK (difficulty_rating BETWEEN 1 AND 5),
    priority INTEGER CHECK (priority BETWEEN 1 AND 5),
    deadline DATE,
    colour VARCHAR(7), -- hex color code
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_email, subject_id)
);

-- Topics table
CREATE TABLE topics (
    topic_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_subject_id UUID REFERENCES user_subjects(user_subject_id) ON DELETE CASCADE,
    topic_name VARCHAR(255) NOT NULL,
    topic_difficulty INTEGER CHECK (topic_difficulty BETWEEN 1 AND 5),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Materials table (for uploaded documents)
CREATE TABLE materials (
    material_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_subject_id UUID REFERENCES user_subjects(user_subject_id) ON DELETE CASCADE,
    topic_id UUID REFERENCES topics(topic_id) ON DELETE SET NULL,
    storage_url TEXT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50),
    file_size BIGINT,
    upload_date TIMESTAMP DEFAULT NOW(),
    processing_status VARCHAR(20) DEFAULT 'pending' CHECK (processing_status IN ('pending', 'processing', 'processed', 'failed')),
    extracted_text TEXT,
    metadata JSONB
);

-- Vector embeddings table for RAG
CREATE TABLE material_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    material_id UUID REFERENCES materials(material_id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    embedding vector(1536), -- OpenAI embeddings are 1536 dimensions
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for vector similarity search
CREATE INDEX ON material_embeddings USING ivfflat (embedding vector_cosine_ops);

-- Assignments table
CREATE TABLE assignments (
    assignment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_subject_id UUID REFERENCES user_subjects(user_subject_id) ON DELETE CASCADE,
    topic_id UUID REFERENCES topics(topic_id) ON DELETE SET NULL,
    assignment_type VARCHAR(50),
    due_date TIMESTAMP,
    title VARCHAR(255),
    description TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);