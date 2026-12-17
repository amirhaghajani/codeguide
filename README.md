# CodeGuide

**AI assistant for understanding FastAPI projects.**

CodeGuide is an AI-powered assistant that understands the structure, APIs, and business logic of Python FastAPI applications.

Developers can ask questions about their codebase and receive answers based on the actual source code, with references to relevant files and code locations.

## English

### Initial Features (Version 1)

- Analyze FastAPI routes and their dependencies.
- Discover related services, schemas, models, and functions.
- Build a searchable knowledge base.
- Answer questions using an LLM and relevant source-code context.
- Monitor local source files and update the knowledge base when code changes.

### Source Configuration

**Version 1:** Read source code from a local filesystem path.

**Future versions:** Support Git repositories, including GitHub and GitLab.

### Technology

- Python
- FastAPI
- Python AST
- SQLite (local database)
- sqlite-vec (vector search)
- OpenRouter (GLM-5.3 Free)

### Database Strategy

CodeGuide starts with SQLite and sqlite-vec.

- No external database server required.
- Simple local installation.
- Store project metadata and vector embeddings locally.
- Perform semantic search without a separate vector database.

**Future:** PostgreSQL + pgvector can replace SQLite when larger deployments or more demanding workloads require it.

### Development Principle

Build CodeGuide incrementally. Each milestone must be small, testable, and independently useful.

---

## فارسی

**دستیار هوشمند برای درک پروژه‌های FastAPI**

CodeGuide یک دستیار هوشمند مبتنی بر هوش مصنوعی است که ساختار، APIها و منطق تجاری پروژه‌های Python و FastAPI را درک می‌کند.

توسعه‌دهندگان می‌توانند درباره کد پروژه سؤال بپرسند و پاسخ‌هایی مبتنی بر کد واقعی، همراه با ارجاع به فایل‌ها و بخش‌های مرتبط دریافت کنند.

### قابلیت‌های اولیه (نسخه اول)

- تحلیل Routeها و وابستگی‌های FastAPI
- شناسایی سرویس‌ها، Schemaها، مدل‌ها و توابع مرتبط
- ایجاد پایگاه دانش قابل جستجو
- پاسخ‌گویی به سؤالات با استفاده از LLM و اطلاعات مرتبط با کد منبع
- بررسی تغییرات فایل‌های محلی و به‌روزرسانی پایگاه دانش

### نحوه دریافت کد منبع

**نسخه اول:** دریافت کد از مسیر یک پوشه محلی.

**نسخه‌های آینده:** پشتیبانی از مخازن Git مانند GitHub و GitLab.

### تکنولوژی‌ها

- Python
- FastAPI
- Python AST
- SQLite (پایگاه داده محلی)
- sqlite-vec (جستجوی برداری)
- OpenRouter (مدل GLM-5.3 Free)

### استراتژی پایگاه داده

در نسخه اولیه از SQLite و sqlite-vec استفاده می‌کنیم.

- بدون نیاز به نصب و راه‌اندازی سرور دیتابیس
- نصب و استفاده آسان به‌صورت محلی
- ذخیره اطلاعات پروژه و بردارهای متنی در محیط محلی
- جستجوی معنایی بدون نیاز به دیتابیس برداری جداگانه

**در آینده:** در صورت افزایش حجم پروژه یا نیاز به استقرار در مقیاس بزرگ‌تر، امکان مهاجرت به PostgreSQL و pgvector وجود خواهد داشت.

### اصول توسعه

CodeGuide به‌صورت تدریجی توسعه داده می‌شود. هر مرحله باید کوچک، قابل تست و به‌تنهایی کاربردی باشد.