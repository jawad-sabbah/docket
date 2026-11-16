
# Docket

AI-powered Business Document Management & Intelligence Platform.

## Overview

Docket is a B2B SaaS platform designed to help small and medium-sized businesses manage, process, and understand business documents.

The MVP focuses on intelligent supplier invoice management.

## MVP Features

- User authentication and organization management
- Secure invoice upload and storage
- AI-powered invoice data extraction and OCR
- Human review and invoice verification
- Invoice search and filtering
- AI assistant with document source references
- Basic invoice reporting
- Role-based access control and organization data isolation

## Technology Stack

### Backend
- Python
- FastAPI
- PostgreSQL + pgvector
- Redis + Celery

### Frontend
- Next.js
- TypeScript
- Tailwind CSS

### Infrastructure
- Docker & Docker Compose
- GitHub Actions (CI/CD)
- Git & GitHub

## Architecture

Docket follows a Modular Monolith architecture with:

- Clean Architecture principles
- SOLID design principles
- Domain-based modular organization
- Separation of business logic and infrastructure
- Multi-tenant data isolation

## Project Structure

docket/
├── backend/          # FastAPI backend
├── frontend/         # Next.js frontend
├── infrastructure/   # Docker and deployment
├── docs/             # Technical documentation
├── .gitignore
└── README.md

## Development Status

Sprint 0 — Technical Infrastructure & Project Setup

Current focus: Establishing the repository, application foundations, development environment, and CI/CD pipeline.

## Getting Started

Local development instructions will be added during Sprint 0.

## Development Principles

- Follow Clean Architecture and SOLID
- Implement one Jira ticket at a time
- Write and run tests before completing tasks
- Document important architecture decisions
- Never commit credentials or secrets

## License

Proprietary — All rights reserved.
